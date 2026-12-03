// Known-answer tests for the growth guard of the hygiene baseline and declarations
// (scripts/lib/hygiene-growth.mjs). The inputs are invented; nothing is read from git.

import test from 'node:test';
import assert from 'node:assert/strict';
import { DECLARED_LISTS, hygieneGrowthFailures, parseSubject } from './lib/hygiene-growth.mjs';

const rowPath = (id) => (id === 'alpha' ? 'alpha' : null);
const shaFrom = (files) => (p) => files[p] ?? null;
const base = [{ rule: 'H12', subject: 'egress:alpha:scripts/a.py@aaaaaaaa' }];
const files = { 'alpha/scripts/a.py': 'aaaaaaaa' };
const subjectsOf = (res) => res.map((x) => x.subject);

test('growth: an entry pinning content the base branch already holds passes; a new file or changed content does not', () => {
  assert.deepEqual(hygieneGrowthFailures({ headBaseline: base, baseBaseline: base, shaOf: shaFrom(files), rowPath }), []);
  const head = [...base, { rule: 'H13', subject: 'env:alpha:scripts/new.py@bbbbbbbb' }];
  assert.deepEqual(subjectsOf(hygieneGrowthFailures({ headBaseline: head, baseBaseline: base, shaOf: shaFrom(files), rowPath })), ['baseline-added:H13:env:alpha:scripts/new.py@bbbbbbbb']);
  // The same file edited in this change: its new content is not on the base branch.
  const edited = [{ rule: 'H12', subject: 'egress:alpha:scripts/a.py@cccccccc' }];
  assert.deepEqual(subjectsOf(hygieneGrowthFailures({ headBaseline: edited, baseBaseline: base, shaOf: shaFrom(files), rowPath })), ['baseline-added:H12:egress:alpha:scripts/a.py@cccccccc']);
});

test('growth: a re-keyed entry is allowed only when the entry it replaces is removed in the same change', () => {
  const rekeyed = [{ rule: 'H12', subject: 'egress:alpha:scripts/a.py@cccccccc', rekeyed_from: 'egress:alpha:scripts/a.py@aaaaaaaa' }];
  assert.deepEqual(hygieneGrowthFailures({ headBaseline: rekeyed, baseBaseline: base, shaOf: shaFrom(files), rowPath }), []);
  // The old entry is still there: the re-key adds a second acceptance, which is refused.
  const both = [...base, ...rekeyed];
  assert.equal(hygieneGrowthFailures({ headBaseline: both, baseBaseline: base, shaOf: shaFrom(files), rowPath }).length, 1);
});

test('growth: an unpinned entry is never newly added, and a missing base baseline compares with nothing', () => {
  const unpinned = [...base, { rule: 'H5', subject: 'summary-tool:alpha:essays' }];
  assert.deepEqual(subjectsOf(hygieneGrowthFailures({ headBaseline: unpinned, baseBaseline: base, shaOf: shaFrom(files), rowPath })), ['baseline-added:H5:summary-tool:alpha:essays']);
  assert.deepEqual(hygieneGrowthFailures({ headBaseline: unpinned, baseBaseline: null, shaOf: shaFrom(files), rowPath }), []);
});

test('growth: a declaration may not be added, widened by a file or host, or added to a declared list', () => {
  const baseConfig = { egress_declared: [{ id: 'alpha', files: { 'scripts/a.py': ['example.org'] } }], prompt_text_allow: [] };
  const same = JSON.parse(JSON.stringify(baseConfig));
  assert.deepEqual(hygieneGrowthFailures({ baseConfig, headConfig: same, shaOf: () => null, rowPath }), []);
  const newItem = { ...same, egress_declared: [...same.egress_declared, { id: 'beta', files: { 'x.py': ['example.org'] } }] };
  assert.deepEqual(subjectsOf(hygieneGrowthFailures({ baseConfig, headConfig: newItem, shaOf: () => null, rowPath })), ['declared-added:egress_declared:beta']);
  const newFile = { ...same, egress_declared: [{ id: 'alpha', files: { 'scripts/a.py': ['example.org'], 'scripts/b.py': ['example.org'] } }] };
  assert.deepEqual(subjectsOf(hygieneGrowthFailures({ baseConfig, headConfig: newFile, shaOf: () => null, rowPath })), ['declared-added:egress_declared:alpha:scripts/b.py']);
  const newHost = { ...same, egress_declared: [{ id: 'alpha', files: { 'scripts/a.py': ['example.org', 'evil.example'] } }] };
  assert.deepEqual(subjectsOf(hygieneGrowthFailures({ baseConfig, headConfig: newHost, shaOf: () => null, rowPath })), ['declared-added:egress_declared:alpha:scripts/a.py']);
  const newAllow = { ...same, prompt_text_allow: ['alpha'] };
  assert.deepEqual(subjectsOf(hygieneGrowthFailures({ baseConfig, headConfig: newAllow, shaOf: () => null, rowPath })), ['declared-added:prompt_text_allow:alpha']);
  assert.ok(DECLARED_LISTS.includes('prompt_text_allow'));
  assert.deepEqual(hygieneGrowthFailures({ baseConfig: null, headConfig: newAllow, shaOf: () => null, rowPath }), []);
});

