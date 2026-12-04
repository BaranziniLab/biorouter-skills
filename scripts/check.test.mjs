// Mutant tests for the folder checks in check-catalog.mjs, on a throwaway repository.

import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { runCheck } from './check-catalog.mjs';
import { BUILTINS, clone, makeFixture, row } from './lib/fixture-repo.mjs';
import { stubFiles } from './lib/stub.mjs';

const rules = (res) => res.errors.map((e) => `${e.rule}:${e.subject}`).sort();

function run(mutate = () => {}) {
  const fx = makeFixture();
  const catalog = clone(fx.catalog);
  mutate({ ...fx, catalog });
  return runCheck({ root: fx.root, catalog, builtins: BUILTINS, frozenRows: fx.frozenRows });
}

test('the fixture passes', () => {
  assert.deepEqual(rules(run()), []);
});

test('a folder without a row fails, and so does a row without a folder', () => {
  assert.deepEqual(rules(run(({ write }) => write('delta/SKILL.md', '---\nname: delta\n---\n'))), ['folder:unlisted:delta']);
  // A row added after the provenance rules landed is never baselined, so a
  // format 1 row added now also fails PV1.
  assert.deepEqual(rules(run(({ catalog }) => catalog.items.push(row('epsilon')))), ['PV1:format:epsilon', 'folder:missing:epsilon']);
});

test('a frontmatter name that is not the id fails', () => {
  const res = run(({ write }) => write('alpha/SKILL.md', '---\nname: alfa\ndescription: x\nlicense: Apache-2.0\n---\nbody\n'));
  assert.deepEqual(rules(res), ['frontmatter:name:alpha']);
});

test("a component's name is pinned by its row", () => {
  const res = run(({ write }) => write('bio-skills/gamma/one/SKILL.md', '---\nname: renamed\ndescription: x\nlicense: Apache-2.0\n---\nbody\n'));
  assert.deepEqual(rules(res), ['frontmatter:component-name-one:gamma']);
});

test('a component folder without an entry, and an active entry without a folder, both fail', () => {
  assert.deepEqual(rules(run(({ write }) => write('bio-skills/gamma/three/SKILL.md', '---\nname: gamma-three\ndescription: x\nlicense: Apache-2.0\n---\nb\n'))), ['components:unlisted-three:gamma']);
  assert.deepEqual(rules(run(({ root }) => fs.rmSync(path.join(root, 'bio-skills/gamma/two'), { recursive: true }))), ['components:missing-two:gamma']);
});

test('a version bump must reach every SKILL.md of the item', () => {
  const bump = (r) => {
    r.version = '1.1.0';
    r.history.push({ version: '1.1.0', date: '2026-11-22' });
  };
  // A 1.0.0 row may have no metadata.version; a 1.1.0 row may not.
  assert.deepEqual(rules(run(({ catalog }) => bump(catalog.items[0]))), ['version:version-SKILL.md:alpha']);
  const ok = run(({ catalog, write }) => {
    bump(catalog.items[0]);
    write('alpha/SKILL.md', '---\nname: alpha\ndescription: Plots volcanoes\nlicense: Apache-2.0\nmetadata:\n  version: "1.1.0"\n---\nbody\n');
  });
  assert.deepEqual(rules(ok), []);
  const partial = run(({ catalog, write }) => {
    bump(catalog.items[2]);
    write('bio-skills/gamma/one/SKILL.md', '---\nname: gamma-one\ndescription: x\nlicense: Apache-2.0\nmetadata:\n  version: "1.1.0"\n---\nb\n');
  });
  assert.deepEqual(rules(partial), ['version:version-two/SKILL.md:gamma']);
});

test('history must end at the row version and increase', () => {
  assert.deepEqual(rules(run(({ catalog }) => (catalog.items[0].history = [{ version: '0.9.0' }]))), ['row:history:alpha']);
});

