// Wiring tests of the growth guard's base (scripts/check-catalog.mjs): how the
// base branch is read with git (openBaseRef, readBaseHygiene), how runCheck
// uses it, and the command line's --base-ref and --require-base. Each test
// builds a throwaway git repository from invented fixtures; nothing is fetched.
// A base that cannot be read (a missing ref, an invalid ref, a shallow clone)
// fails closed: the command exits 2 and never passes for want of the base.

import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import crypto from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { openBaseRef, readBaseCatalog, readBaseHygiene, runCheck } from './check-catalog.mjs';
import { BUILTINS, clone, makeFixture } from './lib/fixture-repo.mjs';
import { emptyConfig, HYGIENE_BASELINE_FILE, HYGIENE_CONFIG_FILE } from './lib/hygiene-rules.mjs';
import { REPO_ROOT } from './lib/repo.mjs';

// git without the person's own configuration, with a fixed identity.
const GIT_ENV = {
  ...process.env,
  GIT_CONFIG_GLOBAL: os.devNull,
  GIT_CONFIG_NOSYSTEM: '1',
  GIT_AUTHOR_NAME: 'Fixture',
  GIT_AUTHOR_EMAIL: 'fixture@example.org',
  GIT_COMMITTER_NAME: 'Fixture',
  GIT_COMMITTER_EMAIL: 'fixture@example.org',
};
const git = (cwd, ...args) => {
  const r = spawnSync('git', ['-C', cwd, '-c', 'commit.gpgsign=false', ...args], { encoding: 'utf8', env: GIT_ENV });
  if (r.status !== 0) throw new Error(`git ${args.join(' ')}: ${r.stderr}`);
  return r.stdout;
};
const sha256 = (text) => crypto.createHash('sha256').update(text).digest('hex');
const H13_SCRIPT = 'cat ~/.aws/credentials\n';

/** A fixture repository with summaries and keywords, the hygiene files written as given, committed as the base `main`. */
function repo(t, { config = emptyConfig(), baseline = [] } = {}) {
  const f = makeFixture();
  t.after(() => fs.rmSync(f.root, { recursive: true, force: true }));
  const catalog = clone(f.catalog);
  const words = { alpha: 'volcano plots', beta: 'grant milestones', gamma: 'chromatin peaks' };
  for (const r of catalog.items) {
    r.summary = `Makes ${words[r.id]} for a person`;
    r.keywords = [r.id];
  }
  f.catalog = catalog;
  f.write('catalog.json', `${JSON.stringify(catalog, null, 2)}\n`);
  f.write('builtin-skill-names.json', JSON.stringify(BUILTINS));
  if (config) f.write(HYGIENE_CONFIG_FILE, `${JSON.stringify(config, null, 2)}\n`);
  if (baseline) f.write(HYGIENE_BASELINE_FILE, `${JSON.stringify({ format: 1, baseline_violations: baseline }, null, 2)}\n`);
  git(f.root, 'init', '-q', '-b', 'main');
  git(f.root, 'add', '-A');
  git(f.root, 'commit', '-q', '-m', 'base');
  return f;
}

function cli(root, ...args) {
  const r = spawnSync(process.execPath, [path.join(REPO_ROOT, 'scripts/check-catalog.mjs'), '--root', root, ...args], { encoding: 'utf8', env: GIT_ENV });
  let json = null;
  try {
    json = JSON.parse(r.stdout);
  } catch {
    json = null;
  }
  return { status: r.status, stderr: r.stderr, json };
}
const growthSubjects = (errors) => errors.filter((e) => e.rule === 'baseline-growth').map((e) => e.subject).sort();

