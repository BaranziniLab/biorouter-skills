import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { REPO_ROOT } from './lib/repo.mjs';

// The ledger script's Python tests (the refusal of a non-object ledger line, the stderr
// title-match signal) run here, so the catalog workflow's `node --test scripts/*.test.mjs`
// step fails when one of them does.
test('literature-landscape-review: lit_ledger.py unit tests pass', () => {
  const skill = path.join(REPO_ROOT, 'literature-landscape-review');
  const result = spawnSync('python3', ['-I', '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_scripts.py'], {
    cwd: skill,
    encoding: 'utf8',
    timeout: 120000,
  });
  assert.ifError(result.error);
  assert.equal(result.status, 0, `${result.stdout}\n${result.stderr}`);
  assert.match(result.stderr, /\nOK\s*$/, 'unittest reports OK');
});
