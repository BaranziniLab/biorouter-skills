#!/usr/bin/env node
// Releases skills: build, install-test, upload, annotate, verify.
//
//   node scripts/release.mjs <id> [<id> ...]                 # dry run: prints every step, changes nothing
//   node scripts/release.mjs <id> ... --execute --work <dir> [--biorouter <path to biorouter>]
//
// --work holds the hand-off files: counts-before.tsv (download counts taken
// once, before the first asset is replaced, so the usage dashboard's history
// can be checked afterwards) and archive/<id>-<old version>.zip (the published
// archive before it is replaced, which is also the rollback copy).
// --biorouter runs the install test in a throwaway BIOROUTER_PATH_ROOT: the
// new archive installed fresh, then over the previous archive (with --force),
// must land under the same id both times. Without it the install test is skipped and the run
// says so.
//
// For the authorized Office Toolkit and SQL DuckDB Analytics versions, a sparse
// checkout can use --hosted-preflight <commit> --actions-run <id> --actions-job <id>
// with one --candidate <id>=<reviewed sha256> and --previous <id>=<sha256|new>
// per skill. The candidate digest comes from the independent build and install
// review. This path verifies the completed main push check and the exact local
// inputs. Its download-count snapshot covers the requested assets.
//
// Every step runs gh against BaranziniLab/biorouter-skills. A release that
// already exists gets its asset replaced (--clobber) and its notes rewritten;
// a new item gets a new release. The row's release.sha256 is updated in
// catalog.json afterwards; commit that change.
//
// The archive is built with archiveOptions(): a row whose provenance folder
// files are wanted (format 2, not deferred) also carries <id>/LICENSE. Its
// release notes add the row's credit line and the curator line.

import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { REPO_ROOT } from './lib/repo.mjs';
import { archiveOptions, buildItemZip, sha256 } from './lib/build.mjs';
import { CURATED_BY, PROVENANCE_FORMAT, creditLine, provenanceFormat, ruleProvenance } from './lib/catalog-rules.mjs';

const REPO = 'BaranziniLab/biorouter-skills';

/**
 * The notes of a row's release: "<id> <version>, <date>: <note>. Install via
 * Skills, Add Skill." In format 2 the row's credit line and the curator line
 * come before the install hint. `today` stands in for a history entry with no
 * date.
 */
export function releaseNotes(row, { catalogFormat = 1, today = new Date().toISOString().slice(0, 10) } = {}) {
  const last = row.history.at(-1);
  const note = last.note ?? 'release';
  const date = last.date ?? today;
  const credit = provenanceFormat(row, catalogFormat) === PROVENANCE_FORMAT ? ` ${creditLine(row)} ${CURATED_BY}` : '';
  return `${row.id} ${row.version}, ${date}: ${note}.${credit} Install via Skills, Add Skill.`;
}

function parseArgs(argv) {
  const opts = { execute: false, work: null, biorouter: null, ids: [], candidates: [], previous: [] };
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === '--execute') opts.execute = true;
    else if (argv[i] === '--work') opts.work = path.resolve(argv[++i]);
    else if (argv[i] === '--biorouter') opts.biorouter = path.resolve(argv[++i]);
    else if (argv[i] === '--hosted-preflight') opts.hostedPreflight = argv[++i] ?? '';
    else if (argv[i] === '--actions-run') opts.actionsRun = Number(argv[++i]);
    else if (argv[i] === '--actions-job') opts.actionsJob = Number(argv[++i]);
    else if (argv[i] === '--candidate') opts.candidates.push(argv[++i] ?? '');
    else if (argv[i] === '--previous') opts.previous.push(argv[++i] ?? '');
    else opts.ids.push(argv[i]);
  }
  return opts;
}