test('openBaseRef: a missing ref, a ref that names no commit, and a value that is not a ref each throw', (t) => {
  const f = repo(t);
  assert.throws(() => openBaseRef(f.root, 'origin/main'), /names no commit/);
  assert.throws(() => openBaseRef(f.root, 'no-such-branch'), /names no commit/);
  assert.throws(() => openBaseRef(f.root, 'main:catalog.json'), /names no commit/);
  assert.throws(() => openBaseRef(f.root, 'main~5'), /names no commit/);
  for (const bad of ['', '   ', '--output=x', '-x', 'main branch', null, undefined, 7])
    assert.throws(() => openBaseRef(f.root, bad), /needs a git ref/, String(bad));
  // A folder that is not a git repository.
  const plain = fs.mkdtempSync(path.join(os.tmpdir(), 'not-a-repo-'));
  t.after(() => fs.rmSync(plain, { recursive: true, force: true }));
  assert.throws(() => openBaseRef(plain, 'main'), /cannot read git/);
  // The base is pinned to one commit.
  assert.match(openBaseRef(f.root, 'main').commit, /^[0-9a-f]{40}$/);
});

test('openBaseRef: a tag cannot replace the full remote-tracking ref', (t) => {
  const f = repo(t);
  const base = git(f.root, 'rev-parse', 'HEAD').trim();
  f.write('alpha/references/more.md', 'More.\n');
  git(f.root, 'add', '-A');
  git(f.root, 'commit', '-q', '-m', 'second');
  const other = git(f.root, 'rev-parse', 'HEAD').trim();
  const ref = 'refs/remotes/origin/main';
  git(f.root, 'update-ref', ref, base);
  git(f.root, 'tag', 'origin/main', other);
  assert.equal(git(f.root, 'rev-parse', '--verify', '--quiet', 'origin/main^{commit}').trim(), other);
  assert.equal(openBaseRef(f.root, ref).commit, base);
  const full = cli(f.root, '--require-base', '--base-ref', ref, '--json');
  assert.notEqual(full.status, 2, full.stderr);
  assert.ok(full.json, full.stderr);

  git(f.root, 'update-ref', '-d', ref);
  git(f.root, 'tag', ref, other);
  // Git can resolve the full spelling to a tag when the remote ref is missing.
  assert.equal(git(f.root, 'rev-parse', '--verify', '--quiet', `${ref}^{commit}`).trim(), other);
  assert.throws(() => openBaseRef(f.root, ref), /names no commit/);
  const missing = cli(f.root, '--require-base', '--base-ref', ref, '--json');
  assert.equal(missing.status, 2, missing.stderr);
  assert.match(missing.stderr, /names no commit/);
});

test('openBaseRef: a shallow clone throws, so the base is never read from a cut history', (t) => {
  const f = repo(t);
  f.write('alpha/references/more.md', 'More.\n');
  git(f.root, 'add', '-A');
  git(f.root, 'commit', '-q', '-m', 'second');
  const dest = fs.mkdtempSync(path.join(os.tmpdir(), 'shallow-clone-'));
  t.after(() => fs.rmSync(dest, { recursive: true, force: true }));
  const r = spawnSync('git', ['clone', '-q', '--depth', '1', `file://${f.root}`, path.join(dest, 'c')], { encoding: 'utf8', env: GIT_ENV });
  assert.equal(r.status, 0, r.stderr);
  const clone1 = path.join(dest, 'c');
  assert.equal(git(clone1, 'rev-parse', '--is-shallow-repository').trim(), 'true');
  assert.throws(() => openBaseRef(clone1, 'HEAD'), /shallow clone/);
  assert.throws(() => readBaseHygiene(clone1, 'origin/main'), /shallow clone/);
});

