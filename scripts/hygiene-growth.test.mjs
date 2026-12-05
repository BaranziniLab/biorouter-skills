// Known-answer tests for the growth guard of the hygiene baseline and declarations
// (scripts/lib/hygiene-growth.mjs). The inputs are invented; nothing is read from git.

import test from 'node:test';
import assert from 'node:assert/strict';
import { DECLARED_LISTS, MIN_PIN_HEX, SECURITY_RULES, hygieneGrowthFailures, parseSubject } from './lib/hygiene-growth.mjs';

const rowPath = (id) => ({ alpha: 'alpha', beta: 'beta' }[id] ?? null);
// shaOf gives a base file's full SHA-256 hex; the pins below are its first 16 characters.
const full = (pin) => pin.padEnd(64, '0');
const A = 'aaaaaaaaaaaaaaaa';
const B = 'bbbbbbbbbbbbbbbb';
const C = 'cccccccccccccccc';
const shaFrom = (files) => (p) => (files[p] ? full(files[p]) : null);
const base = [{ rule: 'H12', subject: `egress:alpha:scripts/a.py@${A}` }];
const files = { 'alpha/scripts/a.py': A };
const subjectsOf = (res) => res.map((x) => x.subject);
const guard = (headBaseline, baseBaseline = base, extra = {}) => hygieneGrowthFailures({ headBaseline, baseBaseline, shaOf: shaFrom(files), rowPath, baseRowPath: rowPath, bootstrap: { config: true }, ...extra });

test('growth: an entry pinning content the base branch already holds passes; a new file or changed content does not', () => {
  assert.deepEqual(guard(base), []);
  const head = [...base, { rule: 'H13', subject: `env:alpha:scripts/new.py@${B}` }];
  assert.deepEqual(subjectsOf(guard(head)), [`baseline-added:H13:env:alpha:scripts/new.py@${B}`]);
  // The same file edited in this change: its new content is not on the base branch.
  const edited = [{ rule: 'H12', subject: `egress:alpha:scripts/a.py@${C}` }];
  assert.deepEqual(subjectsOf(guard(edited)), [`baseline-added:H12:egress:alpha:scripts/a.py@${C}`]);
  // A base-held file whose entry the base lacked (a rule that grew in this change) passes on its content.
  assert.deepEqual(guard(base, []), []);
});

test('growth: base-held content counts only for an item the base checked, active and at the same folder', () => {
  const entry = [{ rule: 'H12', subject: `egress:alpha:scripts/a.py@${A}` }];
  assert.deepEqual(guard(entry, []), []);
  // Retired, absent, or somewhere else on the base: the base never judged this file as alpha's.
  for (const baseRowPath of [() => null, (id) => (id === 'alpha' ? 'old-alpha' : null)]) {
    const res = guard(entry, [], { baseRowPath });
    assert.deepEqual(subjectsOf(res), [`baseline-added:H12:egress:alpha:scripts/a.py@${A}`]);
    assert.match(res[0].message, /not an active row at alpha on the base branch/);
  }
  // Without a base row reader the guard accepts no base-held content at all.
  assert.equal(hygieneGrowthFailures({ headBaseline: entry, baseBaseline: [], shaOf: shaFrom(files), rowPath, bootstrap: { config: true } }).length, 1);
});

test('growth: a pin shorter than 16 hex characters is no pin, so a new entry with one is refused even when it matches', () => {
  const short = [{ rule: 'H12', subject: 'egress:alpha:scripts/a.py@aaaaaaaa' }];
  const res = guard(short, []);
  assert.deepEqual(subjectsOf(res), ['baseline-added:H12:egress:alpha:scripts/a.py@aaaaaaaa']);
  assert.match(res[0].message, /no file and content pin of at least 16 hex characters/);
  assert.equal(parseSubject('egress:alpha:scripts/a.py@aaaaaaaa').sha, null);
  assert.equal(MIN_PIN_HEX, 16);
});

