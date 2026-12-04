// The growth guard of the hygiene baseline and of the hygiene declarations
// (scripts/hygiene-baseline.json, scripts/hygiene-config.json).
//
// A baseline entry accepts one failure that exists today. A pull request may
// not add one for a new failure: an entry is allowed only when it pins content
// that is already on the base branch, byte for byte, in an item the base
// already checked (its pin, at least 16 hex characters of the file's SHA-256,
// matches the base file of an active base row at the same folder), or when it re-keys
// an entry the base branch already had (rekeyed_from) and removes that entry in
// the same change. A re-key moves only the content pin: the rule, the kind, the
// item and the path stay the same, and each base entry is re-keyed at most once.
// The security rules H11 to H15 are never re-keyed: a change to a file with a
// security finding fixes the finding in that file, or the owner declares it in
// hygiene-config.json in a change of its own. A failure in a file the change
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

/** The rules whose entries are never re-keyed (hidden Unicode, egress, credential reads, pipes into a shell, prompt-override text). */
export const SECURITY_RULES = Object.freeze(['H11', 'H12', 'H13', 'H14', 'H15']);
/** The fewest hex characters of a SHA-256 a baseline pin may carry. */
export const MIN_PIN_HEX = 16;
/** The pin length the baseline used before that floor (2026-12-01 to 2026-12-04); read only on the base side of a re-key. */
const LEGACY_PIN_HEX = 8;

/**
 * A subject such as egress:item:rel@pin or path:item:file:target@pin:
 * { kind, id, rest, rel, sha }. rest is everything between the item and the pin
 * (the file, and for H2 and H4 the target it names); rel is its first segment,
 * the file. A pin shorter than 16 hex characters is not read as a pin, so the
 * entry counts as unpinned (minPin lowers that floor for the base side of a
 * re-key only).
 */
export function parseSubject(subject, { minPin = MIN_PIN_HEX } = {}) {
  const m = new RegExp(String.raw`^([a-z0-9-]+):([^:]+):(.+?)(?:@([0-9a-f]{${minPin},64}))?$`).exec(String(subject));
  if (!m) return null;
  return { kind: m[1], id: m[2], rest: m[3], rel: m[3].split(':')[0], sha: m[4] ?? null };
}

/**
 * Why a head entry's rekeyed_from does not let it in (null when it does). The
 * re-key must name a base entry of the same rule that this change removes and
 * that no other head entry re-keys, keep the kind, the item and the path (the
 * whole subject but its pin), and carry a pin of its own. H11 to H15 are refused.
 */
function rekeyRefusal(e, { baseBaseline, headKeys, claimed }) {
  if (SECURITY_RULES.includes(e.rule)) return `${e.rule} is a security rule (H11 to H15), whose entries are never re-keyed; fix the finding in the file, or the owner declares it in hygiene-config.json in a change of its own`;
  const was = baseBaseline.find((b) => key(b) === `${e.rule}\u0000${e.rekeyed_from}`);
  if (!was) return `no ${e.rule} entry on the base branch has the subject ${e.rekeyed_from}`;
  if (headKeys.has(key(was))) return `the entry it replaces (${was.subject}) is still in the baseline`;
  if (claimed.has(key(was))) return `another entry already re-keys ${was.subject}`;
  const now = parseSubject(e.subject);
  // The base entry was accepted on the base branch and may carry a pin from
  // before the 16-character floor; its pin is set aside, never trusted.
  const then = parseSubject(was.subject, { minPin: LEGACY_PIN_HEX });
  if (!now?.sha) return `${e.subject} carries no content pin of at least ${MIN_PIN_HEX} hex characters`;
  if (!then || then.kind !== now.kind || then.id !== now.id || then.rest !== now.rest)
    return `a re-key keeps the kind, the item and the path (${then ? `${then.kind}:${then.id}:${then.rest}` : was.subject}) and moves only the content pin`;
  return null;
}

/**
 * The failures a change adds to the hygiene baseline and the declarations.
 * `baseBaseline` and `baseConfig` are the base branch's. A half is skipped only
 * when `bootstrap.baseline` or `bootstrap.config` says the base does not hold
 * that file yet (its one-time bootstrap, which the caller reports); a null base
 * half without that flag is compared as empty, so every head entry or
 * declaration counts as new. `shaOf(path)` returns the full SHA-256 hex of a
 * path on the base branch, or null when it is absent there. `rowPath(id)` gives
 * an item's folder in the change, and `baseRowPath(id)` its folder on the base
 * branch when it is an active row there (null otherwise): content the base
 * holds counts only when the base already checked it, under the same item at
 * the same folder, so a row that is new, reactivated or moved onto another
 * item's folder cannot pin files the base never judged as its own.
 */
export function hygieneGrowthFailures({ headBaseline = [], baseBaseline = null, headConfig = {}, baseConfig = null, bootstrap = {}, shaOf = () => null, rowPath = () => null, baseRowPath = () => null }) {
  const out = [];
  if (bootstrap.baseline !== true) out.push(...baselineGrowth({ headBaseline, baseBaseline, shaOf, rowPath, baseRowPath }));
  if (bootstrap.config !== true) out.push(...configGrowth(headConfig, baseConfig));
  return out;
}

function baselineGrowth({ headBaseline, baseBaseline, shaOf, rowPath, baseRowPath }) {
  const out = [];
  const baseEntries = list(baseBaseline);
  const baseKeys = new Set(baseEntries.map(key));
  const headKeys = new Set(list(headBaseline).map(key));
  const claimed = new Set();
  for (const e of list(headBaseline)) {
    if (baseKeys.has(key(e))) continue;
    let refused = '';
    if (typeof e.rekeyed_from === 'string') {
      const why = rekeyRefusal(e, { baseBaseline: baseEntries, headKeys, claimed });
      if (!why) {
        claimed.add(`${e.rule}\u0000${e.rekeyed_from}`);
        continue;
      }
      refused = ` Its rekeyed_from is refused: ${why}.`;
    }
    const p = parseSubject(e.subject);
    const folder = p ? rowPath(p.id) : null;
    const checked = Boolean(folder) && baseRowPath(p.id) === folder;
    const held = p?.sha && checked ? shaOf(`${folder}/${p.rel}`) : null;
    if (typeof held === 'string' && held.startsWith(p.sha)) continue;
    const why = !p?.sha ? `the entry carries no file and content pin of at least ${MIN_PIN_HEX} hex characters`
      : !checked ? `${p.id} is not an active row at ${folder ?? 'its folder'} on the base branch, so the base never checked this file as its own`
      : 'this file changed or is new';
    out.push(fail(`baseline-added:${e.rule}:${e.subject}`, `${e.rule} ${e.subject} is a new failure in this change; a baseline entry may pin only content the base branch already holds (${why}). Fix the item instead.${refused}`));
  }
  return out;
}

function configGrowth(headConfig, baseConfig) {
  const out = [];
  const base = baseConfig ?? {};
  const head = headConfig ?? {};
  const headEgress = list(head.egress_declared);
  const baseEgress = new Map(list(base.egress_declared).map((d) => [d?.id, d]));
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
  out.push(...configLoosening(head, base));
  return out;
}