test('readBaseHygiene: the base files, full hashes of base files, and a logged bootstrap for a file the base lacks', (t) => {
  const baseline = [{ rule: 'H13', subject: 'env:alpha:scripts/a.sh@0000000000000000', wp: 'W19-HYGIENE' }];
  const both = repo(t, { baseline });
  const b = readBaseHygiene(both.root, 'main');
  assert.deepEqual(b.bootstrap, { baseline: false, config: false });
  assert.deepEqual(b.notes, []);
  assert.deepEqual(b.baseline, baseline);
  assert.deepEqual(b.config, emptyConfig());
  assert.equal(b.shaOf('alpha/SKILL.md'), sha256(fs.readFileSync(path.join(both.root, 'alpha/SKILL.md'))));
  assert.equal(b.shaOf('alpha/missing.md'), null);
  // A folder is not a file: it has no content hash.
  assert.equal(b.shaOf('alpha'), null);
  // The base is read from the commit, not the working tree.
  fs.writeFileSync(path.join(both.root, 'alpha/SKILL.md'), 'changed in the working tree\n');
  assert.notEqual(b.shaOf('alpha/SKILL.md'), sha256('changed in the working tree\n'));

  const none = repo(t, { config: null, baseline: null });
  const n = readBaseHygiene(none.root, 'main');
  assert.deepEqual(n.bootstrap, { baseline: true, config: true });
  assert.equal(n.baseline, null);
  assert.equal(n.config, null);
  assert.equal(n.notes.length, 2);
  assert.match(n.notes.join('\n'), /bootstrap: the base main \([0-9a-f]{40}\) has no scripts\/hygiene-baseline\.json/);
  assert.match(n.notes.join('\n'), /has no scripts\/hygiene-config\.json/);

  const half = repo(t, { config: null, baseline });
  const h = readBaseHygiene(half.root, 'main');
  assert.deepEqual(h.bootstrap, { baseline: false, config: true });
  assert.deepEqual(h.baseline, baseline);
  assert.equal(h.notes.length, 1);

  // A base file that is not JSON throws rather than reading as absent.
  const broken = repo(t);
  broken.write(HYGIENE_CONFIG_FILE, '{ not json');
  git(broken.root, 'add', '-A');
  git(broken.root, 'commit', '-q', '-m', 'broken config');
  assert.throws(() => readBaseHygiene(broken.root, 'main'), /is not valid JSON/);
  // And a base with no catalog.json cannot stand in for one.
  fs.rmSync(path.join(broken.root, 'catalog.json'));
  git(broken.root, 'add', '-A');
  git(broken.root, 'commit', '-q', '-m', 'no catalog');
  assert.throws(() => readBaseCatalog(broken.root, 'main'), /has no catalog\.json/);
});

test('runCheck: the growth guard runs on the base hygiene; a bootstrap is a warning; --require-base needs the base hygiene', (t) => {
  const f = repo(t);
  const args = { root: f.root, catalog: f.catalog, builtins: BUILTINS, frozenRows: f.frozenRows, baseCatalog: clone(f.catalog) };
  // The change adds a credential read and a baseline entry for it: the entry is a new failure.
  f.write('alpha/scripts/a.sh', H13_SCRIPT);
  const subject = `env:alpha:scripts/a.sh@${sha256(H13_SCRIPT).slice(0, 16)}`;
  const entry = [{ rule: 'H13', subject, wp: 'W19-HYGIENE' }];
  const compared = runCheck({ ...args, hygieneBaseline: entry, baseHygiene: readBaseHygiene(f.root, 'main'), requireBase: true });
  assert.deepEqual(growthSubjects(compared.errors), [`baseline-added:H13:${subject}`]);
  assert.deepEqual(compared.hygieneBootstrap, []);
  // Once the file is on the base, the same entry pins base-held content and passes.
  git(f.root, 'add', '-A');
  git(f.root, 'commit', '-q', '-m', 'the script lands with an owner review');
  const held = runCheck({ ...args, hygieneBaseline: entry, baseHygiene: readBaseHygiene(f.root, 'main'), requireBase: true });
  assert.deepEqual(held.errors, []);
  // The same content under a row the base did not check (retired there) is not base-held.
  const retired = clone(f.catalog);
  retired.items.find((r) => r.id === 'alpha').status = 'retired';
  const revived = runCheck({ ...args, baseCatalog: retired, hygieneBaseline: entry, baseHygiene: readBaseHygiene(f.root, 'main'), requireBase: true });
  assert.ok(growthSubjects(revived.errors).includes(`baseline-added:H13:${subject}`), JSON.stringify(revived.errors));
  // A base with neither file: the bootstrap is said as a warning, and the guard compares nothing.
  const fresh = repo(t, { config: null, baseline: null });
  fresh.write(HYGIENE_CONFIG_FILE, JSON.stringify({ ...emptyConfig(), prompt_text_allow: ['alpha'] }));
  const boot = runCheck({ root: fresh.root, catalog: fresh.catalog, builtins: BUILTINS, frozenRows: fresh.frozenRows, baseCatalog: clone(fresh.catalog), requireBase: true, baseHygiene: readBaseHygiene(fresh.root, 'main') });
  assert.deepEqual(growthSubjects(boot.errors), []);
  assert.deepEqual(boot.hygieneBootstrap, ['baseline', 'config']);
  assert.equal(boot.warnings.filter((w) => w.startsWith('hygiene growth guard bootstrap:')).length, 2);
  // The base holds the config: the loosening is compared and refused.
  git(fresh.root, 'add', '-A');
  git(fresh.root, 'commit', '-q', '-m', 'config');
  fresh.write(HYGIENE_CONFIG_FILE, JSON.stringify({ ...emptyConfig(), prompt_text_allow: ['alpha', 'beta'] }));
  const later = runCheck({ root: fresh.root, catalog: fresh.catalog, builtins: BUILTINS, frozenRows: fresh.frozenRows, baseCatalog: clone(fresh.catalog), requireBase: true, baseHygiene: readBaseHygiene(fresh.root, 'main') });
  assert.deepEqual(growthSubjects(later.errors), ['declared-added:prompt_text_allow:beta']);
  assert.deepEqual(later.hygieneBootstrap, ['baseline']);
  // --require-base with the base catalog alone (no base hygiene) fails.
  assert.deepEqual(growthSubjects(runCheck({ ...args, hygieneBaseline: entry, requireBase: true }).errors), ['base-hygiene-missing']);
});