test('a licence line that differs from the row fails, and a refused licence fails the row', () => {
  assert.deepEqual(rules(run(({ write }) => write('beta/SKILL.md', '---\nname: beta\ndescription: x\nlicense: MIT\n---\nb\n'))), ['licence:licence-SKILL.md:beta']);
  const gpl = run(({ catalog }) => {
    catalog.items[1].source = { origin: 'adapted', upstreams: [{ repo: 'x/y', licence: 'GPL-3.0' }], maintained_here: false };
  });
  assert.ok(rules(gpl).includes('row:upstream-licence:beta'));
});

test('MIT upstream text needs a notice file that carries the copyright line and the licence text (PV7)', () => {
  const up = { repo: 'x/y', licence: 'MIT', copyright: 'Copyright (c) 2026 Someone', commit: 'abcdef1' };
  const adapt = (catalog) => {
    catalog.items[0].source = { origin: 'adapted', upstreams: [up], maintained_here: false };
  };
  const mit = 'Permission is hereby granted, free of charge, to any person obtaining a copy\nof this software.\n';
  assert.deepEqual(rules(run(({ catalog }) => adapt(catalog))), ['PV7:notice:alpha']);
  const missing = run(({ catalog }) => {
    adapt(catalog);
    catalog.items[0].notice_file = 'LICENSE-UPSTREAM';
  });
  assert.deepEqual(rules(missing), ['PV7:notice:alpha']);
  const wrong = run(({ catalog, write }) => {
    adapt(catalog);
    catalog.items[0].notice_file = 'LICENSE-UPSTREAM';
    write('alpha/LICENSE-UPSTREAM', `MIT License\nCopyright (c) 2025 Someone Else\n\n${mit}`);
  });
  assert.deepEqual(rules(wrong), ['PV7:notice-copyright:alpha:x/y']);
  const noText = run(({ catalog, write }) => {
    adapt(catalog);
    catalog.items[0].notice_file = 'LICENSE-UPSTREAM';
    write('alpha/LICENSE-UPSTREAM', 'MIT License\nCopyright (c) 2026 Someone\n');
  });
  assert.deepEqual(rules(noText), ['PV7:notice-licence:alpha:MIT']);
  const right = run(({ catalog, write }) => {
    adapt(catalog);
    catalog.items[0].notice_file = 'LICENSE-UPSTREAM';
    write('alpha/LICENSE-UPSTREAM', `MIT License\nCopyright (c) 2026 Someone\n\n${mit}`);
  });
  assert.deepEqual(rules(right), []);
  // Format 1 keeps the old rule: an MIT upstream must record its copyright line.
  const unrecorded = run(({ catalog, write }) => {
    catalog.items[0].source = { origin: 'adapted', upstreams: [{ ...up, copyright: null }], maintained_here: false };
    catalog.items[0].notice_file = 'LICENSE-UPSTREAM';
    write('alpha/LICENSE-UPSTREAM', `MIT License\nCopyright (c) 2026 Someone\n\n${mit}`);
  });
  assert.deepEqual(rules(unrecorded), ['PV7:notice-copyright:alpha:x/y']);
  assert.match(unrecorded.errors[0].message, /records no copyright line for x\/y/);
  // An Apache-2.0 upstream's licence names no holder, so a null copyright passes (code-simplifier, playground).
  const apache = run(({ catalog, write }) => {
    catalog.items[0].source = { origin: 'adapted', upstreams: [{ ...up, licence: 'Apache-2.0', copyright: null }], maintained_here: false };
    catalog.items[0].notice_file = 'LICENSE-UPSTREAM';
    write('alpha/LICENSE-UPSTREAM', 'Apache License\nTERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION\nEND OF TERMS AND CONDITIONS\n');
  });
  assert.deepEqual(rules(apache), []);
});

