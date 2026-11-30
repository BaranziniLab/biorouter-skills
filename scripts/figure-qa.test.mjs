import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { REPO_ROOT } from './lib/repo.mjs';

test('plot-script QA reports savefig options without counting them as issues', (t) => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'figure-qa-'));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  const fixture = path.join(dir, 'plot.py');
  const checker = path.join(REPO_ROOT, 'figure-qa/scripts/check_plot_script.py');
  const source = [
    'import matplotlib.pyplot as plt',
    'plt.savefig("default.png")',
    'plt.savefig("opaque.png", transparent=False, bbox_inches=None)',
    'plt.savefig("cropped.png", transparent=True, bbox_inches="tight")',
    'plt.savefig("configured.png", transparent=use_alpha, bbox_inches=crop)',
    'plt.savefig("kwargs.png", **options)',
  ].join('\n');

  const checkSource = (sourceText) => {
    fs.writeFileSync(fixture, sourceText);
    const result = spawnSync('python3', ['-I', checker, fixture, '--journal', 'nature'], {
      encoding: 'utf8',
      timeout: 5000,
    });
    assert.ifError(result.error);
    return result;
  };

  const clean = checkSource(source);
  assert.equal(clean.status, 0, clean.stderr);
  const report = JSON.parse(clean.stdout);
  assert.deepEqual(report.savefig_calls, [
    {},
    { transparent: false, bbox_inches: null },
    { transparent: true, bbox_inches: 'tight' },
    { _dynamic: ['transparent', 'bbox_inches'] },
    { _has_kwargs_spread: true },
  ]);
  assert.deepEqual(report.issues, []);
  assert.equal(report.summary.issue_count, 0);

  const undersized = checkSource(source + '\nplt.rcParams["font.size"] = 4\n');
  assert.equal(undersized.status, 1, undersized.stderr);
  const undersizedReport = JSON.parse(undersized.stdout);
  assert.deepEqual(undersizedReport.issues.map(({ kind }) => kind), ['font_size_below_journal']);
  assert.equal(undersizedReport.summary.issue_count, 1);
});