test('runCheck: a hygiene failure is accepted only from the hygiene baseline, which holds nothing else', (t) => {
  const f = repo(t);
  f.write('alpha/scripts/a.sh', H13_SCRIPT);
  const subject = `env:alpha:scripts/a.sh@${sha256(H13_SCRIPT).slice(0, 16)}`;
  const args = { root: f.root, builtins: BUILTINS, frozenRows: f.frozenRows };
  // In catalog.json's baseline the entry is refused and the failure it names still fails.
  const catalog = clone(f.catalog);
  catalog.baseline_violations = [{ rule: 'H13', subject, wp: 'W19-HYGIENE' }];
  const res = runCheck({ ...args, catalog });
  assert.deepEqual(res.errors.map((e) => `${e.rule}:${e.subject}`).sort(), [`H13:${subject}`, `baseline-growth:misplaced:H13::${subject}`].sort());
  // The extension catalog's baseline cannot hold one either.
  const ext = runCheck({ ...args, catalog: clone(f.catalog), extensions: { format: 1, items: [], baseline_violations: [{ rule: 'H13', subject, wp: 'W19-HYGIENE' }] } });
  assert.ok(ext.errors.some((e) => e.subject === `misplaced:H13::${subject}`));
  assert.ok(ext.errors.some((e) => e.rule === 'H13'));
  // A rule other than H1 to H19 in the hygiene baseline is refused and not applied.
  const other = runCheck({ ...args, catalog: clone(f.catalog), hygieneBaseline: [{ rule: 'H13', subject, wp: 'W19-HYGIENE' }, { rule: 'D3', subject: 'pair:alpha:beta', wp: 'W19-HYGIENE' }] });
  assert.deepEqual(other.errors.map((e) => `${e.rule}:${e.subject}`), ['baseline-growth:misplaced:D3::pair:alpha:beta']);
});

