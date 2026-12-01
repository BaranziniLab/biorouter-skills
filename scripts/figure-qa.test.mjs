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

const FIGQA = path.join(REPO_ROOT, 'figure-qa');
const SPEC_FILE = path.join(FIGQA, 'references/journal-specs.json');

function scratch(t) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'figure-qa-'));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  return dir;
}

function py(args, options = {}) {
  const result = spawnSync('python3', ['-I', ...args], { encoding: 'utf8', timeout: 10000, ...options });
  assert.ifError(result.error);
  return result;
}

test('the journal-spec data file agrees with the python-visualization publisher profiles', () => {
  const specs = JSON.parse(fs.readFileSync(SPEC_FILE, 'utf8'));
  const profiles = JSON.parse(
    fs.readFileSync(path.join(REPO_ROOT, 'python-visualization/assets/publisher_profiles.json'), 'utf8'),
  ).profiles;
  assert.equal(specs.owner, 'figure-qa');
  for (const [name, venue] of Object.entries(specs.venues)) {
    assert.ok(venue.min_pt > 0 && venue.min_dpi > 0, `${name} needs numeric minimums`);
    const profile = profiles[name];
    if (!profile) continue;
    for (const [key, mm] of Object.entries(venue.widths_mm)) {
      assert.equal(profile.widths_mm[key], mm, `${name} ${key} width differs between the two files`);
    }
  }
});

test('the scripts read journal minimums from the data file, not from private tables', (t) => {
  const dir = scratch(t);
  const fixture = path.join(dir, 'plot.py');
  fs.writeFileSync(fixture, 'import matplotlib as mpl\nmpl.rcParams["font.size"] = 7\n');
  const checker = path.join(FIGQA, 'scripts/check_plot_script.py');
  const specs = JSON.parse(fs.readFileSync(SPEC_FILE, 'utf8'));
  for (const name of Object.keys(specs.venues)) {
    const result = py([checker, fixture, '--journal', name]);
    const minimum = specs.venues[name].min_pt;
    assert.equal(result.status, minimum > 7 ? 1 : 0, `${name}: ${result.stderr}`);
    if (minimum > 7) {
      assert.equal(JSON.parse(result.stdout).issues[0].minimum_pt, minimum);
    }
  }
  for (const file of ['check_plot_script.py', 'check_raster.py']) {
    const text = fs.readFileSync(path.join(FIGQA, 'scripts', file), 'utf8');
    assert.match(text, /journal-specs\.json/, `${file} must load the data file`);
  }
});

test('plot-script QA flags usetex with a sans family unless LaTeX is given a sans face', (t) => {
  const dir = scratch(t);
  const fixture = path.join(dir, 'plot.py');
  const checker = path.join(FIGQA, 'scripts/check_plot_script.py');
  fs.writeFileSync(fixture, 'import matplotlib as mpl\nmpl.rcParams.update({"text.usetex": True, "font.family": "sans-serif"})\n');
  const flagged = py([checker, fixture, '--journal', 'nature']);
  assert.equal(flagged.status, 1);
  assert.deepEqual(JSON.parse(flagged.stdout).issues.map(({ kind }) => kind), ['usetex_with_sans_family']);
  fs.writeFileSync(
    fixture,
    'import matplotlib as mpl\nmpl.rc("text", usetex=True)\nmpl.rcParams["font.family"] = "Arial"\nmpl.rcParams["text.latex.preamble"] = r"\\usepackage{helvet}"\n',
  );
  assert.equal(py([checker, fixture, '--journal', 'nature']).status, 0);
  // A Helvetica font name or a comment about it is not a LaTeX sans package.
  fs.writeFileSync(
    fixture,
    'import matplotlib as mpl\n# uses helvet later\nmpl.rcParams.update({"text.usetex": True, "font.family": "sans-serif", "font.sans-serif": ["Helvetica"]})\n',
  );
  const named = py([checker, fixture, '--journal', 'nature']);
  assert.equal(named.status, 1);
  assert.deepEqual(JSON.parse(named.stdout).issues.map(({ kind }) => kind), ['usetex_with_sans_family']);
  fs.writeFileSync(fixture, 'import matplotlib as mpl\nmpl.rcParams["text.usetex"] = False\nmpl.rcParams["font.family"] = "sans-serif"\n');
  assert.equal(py([checker, fixture]).status, 0);
});