test('growth: a non-security re-key passes only when the entry it replaces is removed in the same change', () => {
  const was = [{ rule: 'H6', subject: `body:alpha:SKILL.md@${A}` }];
  const rekeyed = [{ rule: 'H6', subject: `body:alpha:SKILL.md@${C}`, rekeyed_from: `body:alpha:SKILL.md@${A}` }];
  assert.deepEqual(guard(rekeyed, was), []);
  // The old entry is still there: the re-key adds a second acceptance, which is refused.
  const both = [...was, ...rekeyed];
  assert.deepEqual(subjectsOf(guard(both, was)), [`baseline-added:H6:body:alpha:SKILL.md@${C}`]);
  // H2 keeps the target it names: a re-key may not swap one missing path for another in the same file.
  const path = [{ rule: 'H2', subject: `path:alpha:SKILL.md:references/x.md@${A}` }];
  assert.deepEqual(guard([{ rule: 'H2', subject: `path:alpha:SKILL.md:references/x.md@${C}`, rekeyed_from: path[0].subject }], path), []);
  assert.deepEqual(subjectsOf(guard([{ rule: 'H2', subject: `path:alpha:SKILL.md:references/y.md@${C}`, rekeyed_from: path[0].subject }], path)),
    [`baseline-added:H2:path:alpha:SKILL.md:references/y.md@${C}`]);
  // One base entry is re-keyed at most once.
  const twice = [
    { rule: 'H6', subject: `body:alpha:SKILL.md@${C}`, rekeyed_from: `body:alpha:SKILL.md@${A}` },
    { rule: 'H6', subject: `body:alpha:SKILL.md@${B}`, rekeyed_from: `body:alpha:SKILL.md@${A}` },
  ];
  const res = guard(twice, was);
  assert.deepEqual(subjectsOf(res), [`baseline-added:H6:body:alpha:SKILL.md@${B}`]);
  assert.match(res[0].message, /another entry already re-keys/);
  // A base entry pinned before the 16-character floor may be re-keyed onto a 16-character pin.
  const legacy = [{ rule: 'H16', subject: 'eval:alpha:evals@aaaaaaaa' }];
  assert.deepEqual(guard([{ rule: 'H16', subject: `eval:alpha:evals@${C}`, rekeyed_from: legacy[0].subject }], legacy), []);
  assert.deepEqual(subjectsOf(guard([{ rule: 'H16', subject: 'eval:alpha:evals@cccccccc', rekeyed_from: legacy[0].subject }], legacy)), ['baseline-added:H16:eval:alpha:evals@cccccccc']);
});

test('growth: a re-key to another item is refused', () => {
  const was = [{ rule: 'H6', subject: `body:alpha:SKILL.md@${A}` }];
  const res = guard([{ rule: 'H6', subject: `body:beta:SKILL.md@${C}`, rekeyed_from: was[0].subject }], was);
  assert.deepEqual(subjectsOf(res), [`baseline-added:H6:body:beta:SKILL.md@${C}`]);
  assert.match(res[0].message, /keeps the kind, the item and the path/);
});

test('growth: a re-key to another file of the same item, or to another kind, is refused', () => {
  const was = [{ rule: 'H2', subject: `path:alpha:SKILL.md:references/x.md@${A}` }];
  const other = guard([{ rule: 'H2', subject: `path:alpha:references/notes.md:references/x.md@${C}`, rekeyed_from: was[0].subject }], was);
  assert.deepEqual(subjectsOf(other), [`baseline-added:H2:path:alpha:references/notes.md:references/x.md@${C}`]);
  assert.match(other[0].message, /keeps the kind, the item and the path/);
  const desc = [{ rule: 'H6', subject: `body:alpha:SKILL.md@${A}` }];
  assert.deepEqual(subjectsOf(guard([{ rule: 'H6', subject: `description:alpha:SKILL.md@${C}`, rekeyed_from: desc[0].subject }], desc)),
    [`baseline-added:H6:description:alpha:SKILL.md@${C}`]);
});

