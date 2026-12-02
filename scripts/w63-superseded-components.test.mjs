// The eleven components that W63 merges or moves keep their rows and names, and each old folder holds only the
// redirect stub the app reads (J-P06): a saved choice under the old name then carries to the replacement. The checks
// run once catalog.json carries the W63 rows.

import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { splitFrontmatter } from './lib/frontmatter.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const catalog = JSON.parse(fs.readFileSync(path.join(root, 'catalog.json'), 'utf8'));
const map = JSON.parse(fs.readFileSync(path.join(root, 'scripts/fixtures/w63-superseded.json'), 'utf8'));
const byId = new Map(catalog.items.map((r) => [r.id, r]));
const applied = String(byId.get('experimental-design')?.components?.['sample-size']?.status ?? '').startsWith('superseded_by:');
const opts = { skip: applied ? false : 'catalog.json does not carry the W63 rows yet' };

test('every old component keeps its row, names its replacement and holds only its redirect stub', opts, () => {
  for (const m of map.moves) {
    const bundle = byId.get(m.old_bundle);
    const old = bundle.components[m.old_folder];
    assert.ok(old, `${m.old_bundle}/${m.old_folder} keeps its row`);
    assert.equal(old.name, m.old_name, 'the name never moves');
    assert.equal(old.status, `superseded_by:${m.target}`);
    const dir = path.join(root, bundle.path, m.old_folder);
    assert.deepEqual(fs.readdirSync(dir), ['SKILL.md'], `${m.old_name} holds only its stub`);
    const { raw } = splitFrontmatter(fs.readFileSync(path.join(dir, 'SKILL.md'), 'utf8'));
    assert.match(raw, new RegExp(`^name: ${m.old_name}$`, 'm'));
    assert.match(raw, new RegExp(`^ {2}status: "superseded_by:${m.target.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}"$`, 'm'));
  }
});

test('every replacement is active, so a redirect is one step and never a chain', opts, () => {
  for (const m of map.moves) {
    if (m.target_bundle) {
      const comp = Object.values(byId.get(m.target_bundle).components).find((c) => c.name === m.target_name);
      assert.ok(comp, `${m.target} exists`);
      assert.equal(comp.status, 'active');
    } else {
      assert.equal(byId.get(m.target_name)?.status, 'active', `${m.target_name} is an active skill`);
    }
  }
});

test('no old name is reused and every old name is listed once', opts, () => {
  const active = new Set();
  for (const r of catalog.items) {
    if (r.status === 'active') active.add(r.id);
    for (const c of Object.values(r.components ?? {})) if (c.status === 'active') active.add(c.name);
  }
  const seen = new Set();
  for (const m of map.moves) {
    assert.ok(!active.has(m.old_name), `${m.old_name} is not reused`);
    assert.ok(!seen.has(m.old_name), `${m.old_name} appears once`);
    seen.add(m.old_name);
  }
});

test('no live pointer in the biomedical bundles names an old component as a place to go', opts, () => {
  const old = map.moves.map((m) => `${m.old_bundle}/${m.old_folder}`);
  const history = /former|merged|moved|folded|superseded/i;
  const hits = [];
  const walk = (dir) => {
    for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
      const p = path.join(dir, e.name);
      if (e.isDirectory()) {
        // a pipeline bundle is moved by another item, and the old folders hold their stubs
        if (path.relative(path.join(root, 'bio-skills'), p) === 'workflows') continue;
        if (old.includes(path.relative(path.join(root, 'bio-skills'), p).split(path.sep).join('/'))) continue;
        walk(p);
      } else if (e.name.endsWith('.md') && e.name !== 'INDEX.md' && e.name !== 'PROVENANCE.md') {
        fs.readFileSync(p, 'utf8').split('\n').forEach((line, i) => {
          if (history.test(line)) return;
          for (const o of old) if (line.includes(o)) hits.push(`${path.relative(root, p)}:${i + 1} names ${o}`);
        });
      }
    }
  };
  walk(path.join(root, 'bio-skills'));
  assert.deepEqual(hits, []);
});