test('semantic checks: spelling, red and green, caption groups, axis limits', (t) => {
  const dir = scratch(t);
  const tool = path.join(FIGQA, 'scripts/semantic_checks.py');
  const write = (name, text) => {
    const file = path.join(dir, name);
    fs.writeFileSync(file, text);
    return file;
  };
  const words = write('words.txt', 'expression\nlevel\ntreated\nvs\ncontrol\nlog\n');
  const svg = write('f.svg', '<svg><text>Expresion level</text><text><tspan>TP53</tspan> treated vs control</text></svg>');

  const spelled = py([tool, 'spelling', '--svg', svg, '--words', words]);
  assert.equal(spelled.status, 1);
  assert.deepEqual(JSON.parse(spelled.stdout).findings.map((f) => f.word), ['Expresion']);
  const allowed = py([tool, 'spelling', '--svg', svg, '--words', words, '--allow', 'expresion']);
  assert.equal(allowed.status, 0);
  const noList = py([tool, 'spelling', '--svg', svg, '--words', path.join(dir, 'missing.txt')]);
  assert.equal(noList.status, 3);
  assert.equal(JSON.parse(noList.stdout).status, 'not_run');

  const redGreen = py([tool, 'colour-state', '--colour', '#D62728', '--colour', '#2CA02C']);
  assert.equal(redGreen.status, 1);
  assert.equal(JSON.parse(redGreen.stdout).findings[0].check, 'red_green_only');
  assert.equal(py([tool, 'colour-state', '--colour', '#D62728', '--colour', '#2CA02C', '--redundant-encoding']).status, 0);
  assert.equal(py([tool, 'colour-state', '--colour', '#0072B2', '--colour', '#E69F00']).status, 0);

  const caption = write('caption.txt', 'Treated mice showed a higher signal than control mice.');
  const groups = py([tool, 'caption-groups', '--caption-file', caption, '--group', 'Control', '--group', 'Treated', '--group', 'Vehicle']);
  assert.equal(groups.status, 1);
  assert.deepEqual(JSON.parse(groups.stdout).findings.map((f) => f.group), ['Vehicle']);

  const values = write('values.csv', 'dose,y\n1,2\n5,3\n12,5\n');
  const limits = py([tool, 'limits', '--limits', '0', '10', '--values-file', values, '--column', 'dose']);
  assert.equal(limits.status, 1);
  assert.equal(JSON.parse(limits.stdout).findings[0].check, 'data_outside_limits');
  assert.equal(py([tool, 'limits', '--limits', '0', '20', '--values-file', values, '--column', 'dose']).status, 0);
  assert.equal(py([tool, 'limits', '--limits', '0', '20', '--values-file', values, '--column', 'nope']).status, 2);

  // Cells that are not numbers are counted and block a clean result.
  const messy = write('messy.csv', 'dose\n1\nn/a\nabc\nnan\n');
  const skipped = py([tool, 'limits', '--limits', '0', '20', '--values-file', messy, '--column', 'dose']);
  assert.equal(skipped.status, 3);
  const skippedReport = JSON.parse(skipped.stdout);
  assert.equal(skippedReport.findings[0].check, 'non_numeric_values_skipped');
  assert.equal(skippedReport.findings[0].count, 3);
  // Only text cells: nothing could be read.
  assert.equal(py([tool, 'limits', '--limits', '0', '20', '--values-file', write('text.csv', 'dose\nn/a\n'), '--column', 'dose']).status, 2);
  // An infinite value lies outside finite limits.
  const inf = py([tool, 'limits', '--limits', '0', '20', '--values-file', write('inf.csv', 'dose\n1\ninf\n1e999\n'), '--column', 'dose']);
  assert.equal(inf.status, 1);
  assert.equal(JSON.parse(inf.stdout).findings[0].check, 'data_outside_limits');
});