async function prepareHostedRelease(opts, gh, catalogPath) {
  const { hostedReleaseOptions, assertMainHead, assertCatalogCheck, assertExactReleaseInputs,
    assertReleaseRow, assertCandidateDigest, assertReleaseState, newDownloadCountLines, readOptionalGitHubJson } =
    await import('./lib/hosted-release-preflight.mjs');
  const evidence = hostedReleaseOptions(opts);
  const get = (endpoint) => JSON.parse(gh(['api', '--hostname', 'github.com', `repos/${REPO}/${endpoint}`]));
  const optional = (endpoint) => readOptionalGitHubJson(gh, `repos/${REPO}/${endpoint}`);
  const checkHead = () => assertMainHead(get('git/ref/heads/main'), evidence.sha);
  checkHead();
  assertCatalogCheck(evidence, get(`actions/runs/${evidence.runId}`), get(`actions/jobs/${evidence.jobId}`));
  assertExactReleaseInputs(REPO_ROOT, evidence.sha, opts.ids);

  const catalog = JSON.parse(fs.readFileSync(catalogPath, 'utf8'));
  const { checkRowShape, checkRowFolder } = await import('./check-catalog.mjs');
  const rows = opts.ids.map((id) => {
    const row = catalog.items.find((item) => item.id === id);
    if (!row) throw new Error(`no catalog row ${id}`);
    assertReleaseRow(row);
    const problems = [
      ...checkRowShape(row, catalog.format),
      ...checkRowFolder(REPO_ROOT, row, { format: catalog.format, items: [row] }),
      ...ruleProvenance([row], { catalogFormat: catalog.format, catalog: 'skills' }).failures,
    ];
    if (problems.length) throw new Error(problems.map((p) => `FAIL [${p.rule}] ${p.message}`).join('\n'));
    return row;
  });
  const packages = new Map(rows.map((row) => {
    const options = archiveOptions(REPO_ROOT, row, catalog);
    if (!options.addLicence) throw new Error(`${row.id}: expected format 2 provenance files in the archive`);
    const zip = buildItemZip(REPO_ROOT, row, options);
    assertCandidateDigest(row.id, sha256(zip), evidence.candidate.get(row.id));
    return [row.id, zip];
  }));

  const releaseState = (row) => {
    const state = assertReleaseState(row, evidence.previous.get(row.id), optional(`releases/tags/${row.release.tag}`));
    if (!state && optional(`git/ref/tags/${row.release.tag}`) !== null)
      throw new Error(`${row.id}: the new release tag already exists`);
    return state;
  };
  const current = new Map(rows.map((row) => [row.id, releaseState(row)]));
  const counts = path.join(opts.work ?? '.', 'counts-before.tsv');
  if (opts.execute) {
    const exists = fs.existsSync(counts);
    const saved = exists ? fs.readFileSync(counts, 'utf8') : '';
    const lines = newDownloadCountLines(saved, rows, current);
    fs.mkdirSync(opts.work, { recursive: true });
    if (!exists || lines) fs.appendFileSync(counts, lines);
  }
  const rollback = new Map();
  for (const row of rows) {
    if (!current.get(row.id)) continue;
    const previousVersion = row.history.at(-2)?.version;
    if (!previousVersion) throw new Error(`${row.id}: the existing release has no previous version in the catalog`);
    const previous = path.join(opts.work ?? '.', 'archive', `${row.id}-${previousVersion}.zip`);
    rollback.set(row.id, previous);
    if (!opts.execute) continue;
    if (!fs.existsSync(previous)) {
      fs.mkdirSync(path.dirname(previous), { recursive: true });
      gh(['release', 'download', row.release.tag, '-p', row.release.asset, '-R', REPO, '-O', previous]);
    }
    if (!fs.lstatSync(previous).isFile() || sha256(fs.readFileSync(previous)) !== evidence.previous.get(row.id))
      throw new Error(`${row.id}: saved rollback archive differs from the current release asset`);
  }
  const recheck = (row) => {
    const before = current.get(row.id);
    const after = releaseState(row);
    if (before?.releaseId !== after?.releaseId || before?.assetId !== after?.assetId)
      throw new Error(`${row.id}: the release identity changed during preparation`);
    checkHead();
  };
  console.log(`ok    main ${evidence.sha} passed Catalog check in run ${evidence.runId}, job ${evidence.jobId}`);
  return { catalog, rows, packages, current, counts, rollback, sha: evidence.sha, recheck };
}