test('the command line: --base-ref fails closed on a missing ref, an invalid ref and a shallow clone', (t) => {
  const f = repo(t);
  for (const ref of ['origin/main', 'no-such-branch', 'main:catalog.json']) {
    const r = cli(f.root, '--require-base', '--base-ref', ref, '--json');
    assert.equal(r.status, 2, `${ref}: ${r.stderr}`);
    assert.match(r.stderr, /names no commit/, ref);
  }
  for (const ref of ['--json', 'a b', '-x']) {
    const r = cli(f.root, '--base-ref', ref, '--json');
    assert.equal(r.status, 2, `${ref}: ${r.stderr}`);
  }
  const dest = fs.mkdtempSync(path.join(os.tmpdir(), 'shallow-cli-'));
  t.after(() => fs.rmSync(dest, { recursive: true, force: true }));
  f.write('alpha/references/more.md', 'More.\n');
  git(f.root, 'add', '-A');
  git(f.root, 'commit', '-q', '-m', 'second');
  const c = spawnSync('git', ['clone', '-q', '--depth', '1', `file://${f.root}`, path.join(dest, 'c')], { encoding: 'utf8', env: GIT_ENV });
  assert.equal(c.status, 0, c.stderr);
  const shallow = cli(path.join(dest, 'c'), '--require-base', '--base-ref', 'origin/main', '--json');
  assert.equal(shallow.status, 2, shallow.stderr);
  assert.match(shallow.stderr, /shallow clone/);
});

test('the command line: --require-base demands --base-ref and refuses --base-catalog in its place', (t) => {
  const f = repo(t);
  const alone = cli(f.root, '--require-base', '--json');
  assert.equal(alone.status, 2);
  assert.match(alone.stderr, /--require-base needs --base-ref/);
  const catalogOnly = cli(f.root, '--require-base', '--base-catalog', path.join(f.root, 'catalog.json'), '--json');
  assert.equal(catalogOnly.status, 2);
  assert.match(catalogOnly.stderr, /--require-base needs --base-ref/);
  const both = cli(f.root, '--require-base', '--base-ref', 'main', '--base-catalog', path.join(f.root, 'catalog.json'), '--json');
  assert.equal(both.status, 2);
  assert.match(both.stderr, /drop --base-catalog/);
});

test('the command line: --base-ref runs the growth guard, and a bootstrap is logged', (t) => {
  const f = repo(t);
  f.write('alpha/scripts/a.sh', H13_SCRIPT);
  const subject = `env:alpha:scripts/a.sh@${sha256(H13_SCRIPT).slice(0, 16)}`;
  f.write(HYGIENE_BASELINE_FILE, JSON.stringify({ format: 1, baseline_violations: [{ rule: 'H13', subject, wp: 'W19-HYGIENE' }] }));
  const r = cli(f.root, '--require-base', '--base-ref', 'main', '--json');
  assert.equal(r.status, 1, r.stderr);
  assert.deepEqual(growthSubjects(r.json.errors), [`baseline-added:H13:${subject}`]);
  assert.deepEqual(r.json.hygiene_bootstrap, []);

  const fresh = repo(t, { config: null, baseline: null });
  fresh.write(HYGIENE_CONFIG_FILE, JSON.stringify(emptyConfig()));
  const boot = cli(fresh.root, '--require-base', '--base-ref', 'main', '--json');
  assert.ok(boot.json, boot.stderr);
  assert.deepEqual(growthSubjects(boot.json.errors), []);
  assert.deepEqual(boot.json.hygiene_bootstrap, ['baseline', 'config']);
  assert.equal(boot.json.warnings.filter((w) => w.startsWith('hygiene growth guard bootstrap:')).length, 2);
  // The plain output prints the bootstrap as a warning line.
  const plain = spawnSync(process.execPath, [path.join(REPO_ROOT, 'scripts/check-catalog.mjs'), '--root', fresh.root, '--require-base', '--base-ref', 'main'], { encoding: 'utf8', env: GIT_ENV });
  assert.match(plain.stdout, /^warning: hygiene growth guard bootstrap: the base main \([0-9a-f]{40}\) has no scripts\/hygiene-config\.json/m);
});

// A push to main. main takes direct pushes, which no pull request check sees, so the
// catalog workflow judges each push against the commit main held before it
// (github.event.before), passed to --base-ref as a commit id.

