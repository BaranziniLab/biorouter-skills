// Every old component id of the biomedical bundle restructure (W77) resolves to its replacement or is refused
// with the replacement named: the old row says `superseded_by:<bundle>/<name>`, the target is an active component
// whose folder holds that name, and no old name is reused. The check runs once catalog.json carries the new rows.

import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { splitFrontmatter } from './lib/frontmatter.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const catalog = JSON.parse(fs.readFileSync(path.join(root, 'catalog.json'), 'utf8'));
const map = JSON.parse(fs.readFileSync(path.join(root, 'scripts/fixtures/w77-id-map.json'), 'utf8'));
const byId = new Map(catalog.items.map((r) => [r.id, r]));
const applied = byId.has('cancer-genomics');
const opts = { skip: applied ? false : 'catalog.json does not carry the W77 rows yet' };

function frontmatterName(file) {
  const { ok, raw } = splitFrontmatter(fs.readFileSync(file, 'utf8'));
  assert.ok(ok, `${file} has front matter`);
  return /^name:\s*(.+)$/m.exec(raw)?.[1].trim();
}

test('every old component is a superseded row that names its replacement', opts, () => {
  for (const m of map.moves) {
    const old = byId.get(m.old_bundle)?.components?.[m.old_folder];
    assert.ok(old, `${m.old_bundle}/${m.old_folder} keeps its row`);
    assert.equal(old.name, m.old_name);
    assert.equal(old.status, `superseded_by:${m.new_bundle}/${m.new_name}`, `${m.old_name} names ${m.target}`);
  }
});

test('every replacement is an active component whose folder holds its name', opts, () => {
  for (const m of map.moves) {
    const bundle = byId.get(m.new_bundle);
    assert.ok(bundle, `${m.new_bundle} is in the catalog`);
    const comp = bundle.components[m.new_folder];
    assert.ok(comp, `${m.new_bundle}/${m.new_folder} has a row`);
    assert.equal(comp.status, 'active', `${m.target} is active, so no redirect chain`);
    assert.equal(comp.name, m.new_name);
    assert.equal(frontmatterName(path.join(root, bundle.path, m.new_folder, 'SKILL.md')), m.new_name);
  }
});

test('an old folder is gone or holds a stub that names the replacement', opts, () => {
  for (const m of map.moves) {
    const bundle = byId.get(m.old_bundle);
    const file = path.join(root, bundle.path, m.old_folder, 'SKILL.md');
    if (!fs.existsSync(file)) continue;
    const { raw } = splitFrontmatter(fs.readFileSync(file, 'utf8'));
    assert.match(raw, new RegExp(`superseded_by:${m.target.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}`), `${m.old_name} stub`);
  }
});

test('no old name is reused by an active component and every old name is listed once', opts, () => {
  const active = new Set();
  for (const r of catalog.items) {
    for (const c of Object.values(r.components ?? {})) if (c.status === 'active') active.add(c.name);
  }
  const seen = new Set();
  for (const m of map.moves) {
    assert.ok(!active.has(m.old_name), `${m.old_name} is not reused`);
    assert.ok(!seen.has(`${m.old_bundle}/${m.old_name}`), `${m.old_name} appears once`);
    seen.add(`${m.old_bundle}/${m.old_name}`);
  }
});

test('workflows keeps its id with no alias, and the new bundle is a bundle with its own job', opts, () => {
  const wf = byId.get('workflows');
  assert.equal(wf.display_name, 'Analysis Pipelines');
  assert.deepEqual(wf.aliases, []);
  const cg = byId.get('cancer-genomics');
  assert.equal(cg.kind, 'bundle');
  assert.equal(cg.job, 'biomed.cancer-genomics');
  assert.equal(byId.get('reporting').category, 'core');
});

// A skill's "Related skills" lines name `bundle/folder` paths. After a rename or move the old path names nothing, so
// no tracked markdown or example file may still carry one (provenance records keep upstream paths on purpose).
test('no skill text still names an old bundle/folder path', () => {
  const skip = /(^|\/)(PROVENANCE\.md|LICENSE(-UPSTREAM)?|NOTICE|catalog\.json|provenance-baseline\.json|INDEX\.md)$/;
  const old = new Map(map.moves.map((m) => [`${m.old_bundle}/${m.old_folder}`, `${m.new_bundle}/${m.new_folder}`]));
  const pattern = new RegExp(`(?<![\\w/.-])(${[...old.keys()].sort((a, b) => b.length - a.length).map((k) => k.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|')})(?![\\w-])`, 'g');
  const stale = [];
  const walk = (dir) => {
    for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
      if (e.name === '.git' || e.name === 'node_modules' || e.name === 'scripts') continue;
      const full = path.join(dir, e.name);
      if (e.isDirectory()) walk(full);
      else if (/\.(md|py|R|Rmd|qmd|sh|txt|ya?ml)$/.test(e.name) && !skip.test(full)) {
        for (const m of fs.readFileSync(full, 'utf8').matchAll(pattern)) stale.push(`${path.relative(root, full)}: ${m[1]} -> ${old.get(m[1])}`);
      }
    }
  };
  walk(root);
  assert.deepEqual(stale, []);
});

test('workflows.requires names every topic bundle its remaining pipelines cite', opts, () => {
  const wf = byId.get('workflows');
  const bundles = new Set(catalog.items.filter((r) => r.kind === 'bundle').map((r) => r.id));
  const named = new Set();
  for (const [folder, c] of Object.entries(wf.components)) {
    if (c.status !== 'active') continue;
    const dir = path.join(root, wf.path, folder);
    const walk = (d) => {
      for (const e of fs.readdirSync(d, { withFileTypes: true })) {
        const full = path.join(d, e.name);
        if (e.isDirectory()) walk(full);
        else if (e.name.endsWith('.md')) {
          for (const m of fs.readFileSync(full, 'utf8').matchAll(/(?<![\w-])([a-z][a-z0-9-]+)\/[a-z][a-z0-9-]+/g)) {
            if (bundles.has(m[1]) && m[1] !== 'workflows') named.add(m[1]);
          }
        }
      }
    };
    walk(dir);
  }
  named.delete('alignment'); // "alignment/dedup" in prose, not a path
  const requires = new Set(wf.requires);
  assert.deepEqual([...named].filter((b) => !requires.has(b)).sort(), [], 'cited but not required');
  assert.deepEqual([...requires].filter((b) => !named.has(b)).sort(), [], 'required but never cited');
});