async function main(argv) {
  const opts = parseArgs(argv);
  if (!opts.ids.length) {
    console.error('usage: node scripts/release.mjs <id>... [--execute --work <dir>] [--biorouter <path>]');
    return 2;
  }
  if (opts.execute && !opts.work) {
    console.error('--execute needs --work <dir> for counts-before.tsv and the rollback archive');
    return 2;
  }

  const catalogPath = path.join(REPO_ROOT, 'catalog.json');
  const hostedRequested = opts.hostedPreflight !== undefined || opts.actionsRun !== undefined ||
    opts.actionsJob !== undefined || opts.candidates.length > 0 || opts.previous.length > 0;
  const say = (s) => console.log(s);
  const step = (s) => say(`${opts.execute ? 'run ' : 'plan'}  ${s}`);
  const hostedGhOptions = hostedRequested ? { env: { ...process.env, GH_HOST: 'github.com' }, timeout: 60_000 } : {};
  const gh = (args, extra = {}) => execFileSync('gh', args, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], ...hostedGhOptions, ...extra });

  const hosted = hostedRequested ? await prepareHostedRelease(opts, gh, catalogPath) : null;
  const catalog = hosted?.catalog ?? JSON.parse(fs.readFileSync(catalogPath, 'utf8'));
  if (!hosted) {
    const builtins = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, 'builtin-skill-names.json'), 'utf8'));
    const { runCheck } = await import('./check-catalog.mjs');
    const check = runCheck({ root: REPO_ROOT, catalog, builtins });
    if (check.errors.length) {
      for (const e of check.errors) say(`FAIL [${e.rule}] ${e.message}`);
      say('the catalog check fails; nothing released');
      return 1;
    }
  }
  const rows = hosted?.rows ?? opts.ids.map((id) => catalog.items.find((r) => r.id === id) ?? (() => { throw new Error(`no catalog row ${id}`); })());

  const counts = opts.work ? path.join(opts.work, 'counts-before.tsv') : 'counts-before.tsv';
  if (hosted) {
    step(`snapshot download counts for the requested release assets: ${hosted.counts}`);
  } else if (!opts.work || !fs.existsSync(counts)) {
    step(`snapshot download counts: gh api repos/${REPO}/releases --paginate --jq '.[] | .tag_name as $t | .assets[] | [$t, .id, .name, .download_count] | @tsv' > ${counts}`);
    if (opts.execute) {
      fs.mkdirSync(opts.work, { recursive: true });
      fs.writeFileSync(counts, gh(['api', `repos/${REPO}/releases`, '--paginate', '--jq', '.[] | .tag_name as $t | .assets[] | [$t, .id, .name, .download_count] | @tsv']));
    }
  } else say(`ok    ${counts} exists (taken before the first replacement)`);

  function tagExists(tag) {
    try {
      gh(['release', 'view', tag, '-R', REPO, '--json', 'tagName']);
      return true;
    } catch {
      return false;
    }
  }

  function installTest(zip, previous, id) {
    if (!opts.biorouter) {
      say(`skip  install test for ${id} (no --biorouter)`);
      return true;
    }
    const run = (root, file, force = false) =>
      execFileSync(opts.biorouter, ['skill', 'install', ...(force ? ['--force'] : []), file], {
        encoding: 'utf8',
        env: { ...process.env, BIOROUTER_PATH_ROOT: root, BIOROUTER_DISABLE_KEYRING: 'true' },
        stdio: ['ignore', 'pipe', 'pipe'],
      });
    const fresh = fs.mkdtempSync(path.join(os.tmpdir(), `br-skill-${id}-fresh-`));
    const over = fs.mkdtempSync(path.join(os.tmpdir(), `br-skill-${id}-over-`));
    step(`install ${path.basename(zip)} fresh in ${fresh}`);
    step(`install ${previous ? path.basename(previous) : '(no previous archive)'} then ${path.basename(zip)} in ${over}`);
    if (!opts.execute) return true;
    const a = run(fresh, zip);
    if (previous) run(over, previous);
    const b = run(over, zip, Boolean(previous));
    // The installer prints "path: <root>/config/skills/<id>" for what it installed.
    const named = (out) => new RegExp(`path: .*[\\\\/]skills[\\\\/]${id}\\s*$`, 'm').test(out);
    if (!named(a) || !named(b)) {
      say(`FAIL  install of ${id} did not report the id both times\n--- fresh\n${a}\n--- over\n${b}`);
      return false;
    }
    return true;
  }

  const dist = path.join(REPO_ROOT, 'dist');
  fs.mkdirSync(dist, { recursive: true });
  if (hosted && !fs.lstatSync(dist).isDirectory()) throw new Error('expected a real dist directory');
  const output = hosted ? fs.mkdtempSync(path.join(dist, 'hosted-')) : dist;
  let failed = 0;
  for (const row of rows) {
    say(`\n${row.id} ${row.version} (${row.status})`);
    const buf = hosted?.packages.get(row.id) ?? buildItemZip(REPO_ROOT, row, archiveOptions(REPO_ROOT, row, catalog));
    const zip = path.join(output, row.release.asset);
    fs.writeFileSync(zip, buf, hosted ? { flag: 'wx', mode: 0o400 } : undefined);
    const digest = sha256(buf);
    say(`ok    built ${path.relative(REPO_ROOT, zip)} ${digest}`);
    const exists = hosted ? hosted.current.get(row.id) !== null :
      opts.execute ? tagExists(row.release.tag) : row.history.length > 1 || row.release.sha256 != null;
    const prevVersion = row.history.length > 1 ? row.history.at(-2).version : null;
    let previous = hosted?.rollback.get(row.id) ?? null;
    if (hosted && previous) {
      step(`keep the published ${prevVersion} archive: ${previous}`);
    } else if (exists && prevVersion) {
      previous = opts.work ? path.join(opts.work, 'archive', `${row.id}-${prevVersion}.zip`) : `archive/${row.id}-${prevVersion}.zip`;
      if (!opts.work || !fs.existsSync(previous)) {
        step(`keep the published ${prevVersion} archive: gh release download ${row.release.tag} -p ${row.release.asset} -R ${REPO} -O ${previous}`);
        if (opts.execute) {
          fs.mkdirSync(path.dirname(previous), { recursive: true });
          gh(['release', 'download', row.release.tag, '-p', row.release.asset, '-R', REPO, '-O', previous]);
        }
      }
    }
    if (!installTest(zip, previous && fs.existsSync(previous) ? previous : null, row.id)) {
      failed++;
      continue;
    }
    const notes = releaseNotes(row, { catalogFormat: catalog.format });
    if (opts.execute && hosted) {
      hosted.recheck(row);
      if (sha256(fs.readFileSync(zip)) !== digest) throw new Error(`${row.id}: staged archive changed before publication`);
    }
    if (exists) {
      step(`gh release upload ${row.release.tag} ${path.relative(REPO_ROOT, zip)} --clobber -R ${REPO}`);
      step(`gh release edit ${row.release.tag} --notes "${notes}" -R ${REPO}`);
      if (opts.execute) {
        gh(['release', 'upload', row.release.tag, zip, '--clobber', '-R', REPO]);
        gh(['release', 'edit', row.release.tag, '--notes', notes, '-R', REPO]);
      }
    } else {
      const target = hosted ? ['--target', hosted.sha] : [];
      step(`gh release create ${row.release.tag} ${path.relative(REPO_ROOT, zip)} --title "${row.display_name}" --notes "${notes}"${hosted ? ` --target ${hosted.sha}` : ''} -R ${REPO}`);
      if (opts.execute) gh(['release', 'create', row.release.tag, zip, '--title', row.display_name, '--notes', notes, ...target, '-R', REPO]);
    }
    step(`node scripts/verify-release.mjs ${row.id}`);
    if (opts.execute) {
      row.release.sha256 = digest;
      fs.writeFileSync(catalogPath, `${JSON.stringify(catalog, null, 2)}\n`);
      try {
        execFileSync(process.execPath, [path.join(REPO_ROOT, 'scripts/verify-release.mjs'), row.id], { stdio: 'inherit' });
      } catch {
        if (hosted) {
          say(`FAIL  public verification failed for ${row.id} after publication`);
          return 1;
        }
        failed++;
      }
    }
  }
  say(opts.execute ? (failed ? `\n${failed} item(s) failed` : '\ndone; commit catalog.json (release.sha256)') : '\ndry run: nothing was changed (pass --execute --work <dir> to release)');
  return failed ? 1 : 0;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main(process.argv.slice(2)).then((code) => process.exit(code), (e) => {
    console.error(e.stack || e.message);
    process.exit(2);
  });
}
