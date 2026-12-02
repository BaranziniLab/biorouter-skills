// The hookify block-sensitive-files template: it must read both editor path
// keys (path and file_path) and block when either names a sensitive file.
// The hook script is taken from hookify/SKILL.md and run with sh and jq on
// invented payloads; it only matches strings and never opens the named files.

import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import test from 'node:test';

const skill = readFileSync(new URL('../hookify/SKILL.md', import.meta.url), 'utf8');

function ruleScript() {
  const [, rule] = skill.match(/# --- block-sensitive-files \(block\) ---\n([\s\S]*?)\n  Stop:/) ?? [];
  assert.ok(rule, 'the protected-file rule is present in the template');
  const lines = rule.split('\n');
  const start = lines.findIndex((l) => /^\s*command: \|\s*$/.test(l));
  assert.ok(start >= 0, 'the rule has a block-scalar command');
  const body = [];
  let indent = null;
  for (const line of lines.slice(start + 1)) {
    if (!line.trim()) { body.push(''); continue; }
    const lead = line.match(/^ */)[0].length;
    if (indent === null) indent = lead;
    if (lead < indent) break;
    body.push(line.slice(indent));
  }
  return body.join('\n').trim() + '\n';
}

test('the protected-file rule reads both path and file_path', () => {
  const script = ruleScript();
  assert.ok(script.includes('.tool_input.path?'), 'reads path');
  assert.ok(script.includes('.tool_input.file_path?'), 'reads file_path');
  assert.ok(script.includes('exit 2'), 'blocks with exit 2');
});

const haveJq = spawnSync('jq', ['--version'], { encoding: 'utf8' }).status === 0;

test('the protected-file rule blocks a sensitive file under either key', { skip: haveJq ? false : 'jq is not installed' }, () => {
  const script = ruleScript();
  const run = (payload) => spawnSync('sh', ['-c', script], { input: JSON.stringify(payload), encoding: 'utf8' });
  const cases = [
    [{ tool_input: { command: 'write', path: 'project/.env' } }, 2],
    [{ tool_input: { command: 'write', file_path: 'project/.env' } }, 2],
    [{ tool_input: { file_path: '/home/someone/.ssh/id_rsa' } }, 2],
    [{ tool_input: { path: 'notes/readme.md', file_path: 'config/secrets/token.txt' } }, 2],
    [{ tool_input: { path: '', file_path: 'deploy/server.pem' } }, 2],
    [{ tool_input: { path: 'src/app.py' } }, 0],
    [{ tool_input: { file_path: 'docs/environment.md' } }, 0],
    [{ tool_input: { command: 'view' } }, 0],
    [{ tool_input: { path: 42, file_path: null } }, 0],
  ];
  for (const [payload, status] of cases) {
    const r = run(payload);
    assert.equal(r.status, status, `${JSON.stringify(payload)}: stderr ${r.stderr}`);
    if (status === 2) assert.match(r.stderr, /blocked by hookify/);
    else assert.equal(r.stderr, '');
  }
});