test('the command line on a push to main: judged against the commit before the push, a new entry pinned to the pushed content fails', (t) => {
  const f = repo(t);
  const before = git(f.root, 'rev-parse', 'HEAD').trim();
  // The push: a credential read and a baseline entry pinned to it, committed straight on main.
  f.write('alpha/scripts/a.sh', H13_SCRIPT);
  const subject = `env:alpha:scripts/a.sh@${sha256(H13_SCRIPT).slice(0, 16)}`;
  f.write(HYGIENE_BASELINE_FILE, JSON.stringify({ format: 1, baseline_violations: [{ rule: 'H13', subject, wp: 'W19-HYGIENE' }] }));
  git(f.root, 'add', '-A');
  git(f.root, 'commit', '-q', '-m', 'pushed straight to main');
  // Judged against main as it is after the push, the base already holds the entry and
  // the content, so the push passes: that is the gap a pull request check leaves.
  // (The fixture's own provenance-baseline row count is the one other failure the
  // command reports on it; these tests read only the guard's and H13's.)
  const self = cli(f.root, '--require-base', '--base-ref', 'main', '--json');
  assert.ok(self.json, self.stderr);
  assert.deepEqual(growthSubjects(self.json.errors), []);
  assert.deepEqual(self.json.errors.filter((e) => e.rule === 'H13'), []);
  // Judged against the commit main held before the push, the entry is a new failure.
  const pushed = cli(f.root, '--require-base', '--base-ref', before, '--json');
  assert.equal(pushed.status, 1, pushed.stderr);
  assert.deepEqual(growthSubjects(pushed.json.errors), [`baseline-added:H13:${subject}`]);
  // A push that grows nothing passes against the commit before it.
  const quiet = repo(t);
  const quietBefore = git(quiet.root, 'rev-parse', 'HEAD').trim();
  quiet.write('alpha/references/more.md', 'More.\n');
  git(quiet.root, 'add', '-A');
  git(quiet.root, 'commit', '-q', '-m', 'a reference');
  const ok = cli(quiet.root, '--require-base', '--base-ref', quietBefore, '--json');
  assert.ok(ok.json, ok.stderr);
  assert.deepEqual(growthSubjects(ok.json.errors), []);
  assert.deepEqual(ok.json.errors.filter((e) => /^H\d+$/.test(e.rule)), []);
});

test('the command line on a push to main fails closed when the commit before the push is all zeros, unknown, or gone from rewritten history', (t) => {
  const f = repo(t);
  for (const before of ['0'.repeat(40), 'f'.repeat(40)]) {
    const r = cli(f.root, '--require-base', '--base-ref', before, '--json');
    assert.equal(r.status, 2, `${before}: ${r.stderr}`);
    assert.match(r.stderr, /names no commit/, before);
  }
  // main was rewritten: the commit it held before the push is no longer reachable, so a
  // full clone (as actions/checkout makes with fetch-depth: 0) does not have it.
  f.write('alpha/references/more.md', 'More.\n');
  git(f.root, 'add', '-A');
  git(f.root, 'commit', '-q', '-m', 'the commit main held');
  const lost = git(f.root, 'rev-parse', 'HEAD').trim();
  git(f.root, 'reset', '-q', '--hard', 'HEAD~1');
  f.write('beta/references/other.md', 'Other.\n');
  git(f.root, 'add', '-A');
  git(f.root, 'commit', '-q', '-m', 'the rewritten main');
  const dest = fs.mkdtempSync(path.join(os.tmpdir(), 'rewritten-'));
  t.after(() => fs.rmSync(dest, { recursive: true, force: true }));
  const c = spawnSync('git', ['clone', '-q', `file://${f.root}`, path.join(dest, 'c')], { encoding: 'utf8', env: GIT_ENV });
  assert.equal(c.status, 0, c.stderr);
  const r = cli(path.join(dest, 'c'), '--require-base', '--base-ref', lost, '--json');
  assert.equal(r.status, 2, r.stderr);
  assert.match(r.stderr, /names no commit/);
});

