import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { test } from 'node:test';
import {
  assertCandidateDigest,
  assertCatalogCheck,
  assertExactReleaseInputs,
  assertMainHead,
  assertReleaseState,
  hostedReleaseOptions,
  newDownloadCountLines,
  readOptionalGitHubJson,
} from './lib/hosted-release-preflight.mjs';

const sha = 'a'.repeat(40);
const candidate = 'b'.repeat(64);
const previous = 'c'.repeat(64);
const repo = { full_name: 'BaranziniLab/biorouter-skills' };
const success = { status: 'completed', conclusion: 'success' };
const step = { name: 'Catalog check', ...success };
const evidence = { sha, runId: 101, jobId: 202 };
const main = { ref: 'refs/heads/main', object: { type: 'commit', sha } };
const run = {
  id: evidence.runId, path: '.github/workflows/catalog.yml', repository: repo, head_repository: repo,
  head_branch: 'main', head_sha: sha, event: 'push', run_attempt: 2, ...success,
};
const job = {
  id: evidence.jobId, run_id: run.id, run_attempt: run.run_attempt, name: 'check', head_sha: sha,
  steps: [step], ...success,
};

test('accepts the completed catalog step from the exact main push and run attempt', () => {
  assert.doesNotThrow(() => assertMainHead(main, sha));
  assert.doesNotThrow(() => assertCatalogCheck(evidence, run, job));
  assert.doesNotThrow(() => assertCandidateDigest('office-toolkit', candidate, candidate));
});

test('binds the package and its shared inputs to the checked commit in a sparse checkout', (t) => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'hosted-release-inputs-'));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  const git = (...args) => execFileSync('git', ['-c', 'core.hooksPath=/dev/null', ...args], { cwd: root, encoding: 'utf8' }).trim();
  const files = [
    'catalog.json', 'LICENSE', 'provenance-baseline.json', 'scripts/check-catalog.mjs', 'scripts/verify-release.mjs',
    'scripts/lib/build.mjs', 'scripts/lib/catalog-rules.mjs', 'scripts/lib/frontmatter.mjs', 'scripts/lib/hygiene-growth.mjs',
    'scripts/lib/hygiene-rules.mjs', 'scripts/lib/provenance-baseline.mjs', 'scripts/lib/provenance-md.mjs',
    'scripts/lib/repo.mjs', 'scripts/lib/stub.mjs', 'scripts/lib/zip.mjs', 'office-toolkit/SKILL.md',
    'unselected-package/SKILL.md',
  ];
  const write = (rel, content) => {
    const filename = path.join(root, rel);
    fs.mkdirSync(path.dirname(filename), { recursive: true });
    fs.writeFileSync(filename, content);
  };
  for (const file of files) write(file, `fixture ${file}\n`);
  git('init', '--quiet', '--object-format=sha1');
  git('add', '--', ...files);
  git('-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid', '-c', 'commit.gpgsign=false',
    'commit', '--quiet', '-m', 'Create synthetic publishing inputs');
  const commit = git('rev-parse', 'HEAD');
  git('sparse-checkout', 'set', '--no-cone', ...files.slice(0, -1).map((file) => `/${file}`));
  const check = () => assertExactReleaseInputs(root, commit, ['office-toolkit']);
  assert.equal(fs.existsSync(path.join(root, 'unselected-package')), false);
  assert.doesNotThrow(check);

  write('catalog.json', 'modified catalog');
  assert.throws(check, /differs from the checked commit: catalog.json/);
  write('catalog.json', 'fixture catalog.json\n');

  write('office-toolkit/extra.txt', 'untracked package file');
  assert.throws(check, /unexpected file or mode in release inputs: office-toolkit\/extra.txt/);
  fs.unlinkSync(path.join(root, 'office-toolkit/extra.txt'));

  fs.unlinkSync(path.join(root, 'office-toolkit/SKILL.md'));
  fs.symlinkSync('../catalog.json', path.join(root, 'office-toolkit/SKILL.md'));
  assert.throws(check, /unexpected file or mode in release inputs: office-toolkit\/SKILL.md/);
});

test('rejects stale main or a ref that is not the main branch', () => {
  for (const ref of [
    { ...main, ref: 'refs/tags/main' },
    { ...main, object: { ...main.object, type: 'tag' } },
    { ...main, object: { ...main.object, sha: 'd'.repeat(40) } },
  ]) {
    assert.throws(() => assertMainHead(ref, sha), /current main commit/);
  }
});

test('rejects an unrelated, incomplete or unsuccessful workflow run', () => {
  for (const change of [
    { id: 102 }, { path: '.github/workflows/other.yml' }, { head_branch: 'staging' },
    { head_sha: 'd'.repeat(40) }, { event: 'workflow_dispatch' }, { run_attempt: 0 },
    { repository: { full_name: 'other/biorouter-skills' } }, { head_repository: { full_name: 'other/biorouter-skills' } },
    { status: 'in_progress' }, { conclusion: 'failure' },
  ]) {
    assert.throws(() => assertCatalogCheck(evidence, { ...run, ...change }, job), /successful catalog workflow/);
  }
});