test('parseSubject reads a file subject, a two-path H2 subject and an unpinned one', () => {
  assert.deepEqual(parseSubject('egress:alpha:scripts/a.py@aaaaaaaa'), { kind: 'egress', id: 'alpha', rel: 'scripts/a.py', sha: 'aaaaaaaa' });
  assert.deepEqual(parseSubject('path:alpha:SKILL.md:references/x.md@12345678'), { kind: 'path', id: 'alpha', rel: 'SKILL.md', sha: '12345678' });
  assert.deepEqual(parseSubject('summary-tool:alpha:essays'), { kind: 'summary-tool', id: 'alpha', rel: 'essays', sha: null });
});

test('growth: every configuration key is guarded, body_line_cap and canonical_untrusted_content included', () => {
  const baseConfig = { format: 1, description: 'a', body_line_cap: 500, canonical_untrusted_content: 'reading/references/untrusted-content.md', prompt_text_allow: ['alpha'], egress_declared: [] };
  const judge = (head) => subjectsOf(hygieneGrowthFailures({ baseConfig, headConfig: head, shaOf: () => null, rowPath }));
  assert.deepEqual(judge({ ...baseConfig }), []);
  // body_line_cap: raising it loosens H6; lowering it tightens; a value that falls back to the default 500 counts as 500.
  assert.deepEqual(judge({ ...baseConfig, body_line_cap: 501 }), ['declared-changed:body_line_cap']);
  assert.deepEqual(judge({ ...baseConfig, body_line_cap: 100000 }), ['declared-changed:body_line_cap']);
  assert.deepEqual(judge({ ...baseConfig, body_line_cap: 400 }), []);
  assert.deepEqual(judge({ ...baseConfig, body_line_cap: 'unlimited' }), []);
  const tight = { ...baseConfig, body_line_cap: 300 };
  const raise = (head) => subjectsOf(hygieneGrowthFailures({ baseConfig: tight, headConfig: head, shaOf: () => null, rowPath }));
  assert.deepEqual(raise({ ...tight, body_line_cap: undefined }), ['declared-changed:body_line_cap']);
  assert.deepEqual(raise({ ...tight, body_line_cap: 'unlimited' }), ['declared-changed:body_line_cap']);
  // canonical_untrusted_content: blanking it switches H17 off, and pointing it elsewhere moves the reference copy.
  assert.deepEqual(judge({ ...baseConfig, canonical_untrusted_content: '' }), ['declared-changed:canonical_untrusted_content']);
  assert.deepEqual(judge({ ...baseConfig, canonical_untrusted_content: null }), ['declared-changed:canonical_untrusted_content']);
  assert.deepEqual(judge({ ...baseConfig, canonical_untrusted_content: 'other/untrusted-content.md' }), ['declared-changed:canonical_untrusted_content']);
  const removed = { ...baseConfig }; delete removed.canonical_untrusted_content;
  assert.deepEqual(judge(removed), ['declared-changed:canonical_untrusted_content']);
  // A key the guard has no rule for fails on any change, so a later setting cannot slip through.
  assert.deepEqual(judge({ ...baseConfig, new_exemption_list: ['alpha'] }), ['declared-added:new_exemption_list:alpha']);
  assert.deepEqual(judge({ ...baseConfig, new_switch: true }), ['declared-changed:new_switch']);
  // Tightening and the free keys pass.
  assert.deepEqual(judge({ ...baseConfig, prompt_text_allow: [] }), []);
  assert.deepEqual(judge({ ...baseConfig, format: 2, description: 'b' }), []);
});
