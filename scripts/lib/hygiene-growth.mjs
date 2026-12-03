// The growth guard of the hygiene baseline and of the hygiene declarations
// (scripts/hygiene-baseline.json, scripts/hygiene-config.json).
//
// A baseline entry accepts one failure that exists today. A pull request may
// not add one for a new failure: an entry is allowed only when it pins content
// that is already on the base branch, byte for byte (its sha8 matches the base
// file), or when it re-keys an entry the base branch already had (rekeyed_from)
// and removes that entry in the same change. A failure in a file the change
// adds or edits is fixed in that file, never baselined. An unpinned entry (no
// file and content hash) is never newly added.
//
// A declaration is a security decision: a new egress or credential-read
// declaration, a new file or host in an egress declaration, a new value in
// any declared list, a higher body_line_cap, or a changed or blanked value
// (canonical_untrusted_content) fails the guard. Every key of the configuration
// is judged, and a key the guard has no rule for fails on any change. Tightening
// (a smaller cap, a removed value) passes. The owner makes the loosening ones in
// a change of its own. Nothing here is run or fetched; the base files are read with git.
//
// No dependencies.

export const GROWTH_RULE = 'baseline-growth';

/** The declared lists the configuration carries today (listed for reference and tests; the guard itself reads every key, so a list added later is guarded too). */
export const DECLARED_LISTS = ['shared_references', 'vendored_copies', 'env_read_declared', 'body_cap_allow', 'prompt_text_allow', 'eval_folder_allow', 'tool_screen_allow'];
/** Keys whose change loosens nothing: the file's format number and its description. */
const FREE_KEYS = new Set(['format', 'description']);
/** The cap a missing or non-integer body_line_cap falls back to (the rule's own default). */
const DEFAULT_BODY_LINE_CAP = 500;

const fail = (subject, message) => ({ rule: GROWTH_RULE, subject, message, refs: [] });
const key = (e) => `${e.rule}\u0000${e.subject}`;
const list = (x) => (Array.isArray(x) ? x : []);
const keyOf = (v) => (typeof v === 'string' ? v : JSON.stringify(v));
const effectiveCap = (v) => (Number.isInteger(v) ? v : DEFAULT_BODY_LINE_CAP);

/**
 * Every key of the configuration is judged, not a list of keys: a key the guard
 * has no rule for fails when it changes at all, so a setting added to the rules
 * later cannot be loosened through a gap here. egress_declared has its own
 * file-and-host comparison (above); the rest are judged by shape:
 *   - body_line_cap: a higher effective cap fails (a missing or non-integer value is the default, 500);
 *   - a list: a value the base list lacks fails (removing one tightens, so passes);
 *   - a string (canonical_untrusted_content) or any other value: any change fails, blanking included,
 *     because a changed path or an emptied one switches the rule it feeds off or points it elsewhere.
 * format and description are free.
 */
export function configLoosening(headConfig, baseConfig) {
  const out = [];
  const keys = new Set([...Object.keys(headConfig ?? {}), ...Object.keys(baseConfig ?? {})]);
  for (const name of keys) {
    if (FREE_KEYS.has(name) || name === 'egress_declared') continue;
    const was = baseConfig?.[name];
    const now = headConfig?.[name];
    if (name === 'body_line_cap') {
      if (effectiveCap(now) > effectiveCap(was)) out.push(fail('declared-changed:body_line_cap', `body_line_cap goes from ${effectiveCap(was)} to ${effectiveCap(now)}; a longer SKILL.md body is an owner decision, made in a change of its own`));
      continue;
    }
    if (Array.isArray(was) || Array.isArray(now)) {
      const had = new Set(list(was).map(keyOf));
      for (const v of list(now)) if (!had.has(keyOf(v))) out.push(fail(`declared-added:${name}:${keyOf(v)}`, `${name} gains ${keyOf(v)}; a declaration is an owner decision, made in a change of its own`));
      continue;
    }
    if (JSON.stringify(was ?? null) !== JSON.stringify(now ?? null))
      out.push(fail(`declared-changed:${name}`, `${name} changes from ${JSON.stringify(was ?? null)} to ${JSON.stringify(now ?? null)}; the guard cannot tell that a change here is no looser, so it is an owner decision, made in a change of its own`));
  }
  return out;
}

/** A subject such as egress:item:rel@sha8 or path:item:file:target@sha8: { rel, sha } (rel is the first path segment). */
export function parseSubject(subject) {
  const m = /^([a-z-]+):([^:]+):(.+?)(?:@([0-9a-f]{8}))?$/.exec(String(subject));
  if (!m) return null;
  return { kind: m[1], id: m[2], rel: m[3].split(':')[0], sha: m[4] ?? null };
}

/**
 * The failures a change adds to the hygiene baseline and the declarations.
 * `baseBaseline` and `baseConfig` are null when the base branch has no such file
 * (the first change that lands one is reviewed as a whole, and nothing can be
 * compared with it). `shaOf(path)` returns the sha8 of a path on the base branch,
 * or null when it is absent there. `rowPath(id)` gives an item's folder.
 */
export function hygieneGrowthFailures({ headBaseline = [], baseBaseline = null, headConfig = {}, baseConfig = null, shaOf = () => null, rowPath = () => null }) {
  const out = [];
  if (baseBaseline) {
    const baseKeys = new Set(baseBaseline.map(key));
    const headKeys = new Set(headBaseline.map(key));
    for (const e of headBaseline) {
      if (baseKeys.has(key(e))) continue;
      const rekey = typeof e.rekeyed_from === 'string' ? baseBaseline.find((b) => `${b.rule}\u0000${b.subject}` === `${e.rule}\u0000${e.rekeyed_from}`) : null;
      if (rekey && !headKeys.has(key(rekey))) continue;
      const p = parseSubject(e.subject);
      const folder = p ? rowPath(p.id) : null;
      if (p?.sha && folder && shaOf(`${folder}/${p.rel}`) === p.sha) continue;
      out.push(fail(`baseline-added:${e.rule}:${e.subject}`, `${e.rule} ${e.subject} is a new failure in this change; a baseline entry may pin only content the base branch already holds (${p?.sha ? 'this file changed or is new' : 'the entry carries no file and content hash'}). Fix the item instead.`));
    }
  }
  if (baseConfig) {
    const headEgress = list(headConfig.egress_declared);
    const baseEgress = new Map(list(baseConfig.egress_declared).map((d) => [d?.id, d]));
    for (const d of headEgress) {
      const was = baseEgress.get(d?.id);
      if (!was) {
        out.push(fail(`declared-added:egress_declared:${d?.id}`, `egress_declared gains ${d?.id}; a new egress declaration is an owner decision, made in a change of its own`));
        continue;
      }
      const wasFiles = was.files ?? {};
      for (const [rel, hosts] of Object.entries(d?.files ?? {})) {
        if (!(rel in wasFiles)) out.push(fail(`declared-added:egress_declared:${d.id}:${rel}`, `egress_declared for ${d.id} gains the file ${rel}`));
        else {
          const had = new Set(wasFiles[rel]);
          const gained = list(hosts).filter((h) => !had.has(h));
          if (gained.length) out.push(fail(`declared-added:egress_declared:${d.id}:${rel}`, `egress_declared for ${d.id} gains the host ${gained.join(', ')} for ${rel}`));
        }
      }
    }
    out.push(...configLoosening(headConfig, baseConfig));
  }
  return out;
}