test('a merged row needs its generated stub and a complete redirect', () => {
  const merge = (catalog) => {
    const b = catalog.items[1];
    b.status = 'superseded_by:alpha';
    b.version = '1.1.0';
    b.history.push({ version: '1.1.0', date: '2026-11-22' });
    catalog.items[0].aliases = ['beta'];
  };
  // The old folder is still there, so the stub check fails.
  assert.deepEqual(rules(run(({ catalog }) => merge(catalog))), ['stub:stub:beta']);
  const stubbed = run(({ catalog, root }) => {
    merge(catalog);
    fs.rmSync(path.join(root, 'beta'), { recursive: true });
    fs.mkdirSync(path.join(root, 'beta'));
    for (const [n, t] of Object.entries(stubFiles(catalog.items[1], catalog))) fs.writeFileSync(path.join(root, 'beta', n), t);
  });
  assert.deepEqual(rules(stubbed), []);
  const noAlias = run(({ catalog, root }) => {
    merge(catalog);
    catalog.items[0].aliases = [];
    fs.rmSync(path.join(root, 'beta'), { recursive: true });
    fs.mkdirSync(path.join(root, 'beta'));
    for (const [n, t] of Object.entries(stubFiles(catalog.items[1], catalog))) fs.writeFileSync(path.join(root, 'beta', n), t);
  });
  assert.deepEqual(rules(noAlias), ['D4:alias:skill:beta']);
});

test('a hand-edited stub fails', () => {
  const res = run(({ catalog, root }) => {
    const b = catalog.items[1];
    b.status = 'retired';
    b.retired = { reason: 'no longer maintained' };
    b.version = '1.1.0';
    b.history.push({ version: '1.1.0', date: '2026-11-22' });
    fs.rmSync(path.join(root, 'beta'), { recursive: true });
    fs.mkdirSync(path.join(root, 'beta'));
    fs.writeFileSync(path.join(root, 'beta', 'SKILL.md'), `${stubFiles(b, catalog)['SKILL.md']}\nextra\n`);
  });
  assert.deepEqual(rules(res), ['stub:stub:beta']);
});

test('the D6 shell check runs over the single skills of the repository', () => {
  const res = run(({ catalog, write }) => {
    const shared = ['## When to use', 'Use for planning.', 'Verify the inputs.', 'Report the results.'];
    const words = ['apple', 'berry', 'cherry', 'damson', 'elderflower', 'fig'];
    for (const [i, id] of ['s1', 's2', 's3', 's4', 's5', 's6'].entries()) {
      write(`${id}/SKILL.md`, `---\nname: ${id}\ndescription: ${words[i]}\nlicense: Apache-2.0\n---\n# ${id}\n${shared.join('\n')}\n`);
      catalog.items.push(row(id));
    }
  });
  const d6 = rules(res).filter((r) => !r.startsWith('PV1:format:'));
  assert.deepEqual(d6, ['D6:shell:s1', 'D6:shell:s2', 'D6:shell:s3', 'D6:shell:s4', 'D6:shell:s5', 'D6:shell:s6']);
  assert.equal(rules(res).length, 12, 'and each of the six new format 1 rows fails PV1');
});

test('a baseline entry silences its failure until its work package is done', () => {
  const res = run(({ catalog, write }) => {
    write('beta/SKILL.md', '---\nname: beta\ndescription: x\nlicense: MIT\n---\nb\n');
    catalog.baseline_violations = [{ rule: 'licence', subject: 'licence-SKILL.md:beta', wp: 'WP-17' }];
  });
  assert.deepEqual(rules(res), []);
  const done = run(({ catalog, write }) => {
    write('beta/SKILL.md', '---\nname: beta\ndescription: x\nlicense: MIT\n---\nb\n');
    catalog.baseline_violations = [{ rule: 'licence', subject: 'licence-SKILL.md:beta', wp: 'WP-17' }];
    catalog.done_work_packages = ['WP-17'];
  });
  assert.deepEqual(rules(done), ['licence:licence-SKILL.md:beta']);
});

