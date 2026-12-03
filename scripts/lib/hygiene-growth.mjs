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
// declaration, a new file or host in an egress declaration, or a new value in
// any declared list fails the guard. The owner makes those in a change of its
// own. Nothing here is run or fetched; the base files are read with git.
//
// No dependencies.

export const GROWTH_RULE = 'baseline-growth';

/** The declared lists of hygiene-config.json whose added values fail the guard. */
export const DECLARED_LISTS = ['shared_references', 'vendored_copies', 'env_read_declared', 'body_cap_allow', 'prompt_text_allow', 'eval_folder_allow', 'tool_screen_allow'];

const fail = (subject, message) => ({ rule: GROWTH_RULE, subject, message, refs: [] });
const key = (e) => `${e.rule}\u0000${e.subject}`;
const list = (x) => (Array.isArray(x) ? x : []);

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
    for (const name of DECLARED_LISTS) {
      const had = list(baseConfig[name]);
      const keyOf = (v) => (typeof v === 'string' ? v : JSON.stringify(v));
      const hadKeys = new Set([...had].map(keyOf));
      for (const v of list(headConfig[name])) if (!hadKeys.has(keyOf(v))) out.push(fail(`declared-added:${name}:${keyOf(v)}`, `${name} gains ${keyOf(v)}; a declaration is an owner decision, made in a change of its own`));
    }
  }
  return out;
}
