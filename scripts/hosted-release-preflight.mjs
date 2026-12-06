import fs from 'node:fs';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';

const REPO = 'BaranziniLab/biorouter-skills';
const WORKFLOW = '.github/workflows/catalog.yml';
const SHA1 = /^[0-9a-f]{40}$/;
const SHA256 = /^[0-9a-f]{64}$/;
const RELEASES = new Map([
  ['office-toolkit', '1.0.0'],
  ['sql-duckdb-analytics', '1.0.1'],
]);

export function hostedReleaseOptions(opts) {
  if (!SHA1.test(opts.hostedPreflight ?? '') || !Number.isSafeInteger(opts.actionsRun) ||
      opts.actionsRun <= 0 || !Number.isSafeInteger(opts.actionsJob) || opts.actionsJob <= 0)
    throw new Error('hosted preflight needs a full commit SHA, --actions-run and --actions-job');
  if (opts.biorouter) throw new Error('hosted preflight uses the independent install review');
  if (new Set(opts.ids).size !== opts.ids.length || opts.ids.some((id) => !RELEASES.has(id)))
    throw new Error('hosted preflight accepts only the authorized Office Toolkit and SQL DuckDB Analytics release IDs, once each');

  const digests = (entries, flag, valid) => {
    const result = new Map();
    for (const entry of entries) {
      const [id, digest, extra] = entry.split('=');
      if (!opts.ids.includes(id) || result.has(id) || extra !== undefined || !valid(digest))
        throw new Error(`invalid --${flag} entry`);
      result.set(id, digest);
    }
    if (result.size !== opts.ids.length) throw new Error(`--${flag} needs one entry for each requested skill`);
    return result;
  };
  const candidate = digests(opts.candidates, 'candidate', (digest) => SHA256.test(digest ?? ''));
  const previous = digests(opts.previous, 'previous', (digest) => digest === 'new' || SHA256.test(digest ?? ''));
  if ((previous.has('office-toolkit') && previous.get('office-toolkit') !== 'new') ||
      previous.get('sql-duckdb-analytics') === 'new')
    throw new Error('the authorized Office Toolkit release is new and SQL DuckDB Analytics replaces an existing asset');
  return { sha: opts.hostedPreflight, runId: opts.actionsRun, jobId: opts.actionsJob, candidate, previous };
}

export function assertMainHead(ref, sha) {
  if (ref?.ref !== 'refs/heads/main' || ref?.object?.type !== 'commit' || ref.object.sha !== sha)
    throw new Error('the hosted preflight SHA is no longer the current main commit');
}

const passed = (result) => result?.status === 'completed' && result?.conclusion === 'success';

export function assertCatalogCheck({ sha, runId, jobId }, run, job) {
  if (run?.id !== runId || run.path !== WORKFLOW || run.repository?.full_name !== REPO ||
      run.head_repository?.full_name !== REPO || run.head_branch !== 'main' || run.head_sha !== sha ||
      run.event !== 'push' || !Number.isSafeInteger(run.run_attempt) || run.run_attempt < 1 || !passed(run))
    throw new Error('hosted preflight needs a successful catalog workflow push on this exact main commit');
  if (job?.id !== jobId || job.name !== 'check' || job.run_id !== runId || job.run_attempt !== run.run_attempt ||
      job.head_sha !== sha || !passed(job))
    throw new Error('hosted preflight needs the successful check job from the same catalog run attempt');
  const steps = job.steps?.filter((step) => step.name === 'Catalog check');
  if (steps?.length !== 1 || !passed(steps[0]))
    throw new Error('hosted preflight needs a successful Catalog check step');
}

export function assertReleaseRow(row) {
  if (row.version !== RELEASES.get(row.id) || row.kind !== 'skill' || row.status !== 'active' || row.path !== row.id ||
      row.release?.tag !== `skill-${row.id}` || row.release?.asset !== `${row.id}.zip`)
    throw new Error(`${row.id}: the catalog row does not describe the authorized release`);
  if (row.notice_file && (typeof row.notice_file !== 'string' ||
      row.notice_file.split('/').some((part) => !part || part === '.' || part === '..')))
    throw new Error(`${row.id}: the notice path must stay inside the package`);
}

export function assertCandidateDigest(id, actual, expected) {
  if (actual !== expected) throw new Error(`${id}: built digest ${actual} differs from the reviewed candidate digest`);
}

export function assertReleaseState(row, expected, release) {
  if (expected === 'new') {
    if (release !== null) throw new Error(`${row.id}: the release already exists`);
    return null;
  }
  const assets = release?.assets?.filter((asset) => asset.name === row.release.asset);
  if (release?.tag_name !== row.release.tag || release.draft !== false ||
      !Number.isSafeInteger(release.id) || release.id < 1 || assets?.length !== 1 ||
      !Number.isSafeInteger(assets[0].id) || assets[0].id < 1 || assets[0].state !== 'uploaded' ||
      assets[0].digest !== `sha256:${expected}` || !Number.isSafeInteger(assets[0].download_count) ||
      assets[0].download_count < 0)
    throw new Error(`${row.id}: the current release does not carry the expected rollback asset`);
  return { releaseId: release.id, assetId: assets[0].id, downloads: assets[0].download_count };
}