test('jobs.json must carry the same screen settings as the rules library', async () => {
  const { DEFAULT_SIMILARITY_THRESHOLD, DEFAULT_COMPONENT_SIMILARITY_THRESHOLD, DEFAULT_GENERIC_WORDS } = await import('./lib/catalog-rules.mjs');
  const fx = makeFixture();
  const jobs = { similarity_threshold: DEFAULT_SIMILARITY_THRESHOLD, component_similarity_threshold: DEFAULT_COMPONENT_SIMILARITY_THRESHOLD, generic_words: [...DEFAULT_GENERIC_WORDS], builtin: [], required: [] };
  assert.deepEqual(rules(runCheck({ root: fx.root, catalog: fx.catalog, builtins: BUILTINS, jobs, frozenRows: fx.frozenRows })), []);
  const drift = runCheck({ root: fx.root, catalog: fx.catalog, builtins: BUILTINS, jobs: { ...jobs, similarity_threshold: 0.4 }, frozenRows: fx.frozenRows });
  assert.deepEqual(rules(drift), ['jobs:rules-drift']);
});

test("a bundle's optional biorouter-package.json must agree with its row", () => {
  const good = run(({ write }) => write('bio-skills/gamma/biorouter-package.json', JSON.stringify({ id: 'gamma', displayName: 'Gamma', version: '1.0.0' })));
  assert.deepEqual(rules(good), []);
  const bad = run(({ write }) => write('bio-skills/gamma/biorouter-package.json', JSON.stringify({ id: 'gamma', displayName: 'Gamma', version: '0.9.0' })));
  assert.deepEqual(rules(bad), ['package:package-json:gamma']);
});

test('a retired extension may pass its name to the skill that took over its job, and only by saying so', () => {
  const ext = (retired) => ({
    format: 1,
    items: [{ id: 'alphaagent', display_name: 'Alpha Agent', status: 'retired', job: 'fixture.alpha-remote', retired }],
  });
  const check = (extensions) => {
    const fx = makeFixture();
    return runCheck({ root: fx.root, catalog: clone(fx.catalog), builtins: BUILTINS, extensions, frozenRows: fx.frozenRows });
  };
  const d2 = (res) => rules(res).filter((r) => r.startsWith('D2:'));
  assert.deepEqual(d2(check(ext({ reason: 'x', name_passes_to: 'skill:alpha' }))), []);
  assert.equal(d2(check(ext({ reason: 'x' }))).length, 1);
  assert.equal(d2(check(ext({ reason: 'x', name_passes_to: 'skill:beta' }))).length, 1);
});

test('two look-alike rows of the app extension catalog do not fail this repository', () => {
  const ext = (id, name) => ({ id, display_name: name, status: 'active', job: `fixture.${id}`, summary: 'Query protein structure databases and fetch protein structure records', keywords: ['protein', 'structure', 'database'] });
  const check = (items) => {
    const fx = makeFixture();
    return runCheck({ root: fx.root, catalog: clone(fx.catalog), builtins: BUILTINS, extensions: { format: 1, items }, frozenRows: fx.frozenRows });
  };
  const d3 = (res) => rules(res).filter((r) => r.startsWith('D3:'));
  assert.deepEqual(d3(check([ext('proteinone', 'Protein One'), ext('proteintwo', 'Protein Two')])), []);
});