/** The steps of one job of the catalog workflow, each as its own text with the step's indentation removed. */
function workflowSteps(job) {
  const lines = fs.readFileSync(path.join(REPO_ROOT, '.github/workflows/catalog.yml'), 'utf8').split('\n');
  const start = lines.indexOf(`  ${job}:`);
  assert.notEqual(start, -1, `the catalog workflow has no ${job} job`);
  const after = lines.findIndex((l, i) => i > start && /^ {2}\S/.test(l));
  const steps = [];
  for (const l of lines.slice(start + 1, after === -1 ? undefined : after)) {
    if (l.startsWith('      - ')) steps.push([l.slice(8)]);
    else if (steps.length && (l.startsWith('        ') || l.trim() === '')) steps.at(-1).push(l.slice(8));
  }
  return steps.map((s) => s.join('\n'));
}
/** A step's run block (a `run: |` block or a one-line run). */
function runBlock(step) {
  const lines = step.split('\n');
  const i = lines.findIndex((l) => /^run:/.test(l));
  if (i === -1) return null;
  if (!/^run: \|\s*$/.test(lines[i])) return lines[i].replace(/^run: /, '');
  const body = [];
  for (const l of lines.slice(i + 1)) {
    if (l.trim() !== '' && !l.startsWith('  ')) break;
    body.push(l.slice(2));
  }
  return body.join('\n');
}