export function newDownloadCountLines(saved, rows, current) {
  const records = saved.split(/\r?\n/).map((line) => line.split('\t'));
  const lines = [];
  for (const row of rows) {
    const { tag, asset } = row.release;
    const state = current.get(row.id);
    const existing = records.filter(([recordedTag]) => recordedTag === tag);
    if (existing.length) {
      const [, id, name, downloads] = existing[0];
      if (existing.length !== 1 || existing[0].length !== 4 || !state ||
          id !== String(state.assetId) || name !== asset ||
          !/^(0|[1-9]\d*)$/.test(downloads) || !Number.isSafeInteger(Number(downloads)))
        throw new Error(`${row.id}: existing download counts do not identify the current asset`);
    } else if (state) {
      lines.push(`${tag}\t${state.assetId}\t${asset}\t${state.downloads}\n`);
    }
  }
  return lines.length ? (saved && !saved.endsWith('\n') ? '\n' : '') + lines.join('') : '';
}

export function readOptionalGitHubJson(gh, endpoint) {
  let raw;
  try {
    raw = gh(['api', '--hostname', 'github.com', '--include', endpoint]);
  } catch (error) {
    if (error.status === 1 && /^HTTP\/\S+ 404(?:\s|$)/.test(error.stdout ?? '')) return null;
    throw new Error(`could not read GitHub release state at ${endpoint}`);
  }
  const separator = /\r?\n\r?\n/.exec(raw);
  if (!separator || !/^HTTP\/\S+ 200(?:\s|$)/.test(raw))
    throw new Error(`invalid GitHub response at ${endpoint}`);
  const data = JSON.parse(raw.slice(separator.index + separator[0].length));
  if (!data || typeof data !== 'object' || Array.isArray(data))
    throw new Error(`invalid GitHub response at ${endpoint}`);
  return data;
}

export function assertExactReleaseInputs(root, sha, ids) {
  const env = { ...process.env, GIT_NO_LAZY_FETCH: '1' };
  for (const variable of ['GIT_DIR', 'GIT_COMMON_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE',
    'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES']) delete env[variable];
  const git = (...args) => execFileSync('git', ['--no-replace-objects', ...args], {
    cwd: root, env, encoding: 'utf8', maxBuffer: 16 * 1024 * 1024, timeout: 30_000,
  });
  if (fs.realpathSync(git('rev-parse', '--show-toplevel').trim()) !== fs.realpathSync(root) ||
      git('rev-parse', '--verify', 'HEAD').trim() !== sha)
    throw new Error('hosted preflight needs a checkout at the verified main commit');

  const shared = ['catalog.json', 'LICENSE', 'provenance-baseline.json', 'scripts/check-catalog.mjs',
    'scripts/verify-release.mjs', ...['build', 'catalog-rules', 'frontmatter', 'hygiene-growth',
      'hygiene-rules', 'provenance-baseline', 'provenance-md', 'repo', 'stub', 'zip'].map((name) => `scripts/lib/${name}.mjs`)];
  const committed = new Map();
  for (const entry of git('ls-tree', '-rz', '--full-tree', sha, '--', ...shared, ...ids).split('\0').filter(Boolean)) {
    const tab = entry.indexOf('\t');
    const [mode, type, oid] = entry.slice(0, tab).split(' ');
    const rel = entry.slice(tab + 1);
    if (type !== 'blob' || !['100644', '100755'].includes(mode) || !SHA1.test(oid))
      throw new Error(`unsupported Git entry in release inputs: ${rel}`);
    committed.set(rel, { oid, executable: mode === '100755' });
  }

  const checkFile = (rel) => {
    const expected = committed.get(rel);
    const filename = path.join(root, rel);
    const stat = fs.lstatSync(filename);
    if (!expected || !stat.isFile() || Boolean(stat.mode & 0o111) !== expected.executable)
      throw new Error(`unexpected file or mode in release inputs: ${rel}`);
    const bytes = fs.readFileSync(filename);
    const actual = createHash('sha1').update(`blob ${bytes.length}\0`).update(bytes).digest('hex');
    if (actual !== expected.oid) throw new Error(`release input differs from the checked commit: ${rel}`);
    committed.delete(rel);
  };
  const checkPackage = (rel) => {
    const dir = path.join(root, rel);
    if (!fs.lstatSync(dir).isDirectory()) throw new Error(`expected a package directory: ${rel}`);
    const entries = fs.readdirSync(dir, { withFileTypes: true });
    if (!entries.length) throw new Error(`unexpected empty package directory: ${rel}`);
    for (const entry of entries) {
      const child = `${rel}/${entry.name}`;
      if (entry.isDirectory()) checkPackage(child);
      else checkFile(child);
    }
  };
  for (const dir of ['scripts', 'scripts/lib']) {
    if (!fs.lstatSync(path.join(root, dir)).isDirectory()) throw new Error(`expected a real directory: ${dir}`);
  }
  for (const rel of shared) checkFile(rel);
  for (const id of ids) checkPackage(id);
  if (committed.size) throw new Error(`release input is missing from the checkout: ${committed.keys().next().value}`);
}
