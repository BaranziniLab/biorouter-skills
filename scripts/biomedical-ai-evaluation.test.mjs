// Made by the Baranzini Lab (Wanjun Gu, UCSF).
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { REPO_ROOT } from './lib/repo.mjs';

test('biomedical-ai-evaluation: Python unit tests pass', () => {
  const skill = path.join(REPO_ROOT, 'biomedical-ai-evaluation');
  const env = { ...process.env, PYTHONDONTWRITEBYTECODE: '1' };
  // Synthetic runner tests set CI themselves when exercising the attendance guard.
  delete env.CI;
  const result = spawnSync('python3', ['-I', '-B', '-m', 'unittest', 'discover', '-s', 'tests'], {
    cwd: skill,
    env,
    encoding: 'utf8',
    timeout: 120000,
  });
  assert.ifError(result.error);
  assert.equal(result.status, 0, `${result.stdout}\n${result.stderr}`);
  assert.match(result.stderr, /\nOK\s*$/, 'unittest reports OK');
});