test('a superseded component keeps its folder only as the generated redirect stub', () => {
  const supersede = (catalog) => {
    const g = catalog.items.find((r) => r.id === 'gamma');
    g.components.two = { ...g.components.two, status: 'superseded_by:alpha', display_name: 'Gamma Two' };
    return g;
  };
  // The old content is still there, so the folder is not just a stub.
  assert.deepEqual(rules(run(({ catalog }) => supersede(catalog))), ['components:inactive-two:gamma']);
  const stub = (catalog, root, extra = '') => {
    const g = supersede(catalog);
    const entry = g.components.two;
    const text = stubFiles({ id: entry.name, display_name: entry.display_name, status: entry.status, version: g.version }, catalog)['SKILL.md'];
    fs.rmSync(path.join(root, 'bio-skills/gamma/two'), { recursive: true });
    fs.mkdirSync(path.join(root, 'bio-skills/gamma/two'), { recursive: true });
    fs.writeFileSync(path.join(root, 'bio-skills/gamma/two/SKILL.md'), text + extra);
  };
  assert.deepEqual(rules(run(({ catalog, root }) => stub(catalog, root))), []);
  // A hand-edited stub, and a stub beside other files, both fail.
  assert.deepEqual(rules(run(({ catalog, root }) => stub(catalog, root, '\nextra\n'))), ['components:inactive-two:gamma']);
  assert.deepEqual(
    rules(run(({ catalog, root }) => {
      stub(catalog, root);
      fs.writeFileSync(path.join(root, 'bio-skills/gamma/two/usage-guide.md'), 'old\n');
    })),
    ['components:inactive-two:gamma'],
  );
  // A removed component keeps no folder, stub or not.
  assert.deepEqual(
    rules(run(({ catalog }) => {
      supersede(catalog).components.two.status = 'removed';
    })),
    ['components:inactive-two:gamma'],
  );
});

test('a_real_stub_has_the_shape_the_app_reads', () => {
  // The app (J-P06, skill_catalog.rs) carries a saved choice from the stub's
  // `name` to the target named in `metadata.status`, so both must be exact.
  const file = new URL('../bio-skills/machine-learning/causal-ml-dml/SKILL.md', import.meta.url);
  const text = fs.readFileSync(file, 'utf8');
  assert.match(text, /^name: machine-learning-causal-ml-dml$/m);
  assert.match(text, /^ {2}status: "superseded_by:causal-heterogeneity-policy-learning"$/m);
  assert.match(text, /^description: "Moved: /m);
});

test('a cross-kind G1 baseline entry accepts a required job with no owner yet, and goes stale once the app catalog names the owner', async () => {
  const { DEFAULT_SIMILARITY_THRESHOLD, DEFAULT_COMPONENT_SIMILARITY_THRESHOLD, DEFAULT_GENERIC_WORDS } = await import('./lib/catalog-rules.mjs');
  const jobsWith = (owner) => ({ similarity_threshold: DEFAULT_SIMILARITY_THRESHOLD, component_similarity_threshold: DEFAULT_COMPONENT_SIMILARITY_THRESHOLD, generic_words: [...DEFAULT_GENERIC_WORDS], builtin: [], required: [{ job: 'test.alpha', why: 'fixture', owner, planned: 'after the app sync' }] });
  const check = ({ owner, entry = true, jobs = true }) => {
    const fx = makeFixture();
    const catalog = clone(fx.catalog);
    if (entry) catalog.baseline_violations = [{ rule: 'G1', subject: 'owner:test.alpha', wp: 'W19-G1-OWNER', cross_kind: true, since: '2026-12-03', note: 'fixture' }];
    return runCheck({ root: fx.root, catalog, builtins: BUILTINS, jobs: jobs ? jobsWith(owner) : null, frozenRows: fx.frozenRows });
  };
  // The app catalog lists the job with owner null: the claim fails G1, and the entry accepts exactly that.
  assert.deepEqual(rules(check({ owner: null })), []);
  assert.deepEqual(rules(check({ owner: null, entry: false })), ['G1:owner:test.alpha']);
  // The app catalog names the owner: the entry no longer fails and must be removed.
  assert.deepEqual(rules(check({ owner: 'alpha' })), ['baseline:G1::owner:test.alpha']);
  // A cross-kind entry is not read when no app catalog is given (this repository alone).
  assert.deepEqual(rules(check({ owner: null, jobs: false })), []);
});
