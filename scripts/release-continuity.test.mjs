import test from 'node:test';
import assert from 'node:assert/strict';
import { assessContinuity, releaseMetadata } from './release-continuity.mjs';

const digest = 'a'.repeat(64);
const item = () => ({
  id: 'example', path: 'example', status: 'active', version: '1.0.0',
  release: { tag: 'skill-example', asset: 'example.zip', sha256: digest },
});
const entry = (sha, type = 'blob') => ({ mode: type === 'tree' ? '040000' : '100644', type, sha });
const tree = () => new Map([
  ['LICENSE', entry('1'.repeat(40))],
  ['provenance-baseline.json', entry('2'.repeat(40))],
  ['scripts/build-zip.mjs', entry('3'.repeat(40))],
  ['scripts/lib', entry('4'.repeat(40), 'tree')],
  ['scripts/verify-release.mjs', entry('5'.repeat(40))],
  ['example', entry('6'.repeat(40), 'tree')],
]);
const catalog = () => ({ format: 2, items: [item()] });
const metadata = () => new Map([['example', {
  isDraft: false, pageInfo: { hasNextPage: false },
  assets: [{ name: 'example.zip', digest: `sha256:${digest}` }],
}]]);

function assess(overrides = {}) {
  return assessContinuity(
    overrides.anchor || catalog(), overrides.current || catalog(),
    overrides.anchorTree || tree(), overrides.currentTree || tree(),
    overrides.provenIds || ['example'], overrides.releases || metadata(),
  );
}

test('matching source inputs and asset metadata establish continuity', () => {
  const result = assess();
  assert.deepEqual(result.failures, []);
  assert.equal(result.counts.proven, 1);
  assert.equal(result.counts.metadataMatches, 1);
});

test('changed catalog row, source tree, or builder input is rejected', () => {
  const current = catalog();
  current.items[0].version = '1.0.1';
  assert.match(assess({ current }).failures.join('\n'), /catalog row differs/);
  const changedTree = tree();
  changedTree.set('example', entry('7'.repeat(40), 'tree'));
  assert.match(assess({ currentTree: changedTree }).failures.join('\n'), /package input tree changed/);
  const changedBuilder = tree();
  changedBuilder.set('scripts/lib', entry('8'.repeat(40), 'tree'));
  assert.match(assess({ currentTree: changedBuilder }).failures.join('\n'), /global package input changed/);
});

test('missing, incomplete, pending, and mismatched release metadata fail closed', () => {
  assert.match(assess({ releases: new Map() }).failures.join('\n'), /metadata is unavailable/);
  assert.match(assess({ releases: new Map([['example', null]]) }).failures.join('\n'), /unpublished/);
  const incomplete = metadata();
  incomplete.get('example').pageInfo.hasNextPage = true;
  assert.match(assess({ releases: incomplete }).failures.join('\n'), /incomplete/);
  const badDigest = metadata();
  badDigest.get('example').assets[0].digest = `sha256:${'b'.repeat(64)}`;
  assert.match(assess({ releases: badDigest }).failures.join('\n'), /asset digest/);
  const pending = catalog();
  pending.items[0].release.sha256 = null;
  assert.match(assess({ current: pending }).failures.join('\n'), /digest is missing/);
});

test('unproven rows and changed Git attributes are reported', () => {
  const unproven = assess({ provenIds: [] });
  assert.equal(unproven.counts.pending, 1);
  assert.match(unproven.failures.join('\n'), /no anchored source-package proof/);
  const currentTree = tree();
  currentTree.set('example/.gitattributes', entry('9'.repeat(40)));
  assert.match(assess({ currentTree }).failures.join('\n'), /Git attributes changed/);
});


test('release API failures and incomplete results cannot prove metadata', async () => {
  const failed = await releaseMetadata([item()], 'fixture-token', async () => ({ ok: false, status: 503 }));
  assert.equal(failed.output.size, 0);
  assert.match(failed.invalid.join('\n'), /HTTP 503/);
  const incomplete = await releaseMetadata([item()], 'fixture-token', async () => ({
    ok: true, json: async () => ({ errors: [{ message: 'fixture error' }] }),
  }));
  assert.equal(incomplete.output.size, 0);
  assert.match(incomplete.invalid.join('\n'), /incomplete release metadata/);
});

test('release API requests only named GitHub metadata fields', async () => {
  let requested;
  const found = await releaseMetadata([item()], 'fixture-token', async (url, options) => {
    requested = { url, options };
    return { ok: true, json: async () => ({ data: { repository: { r0: {
      isDraft: false, releaseAssets: { nodes: [{ name: 'example.zip', digest: `sha256:${digest}` }],
        pageInfo: { hasNextPage: false } },
    } } } }) };
  });
  assert.equal(requested.url, 'https://api.github.com/graphql');
  assert.equal(requested.options.redirect, 'error');
  const query = JSON.parse(requested.options.body).query;
  assert.match(query, /releaseAssets/);
  assert.doesNotMatch(query, /downloadUrl|body|source|content/i);
  assert.equal(found.invalid.length, 0);
  assert.deepEqual(assess({ releases: found.output }).failures, []);
});
