import test from 'node:test';
import assert from 'node:assert/strict';
import { comparePin } from './upstream-drift.mjs';

const base = 'a'.repeat(40);
const head = 'b'.repeat(40);
const pathHead = 'c'.repeat(40);
const repo = 'Example/Repo';
const metadata = { data: { repository: { nameWithOwner: repo, defaultBranchRef: { target: { oid: head } }, object: { oid: base } } } };
const result = (sha, status = 'ahead', ahead = 1, behind = 0) => ({ status, ahead_by: ahead, behind_by: behind, base_commit: { sha: base }, url: `https://api.github.com/repos/${repo}/compare/${base}...${sha}`, commits: [] });

test('snapshot binds path queries and page two is used for both comparisons', () => {
  const calls = [];
  const gh = (args) => {
    calls.push(args);
    if (args[0] === 'graphql') return metadata;
    if (args[0].includes('/commits?')) return [pathHead];
    return result(calls.length === 2 ? head : pathHead);
  };
  const got = comparePin(repo, base, ['docs/a'], gh);
  assert.equal(got.ahead, 1);
  assert.equal(got.pathMoved, true);
  assert.match(calls[2][0], new RegExp(`sha=${head}&path=docs%2Fa`));
  assert.ok([calls[1], calls[3]].every((args) => args[0].endsWith('?per_page=1&page=2')));
});

test('rejects invalid inputs, identity, counts and unexpected diff fields', () => {
  assert.ok(comparePin('../bad', base, [], () => { throw Error(); }).error);
  for (const response of [
    { ...result(head), files: [] },
    { ...result(head), ahead_by: -1 },
    { ...result(head), status: 'identical' },
    { ...result(head), base_commit: { sha: pathHead } },
  ]) {
    let call = 0;
    assert.ok(comparePin(repo, base, [], () => ++call === 1 ? metadata : response).error);
  }
  assert.ok(comparePin(repo, base, [], () => ({ data: { repository: { nameWithOwner: 'Other/Repo', defaultBranchRef: { target: { oid: head } } } } })).error);
});

test('identical and behind paths do not report movement; diverged does', () => {
  for (const [status, ahead, behind, moved] of [['identical', 0, 0, false], ['behind', 0, 1, false], ['diverged', 1, 1, true]]) {
    let n = 0;
    const responses = [metadata, result(head), [pathHead], result(pathHead, status, ahead, behind)];
    assert.equal(comparePin(repo, base, ['doc'], () => responses[n++]).pathMoved, moved);
  }
});