test('the catalog workflow runs H18 and the growth guard on every pull request and on every push to main', () => {
  const steps = workflowSteps('check');
  const pr = steps.find((s) => /^if: github\.event_name == 'pull_request'$/m.test(s));
  assert.ok(pr, 'no pull request step');
  assert.match(pr, /^ {2}BASE_REF: \$\{\{ github\.base_ref \}\}$/m);
  // The full ref: a tag named origin/<base> cannot stand in for the base branch.
  assert.equal(runBlock(pr), 'node scripts/check-catalog.mjs --require-base --base-ref "refs/remotes/origin/$BASE_REF"');
  const push = steps.find((s) => /^if: github\.event_name == 'push' && github\.ref == 'refs\/heads\/main'$/m.test(s));
  assert.ok(push, 'no step for a push to main');
  assert.match(push, /^shell: bash$/m);
  assert.match(push, /^ {2}BEFORE: \$\{\{ github\.event\.before \}\}$/m);
  assert.match(runBlock(push), /^node scripts\/check-catalog\.mjs --require-base --base-ref "\$BEFORE"$/m);
  // No run block of the workflow writes an expression into the command; values come through env.
  for (const job of ['check', 'releases']) {
    for (const s of workflowSteps(job)) {
      const run = runBlock(s);
      if (run !== null) assert.doesNotMatch(run, /\$\{\{/, s.split('\n')[0]);
    }
  }
});

test('the push step refuses a missing or malformed commit before it runs the check, and passes a commit id through unchanged', (t) => {
  const push = workflowSteps('check').find((s) => /^if: github\.event_name == 'push'/m.test(s));
  assert.ok(push);
  const script = runBlock(push);
  // A stand-in for node that records its arguments, so only the step's own shell logic runs.
  const bin = fs.mkdtempSync(path.join(os.tmpdir(), 'push-step-'));
  t.after(() => fs.rmSync(bin, { recursive: true, force: true }));
  const record = path.join(bin, 'args.txt');
  fs.writeFileSync(path.join(bin, 'node'), `#!/bin/sh\nprintf '%s\\n' "$@" > '${record}'\n`, { mode: 0o755 });
  const step = (before) => {
    fs.rmSync(record, { force: true });
    const r = spawnSync('bash', ['--noprofile', '--norc', '-eo', 'pipefail', '-c', script], {
      encoding: 'utf8', cwd: bin, env: { PATH: `${bin}:/usr/bin:/bin`, BEFORE: before },
    });
    return { status: r.status, stderr: r.stderr, args: fs.existsSync(record) ? fs.readFileSync(record, 'utf8').trim().split('\n') : null };
  };
  const id = 'a'.repeat(40);
  assert.deepEqual(step(id), { status: 0, stderr: '', args: ['scripts/check-catalog.mjs', '--require-base', '--base-ref', id] });
  for (const before of ['0'.repeat(40), '', 'main', 'a'.repeat(39), 'A'.repeat(40), `${'a'.repeat(40)} --json`, '$(touch pwned)']) {
    const r = step(before);
    assert.equal(r.status, 1, JSON.stringify(before));
    assert.equal(r.args, null, `the check ran for ${JSON.stringify(before)}`);
    assert.match(r.stderr, /names no earlier commit/);
  }
  assert.equal(fs.existsSync(path.join(bin, 'pwned')), false);
});

test('the catalog command rejects tracked junk paths from the Git index', (t) => {
  const f = repo(t);
  const bytecode = 'alpha/scripts/__pycache__/a.cpython-315.pyc';
  const desktop = 'beta/references/.DS_Store';
  f.write(bytecode, 'invented fixture bytes');
  git(f.root, 'add', '-f', '--', bytecode);
  git(f.root, 'commit', '-q', '-m', 'track bytecode');
  f.write(desktop, 'invented fixture bytes');
  git(f.root, 'add', '-f', '--', desktop);
  fs.unlinkSync(path.join(f.root, desktop));

  const run = cli(f.root, '--json');
  assert.equal(run.status, 1, run.stderr);
  const findings = run.json.errors.filter((e) => e.rule === 'repository-junk');
  assert.deepEqual(findings.map((e) => e.subject), [bytecode, desktop]);
  for (const finding of findings) {
    assert.ok(finding.message.includes(finding.subject), finding.message);
    assert.match(finding.message, /git rm --cached/);
  }
});

test('a repository junk finding cannot be baselined', (t) => {
  const f = repo(t);
  const bytecode = 'alpha/scripts/a.pyc';
  f.write(bytecode, 'invented fixture bytes');
  git(f.root, 'add', '-f', '--', bytecode);
  const entry = { rule: 'repository-junk', subject: bytecode, wp: 'W19-HYGIENE' };
  f.catalog.baseline_violations = [entry];

  const result = runCheck({
    root: f.root, catalog: f.catalog, builtins: BUILTINS, frozenRows: f.frozenRows,
    hygieneBaseline: [entry], extensions: { items: [], baseline_violations: [entry] },
  });
  assert.ok(result.errors.some((e) => e.rule === entry.rule && e.subject === entry.subject));
  assert.ok(!result.accepted.some((e) => e.rule === entry.rule));
});

test('ignored bytecode and non-Git roots leave the catalog check unchanged', (t) => {
  const f = repo(t);
  const bytecode = 'alpha/scripts/__pycache__/a.pyc';
  f.write('.gitignore', '__pycache__/\n');
  f.write(bytecode, 'invented fixture bytes');
  assert.equal(git(f.root, 'check-ignore', '--', bytecode).trim(), bytecode);
  const args = { catalog: f.catalog, builtins: BUILTINS, provenance: f.provenance, frozenRows: f.frozenRows };
  assert.deepEqual(runCheck({ ...args, root: f.root }).errors, []);

  // A catalog fixture inside a parent checkout must not scan the parent's index.
  git(f.root, 'add', '-f', '--', bytecode);
  const nested = path.join(f.root, 'nested');
  for (const { path: folder } of f.catalog.items)
    fs.cpSync(path.join(f.root, folder), path.join(nested, folder), { recursive: true });
  assert.deepEqual(runCheck({ ...args, root: nested }).errors, []);
});

test('the catalog command checks the checkout index despite an alternate Git index', (t) => {
  const f = repo(t);
  const bytecode = 'alpha/scripts/a.pyc';
  f.write(bytecode, 'invented fixture bytes');
  git(f.root, 'add', '-f', '--', bytecode);
  const command = path.join(REPO_ROOT, 'scripts/check-catalog.mjs');
  const result = spawnSync(process.execPath, [command, '--root', f.root, '--json'], {
    encoding: 'utf8',
    env: { ...GIT_ENV, GIT_INDEX_FILE: path.join(f.root, '.git', 'alternate-index') },
  });
  assert.equal(result.status, 1, result.stderr);
  assert.ok(JSON.parse(result.stdout).errors.some((e) => e.rule === 'repository-junk' && e.subject === bytecode));
});

test('the catalog command exits 2 if Git cannot list the index', (t) => {
  const f = repo(t);
  f.write('.git/index', 'corrupt fixture index');
  const run = cli(f.root, '--json');
  assert.equal(run.status, 2, run.stderr);
  assert.match(run.stderr, /cannot list the Git index/);
});