test('growth: an entry of a security rule (H11 to H15) is never re-keyed, even in the same file', () => {
  assert.deepEqual(SECURITY_RULES, ['H11', 'H12', 'H13', 'H14', 'H15']);
  const kinds = { H11: 'unicode', H12: 'egress', H13: 'env', H14: 'pipe-to-shell', H15: 'prompt-override' };
  for (const [rule, kind] of Object.entries(kinds)) {
    const was = [{ rule, subject: `${kind}:alpha:scripts/a.py@${B}` }];
    // The same file with new content: the old finding's entry would silence every new hit in it.
    const same = guard([{ rule, subject: `${kind}:alpha:scripts/a.py@${C}`, rekeyed_from: was[0].subject }], was);
    assert.deepEqual(subjectsOf(same), [`baseline-added:${rule}:${kind}:alpha:scripts/a.py@${C}`], rule);
    assert.match(same[0].message, /security rule \(H11 to H15\), whose entries are never re-keyed/, rule);
    // Fixing an old finding and moving its acceptance to a new one in another item is refused the same way.
    const moved = guard([{ rule, subject: `${kind}:beta:scripts/b.py@${C}`, rekeyed_from: was[0].subject }], was);
    assert.deepEqual(subjectsOf(moved), [`baseline-added:${rule}:${kind}:beta:scripts/b.py@${C}`], rule);
  }
  // A security entry whose file the base branch already holds still passes on its content.
  assert.deepEqual(guard([{ rule: 'H12', subject: `egress:alpha:scripts/a.py@${A}`, rekeyed_from: `egress:alpha:scripts/a.py@${B}` }], [{ rule: 'H12', subject: `egress:alpha:scripts/a.py@${B}` }]), []);
});

test('growth: a base half is skipped only as its bootstrap; a missing base half is otherwise compared as empty', () => {
  const unpinned = [...base, { rule: 'H5', subject: 'summary-tool:alpha:essays' }];
  assert.deepEqual(subjectsOf(guard(unpinned)), ['baseline-added:H5:summary-tool:alpha:essays']);
  // No base baseline and no bootstrap flag: every entry is new, and only base-held content passes.
  assert.deepEqual(subjectsOf(hygieneGrowthFailures({ headBaseline: unpinned, baseBaseline: null, shaOf: shaFrom(files), rowPath, baseRowPath: rowPath, bootstrap: { config: true } })), ['baseline-added:H5:summary-tool:alpha:essays']);
  // The bootstrap of the baseline (the base holds no baseline file yet) compares nothing.
  assert.deepEqual(hygieneGrowthFailures({ headBaseline: unpinned, baseBaseline: null, shaOf: shaFrom(files), rowPath, bootstrap: { baseline: true, config: true } }), []);
  // The same for the configuration: without its bootstrap flag a missing base config is empty, so every declaration is new.
  const headConfig = { prompt_text_allow: ['alpha'] };
  assert.deepEqual(subjectsOf(hygieneGrowthFailures({ headConfig, baseConfig: null, bootstrap: { baseline: true } })), ['declared-added:prompt_text_allow:alpha']);
  assert.deepEqual(hygieneGrowthFailures({ headConfig, baseConfig: null, bootstrap: { baseline: true, config: true } }), []);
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
  assert.deepEqual(hygieneGrowthFailures({ baseConfig: null, headConfig: newAllow, shaOf: () => null, rowPath, bootstrap: { config: true } }), []);
});

test('growth: a new egress declaration with an empty files map counts as loosening', () => {
  const baseConfig = { egress_declared: [] };
  const headConfig = { egress_declared: [{ id: 'alpha', files: {} }] };
  assert.deepEqual(subjectsOf(hygieneGrowthFailures({ baseConfig, headConfig })), ['declared-added:egress_declared:alpha']);
  assert.deepEqual(hygieneGrowthFailures({ baseConfig: headConfig, headConfig }), []);
});

test('parseSubject reads a file subject, a two-path H2 subject and an unpinned one', () => {
  assert.deepEqual(parseSubject(`egress:alpha:scripts/a.py@${A}`), { kind: 'egress', id: 'alpha', rest: 'scripts/a.py', rel: 'scripts/a.py', sha: A });
  assert.deepEqual(parseSubject(`path:alpha:SKILL.md:references/x.md@${'1234567890abcdef'}`), { kind: 'path', id: 'alpha', rest: 'SKILL.md:references/x.md', rel: 'SKILL.md', sha: '1234567890abcdef' });
  assert.deepEqual(parseSubject('summary-tool:alpha:essays'), { kind: 'summary-tool', id: 'alpha', rest: 'essays', rel: 'essays', sha: null });
  assert.equal(parseSubject('egress:alpha:scripts/a.py@12345678', { minPin: 8 }).sha, '12345678');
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