test('rejects a job from another run or attempt, or an absent, duplicate or failed step', () => {
  for (const change of [
    { id: 203 }, { name: 'releases' }, { run_id: 102 }, { run_attempt: 1 },
    { head_sha: 'd'.repeat(40) }, { status: 'queued' }, { conclusion: 'neutral' },
  ]) {
    assert.throws(() => assertCatalogCheck(evidence, run, { ...job, ...change }), /same catalog run attempt/);
  }
  for (const steps of [
    [], [step, step], [{ ...step, name: 'Catalog check details' }],
    [{ ...step, status: 'in_progress' }], [{ ...step, conclusion: 'skipped' }],
  ]) {
    assert.throws(() => assertCatalogCheck(evidence, run, { ...job, steps }), /successful Catalog check step/);
  }
});

test('requires a reviewed digest and expected prior state for each requested release', () => {
  const options = {
    hostedPreflight: sha, actionsRun: run.id, actionsJob: job.id,
    ids: ['office-toolkit', 'sql-duckdb-analytics'],
    candidates: [`office-toolkit=${candidate}`, `sql-duckdb-analytics=${candidate}`],
    previous: ['office-toolkit=new', `sql-duckdb-analytics=${previous}`],
  };
  assert.equal(hostedReleaseOptions(options).candidate.get('office-toolkit'), candidate);
  assert.throws(() => hostedReleaseOptions({ ...options, candidates: ['office-toolkit=bad'] }), /invalid --candidate/);
  assert.throws(() => hostedReleaseOptions({ ...options, candidates: options.candidates.slice(0, 1) }), /one entry/);
  assert.throws(() => hostedReleaseOptions({ ...options, candidates: [...options.candidates, options.candidates[0]] }), /invalid --candidate/);
  assert.throws(() => hostedReleaseOptions({ ...options, ids: ['outside-scope'] }), /authorized/);
  assert.throws(() => hostedReleaseOptions({ ...options, previous: ['office-toolkit=new', 'sql-duckdb-analytics=new'] }), /existing asset/);
  assert.throws(() => assertCandidateDigest('office-toolkit', previous, candidate), /reviewed candidate digest/);
});

test('accepts only the expected current release and rollback asset', () => {
  const row = { id: 'sql-duckdb-analytics', release: { tag: 'skill-sql-duckdb-analytics', asset: 'sql-duckdb-analytics.zip' } };
  const asset = { id: 404, name: row.release.asset, digest: `sha256:${previous}`, state: 'uploaded', download_count: 3 };
  const release = { id: 303, draft: false, tag_name: row.release.tag, assets: [asset] };
  assert.deepEqual(assertReleaseState(row, previous, release), { releaseId: 303, assetId: 404, downloads: 3 });
  assert.throws(() => assertReleaseState(row, candidate, release), /expected rollback asset/);
  assert.throws(() => assertReleaseState(row, previous, null), /expected rollback asset/);
  assert.throws(() => assertReleaseState(row, previous, { ...release, assets: [asset, asset] }), /expected rollback asset/);
  assert.throws(() => assertReleaseState(row, 'new', release), /already exists/);
  assert.equal(assertReleaseState(row, 'new', null), null);
});

test('preserves download counts only for the exact current asset', () => {
  const row = { id: 'sql-duckdb-analytics', release: { tag: 'skill-sql-duckdb-analytics', asset: 'sql-duckdb-analytics.zip' } };
  const prefix = `${row.release.tag}\t404\t${row.release.asset}\t`;
  const existing = `${prefix}3\n`;
  const current = new Map([[row.id, { assetId: 404, downloads: 5 }]]);
  assert.equal(newDownloadCountLines('', [row], current), `${prefix}5\n`);
  assert.equal(newDownloadCountLines(existing, [row], current), '');
  for (const saved of [
    existing.replace('404', '405'), existing.replace('.zip', '.tar'), existing + existing,
    `${prefix}-1\n`, `${prefix}3.5\n`, `${prefix}\n`,
  ]) {
    assert.throws(() => newDownloadCountLines(saved, [row], current), /do not identify the current asset/);
  }
});

test('distinguishes a GitHub 404 from other lookup failures and invalid success bodies', () => {
  const endpoint = 'repos/BaranziniLab/biorouter-skills/releases/tags/skill-office-toolkit';
  const error = (stdout) => () => { throw Object.assign(new Error('gh exited'), { status: 1, stdout }); };
  const ok = (body) => () => `HTTP/2.0 200 OK\r\nContent-Type: application/json\r\n\r\n${body}`;
  assert.equal(readOptionalGitHubJson(error('HTTP/2.0 404 Not Found\r\n'), endpoint), null);
  assert.throws(() => readOptionalGitHubJson(error('HTTP/2.0 403 Forbidden\r\n'), endpoint), /could not read/);
  assert.throws(() => readOptionalGitHubJson(error(''), endpoint), /could not read/);
  assert.throws(() => readOptionalGitHubJson(ok('null'), endpoint), /invalid GitHub response/);
  assert.deepEqual(readOptionalGitHubJson(ok('{"id":303}'), endpoint), { id: 303 });
});
