// The hygiene rules (H1 to H19) of scripts/check-catalog.mjs.
//
// Each rule reads the catalog rows and the skill folders and returns failures
// shaped like the other rules' ({ rule, subject, message, refs }). A rule
// that already exists elsewhere is not repeated here: G1 (a required job has
// one owner) and the duplicate rules D1 to D6 live in catalog-rules.mjs.
//
// Declarations a skill may need (a shared copy, a vendored script, a network
// call, a long body) are written once in scripts/hygiene-config.json, never
// in catalog.json, so a skill cannot excuse itself from inside its own folder.
// Failures that exist today are accepted from scripts/hygiene-baseline.json
// (entries { rule, subject, wp, note }); a new failure is never baselined.
//
// The prompt-override, egress and shell patterns are written for this
// repository from the kinds of text those risks look like. No other project's
// code or wording is copied.
//
// No dependencies.

import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { ORIGINS, jaccard, normalizeName, tokenSet } from './catalog-rules.mjs';
import { listTree } from './repo.mjs';

export const HYGIENE_CONFIG_FILE = 'scripts/hygiene-config.json';
export const HYGIENE_BASELINE_FILE = 'scripts/hygiene-baseline.json';

/** What a description may hold, in characters (the Agent Skills format's own limit). */
export const DESCRIPTION_MAX = 1024;
/** A SKILL.md body longer than this many lines fails unless its item is on body_cap_allow. */
export const BODY_LINE_CAP = 500;
/**
 * Two active items are flagged as look-alikes when they share this many
 * tested-with tools (keywords) and this share of their tool lists. Measured on
 * the 173 rows at 2026-12-01: the closest pairs share 4 tools at 0.21 and 3 at
 * 0.16, and no pair passes 0.21, so these floors catch those pairs and no pair
 * of unrelated skills that happen to share one tool.
 */
export const TOOL_SHARED_MIN = 3;
export const TOOL_JACCARD_MIN = 0.15;
/** Retired text: a heading some vendors paste into every skill (W20 removed it). */
export const REFUSED_STRINGS = Object.freeze(['Citing Scientific Agent Skills']);
/** Largest file read as text, in bytes. */
const MAX_TEXT_BYTES = 2 * 1024 * 1024;
const TEXT_EXT = new Set(['.md', '.txt', '.py', '.r', '.sh', '.bash', '.zsh', '.js', '.mjs', '.cjs', '.ts', '.json', '.yaml', '.yml', '.toml', '.cfg', '.ini', '.R', '.Rmd', '.qmd', '.jl', '.m', '.do', '.sql', '.html', '.css', '.csv', '.tsv']);
const SCRIPT_EXT = new Set(['.py', '.r', '.sh', '.bash', '.zsh', '.js', '.mjs', '.cjs', '.ts', '.jl', '.R', '.do', '.m']);

const fail = (rule, subject, message, refs = []) => ({ rule, subject, message, refs });
const list = (x) => (Array.isArray(x) ? x : []);
const sha = (buf) => crypto.createHash('sha256').update(buf).digest('hex');
/**
 * How many hex characters of a file's SHA-256 a subject pins (@<pin>). Sixteen
 * (64 bits) is the floor: a baseline entry accepts one failure in one exact
 * content, and a short pin would let other content be found that carries it.
 */
export const PIN_HEX = 16;
const pin = (buf) => sha(buf).slice(0, PIN_HEX);
const isActive = (row) => row.status === 'active';

export function readHygieneConfig(root) {
  const p = path.join(root, HYGIENE_CONFIG_FILE);
  if (!fs.existsSync(p)) return emptyConfig();
  return { ...emptyConfig(), ...JSON.parse(fs.readFileSync(p, 'utf8')) };
}

export function emptyConfig() {
  return {
    format: 1,
    body_line_cap: BODY_LINE_CAP,
    body_cap_allow: [],
    shared_references: [],
    vendored_copies: [],
    egress_declared: [],
    env_read_declared: [],
    prompt_text_allow: [],
    eval_folder_allow: [],
    tool_screen_allow: [],
    canonical_untrusted_content: 'untrusted-content-reading/references/untrusted-content.md',
    domains: [],
  };
}

export function readHygieneBaseline(root) {
  const p = path.join(root, HYGIENE_BASELINE_FILE);
  if (!fs.existsSync(p)) return [];
  return list(JSON.parse(fs.readFileSync(p, 'utf8')).baseline_violations);
}

/** Extensions of files read as binary data, never as text. */
const BINARY_EXT = new Set(['.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp', '.ico', '.tif', '.tiff', '.pdf', '.zip', '.gz', '.tgz', '.bz2', '.xz', '.7z', '.tar', '.whl', '.woff', '.woff2', '.ttf', '.otf', '.eot', '.mp3', '.mp4', '.wav', '.mov', '.webm', '.pptx', '.docx', '.xlsx', '.parquet', '.feather', '.h5', '.hdf5', '.rds', '.rdata', '.npy', '.npz', '.pkl', '.pickle', '.so', '.dylib', '.dll', '.exe', '.pyc', '.bam', '.cram', '.bgz', '.svgz']);
/** Largest file the security rules read in full, in bytes; a bigger one fails closed. */
const MAX_SCAN_BYTES = 64 * 1024 * 1024;

/**
 * The shared security scan for H11 to H15 covers every file in an item:
 * any extension, a script with no extension and a notebook included. Only a
 * known binary extension is skipped. A file that cannot be read as text (too
 * large, unreadable, or holding NUL bytes with no UTF-16 mark) is returned with
 * `unscannable` set, and H11 fails on it, so nothing hides by being odd.
 */
export function scanFilesOf(root, row) {
  const abs = path.join(root, row.path ?? '');
  if (!row.path || !fs.existsSync(abs)) return [];
  const out = [];
  for (const f of listTree(abs).files) {
    const ext = path.extname(f.rel);
    if (BINARY_EXT.has(ext.toLowerCase())) continue;
    const entry = { rel: f.rel, abs: f.abs, ext, text: '', sha: '' };
    try {
      const st = fs.statSync(f.abs);
      if (st.size > MAX_SCAN_BYTES) { out.push({ ...entry, unscannable: `larger than ${MAX_SCAN_BYTES >> 20} MiB` }); continue; }
      const buf = fs.readFileSync(f.abs);
      entry.sha = pin(buf);
      if (buf.length >= 2 && ((buf[0] === 0xff && buf[1] === 0xfe) || (buf[0] === 0xfe && buf[1] === 0xff))) {
        const le = buf[0] === 0xff;
        const body = Buffer.from(buf.subarray(2));
        if (!le) body.swap16();
        entry.text = body.toString('utf16le');
      } else if (buf.includes(0)) {
        out.push({ ...entry, unscannable: 'holds NUL bytes and is not UTF-16' });
        continue;
      } else entry.text = buf.toString('utf8');
    } catch (e) {
      out.push({ ...entry, unscannable: `cannot be read (${e.code ?? 'error'})` });
      continue;
    }
    out.push(entry);
  }
  return out;
}

/** The text files of an item's folder: { rel, abs, ext, text }, junk and large or binary files left out. */
export function textFilesOf(root, row) {
  const abs = path.join(root, row.path ?? '');
  if (!row.path || !fs.existsSync(abs)) return [];
  const out = [];
  for (const f of listTree(abs).files) {
    const ext = path.extname(f.rel);
    const base = path.posix.basename(f.rel);
    if (!TEXT_EXT.has(ext) && !TEXT_EXT.has(ext.toLowerCase()) && base !== 'LICENSE' && base !== 'NOTICE') continue;
    const st = fs.statSync(f.abs);
    if (st.size > MAX_TEXT_BYTES) continue;
    const buf = fs.readFileSync(f.abs);
    if (buf.includes(0)) continue;
    out.push({ rel: f.rel, abs: f.abs, ext, text: buf.toString('utf8'), sha: pin(buf) });
  }
  return out;
}

function frontmatterDescription(text) {
  const m = /^---\r?\n([\s\S]*?)\r?\n---/.exec(text);
  if (!m) return null;
  const lines = m[1].split(/\r?\n/);
  const at = lines.findIndex((l) => /^description\s*:/.test(l));
  if (at < 0) return null;
  let value = lines[at].replace(/^description\s*:\s*/, '');
  if (/^[>|][+-]?\s*$/.test(value)) {
    const parts = [];
    for (let i = at + 1; i < lines.length && /^\s+\S/.test(lines[i]); i++) parts.push(lines[i].trim());
    return parts.join(' ');
  }
  if (/^(["']).*\1$/.test(value.trim())) value = value.trim().slice(1, -1);
  const parts = [value];
  for (let i = at + 1; i < lines.length && /^\s+\S/.test(lines[i]); i++) parts.push(lines[i].trim());
  return parts.join(' ').trim();
}

function bodyOf(text) {
  const m = /^---\r?\n[\s\S]*?\r?\n---\r?\n?/.exec(text);
  return m ? text.slice(m[0].length) : text;
}

/** The SKILL.md files of an active item: the folder's own, and each component's. */
function skillMds(files) {
  return files.filter((f) => path.posix.basename(f.rel) === 'SKILL.md');
}

// ---------------------------------------------------------------------------
// H1, an active item has a summary and keywords.

export function ruleH1(rows) {
  const out = [];
  for (const r of rows.filter(isActive)) {
    if (typeof r.summary !== 'string' || !r.summary.trim())
      out.push(fail('H1', `summary:${r.id}`, `${r.id}: an active item needs a non-empty summary`, [`skill:${r.id}`]));
    const kw = list(r.keywords).filter((k) => typeof k === 'string' && k.trim());
    if (!kw.length) out.push(fail('H1', `keywords:${r.id}`, `${r.id}: an active item needs at least one keyword`, [`skill:${r.id}`]));
  }
  return out;
}

// ---------------------------------------------------------------------------
// H2, a relative path named in a SKILL.md or a reference resolves.

const MD_LINK = /\]\(([^)\s#]+)(?:#[^)]*)?\)/g;
const TICK_PATH = /`((?:\.{1,2}\/)?(?:references|scripts|assets|templates|examples|data)\/[A-Za-z0-9_./-]+)`/g;
const PLACEHOLDER = /[<>{}*$%]|\bYYYY\b|\bNAME\b|\bXXX\b|\.\.\.|\bfoo\b|\bbar\b/;

function candidatePaths(text) {
  const found = new Set();
  const scrub = text.replace(/```[\s\S]*?```/g, '');
  for (const m of scrub.matchAll(MD_LINK)) {
    const t = m[1];
    if (/^[a-z][a-z0-9+.-]*:/i.test(t) || t.startsWith('/') || t.startsWith('~') || PLACEHOLDER.test(t)) continue;
    found.add(t);
  }
  for (const m of scrub.matchAll(TICK_PATH)) if (!PLACEHOLDER.test(m[1])) found.add(m[1]);
  return [...found];
}

/** The folders a relative path in a file may be read from: the file's own, each parent up to the item, and the nearest SKILL.md folder. */
function baseFolders(itemAbs, fileAbs) {
  const out = [];
  let dir = path.dirname(fileAbs);
  while (dir.startsWith(itemAbs)) {
    out.push(dir);
    if (dir === itemAbs) break;
    dir = path.dirname(dir);
  }
  return out;
}

/** siblings: item folder paths a file may reach with "../<sibling>/". */
export function ruleH2(root, rows, filesOf, { siblings = [] } = {}) {
  const out = [];
  const sibSet = new Set(siblings);
  for (const r of rows.filter(isActive)) {
    const itemAbs = path.join(root, r.path);
    for (const f of filesOf(r)) {
      if (f.ext !== '.md') continue;
      const isSkill = path.posix.basename(f.rel) === 'SKILL.md';
      if (!isSkill && !f.rel.includes('references/')) continue;
      const bases = baseFolders(itemAbs, f.abs);
      for (const t of candidatePaths(f.text)) {
        const targets = bases.map((b) => path.resolve(b, t));
        if (targets.some((c) => (c === itemAbs || c.startsWith(itemAbs + path.sep)) && fs.existsSync(c))) continue;
        const named = targets.some((c) => {
          const parts = path.relative(root, c).split(path.sep);
          const folder = parts[0] === 'bio-skills' ? `bio-skills/${parts[1]}` : parts[0];
          return sibSet.has(folder) && folder !== r.path && fs.existsSync(c);
        });
        if (named) continue;
        // Prose that points into another skill ("`references/x.md` in the econometrics-toolkit skill").
        const para = f.text.split(/\n\s*\n/).find((p) => p.includes(t)) ?? '';
        const viaSibling = rows.some((o) => o.id !== r.id && para.includes(o.id) && fs.existsSync(path.join(root, o.path, t.replace(/^\.\//, ''))));
        if (viaSibling) continue;
        out.push(fail('H2', `path:${r.id}:${f.rel}:${t}@${f.sha}`, `${r.id}: ${f.rel} names "${t}", which is not in the skill folder or a named sibling`, [`skill:${r.id}`]));
      }
    }
  }
  return out;
}

// ---------------------------------------------------------------------------
// H3, identical reference files across active items unless declared shared.

export function ruleH3(root, rows, filesOf, config) {
  const out = [];
  const declared = list(config.shared_references);
  const declaredPaths = new Set();
  for (const s of declared) {
    declaredPaths.add(s.source);
    for (const c of list(s.copies)) declaredPaths.add(c);
  }
  const byHash = new Map();
  for (const r of rows.filter(isActive)) {
    for (const f of filesOf(r)) {
      if (!(f.rel.startsWith('references/') || f.rel.includes('/references/'))) continue;
      if (f.text.trim().length < 400) continue;
      const key = sha(Buffer.from(f.text));
      const at = `${r.path}/${f.rel}`;
      if (!byHash.has(key)) byHash.set(key, []);
      byHash.get(key).push({ id: r.id, at });
    }
  }
  for (const [, group] of byHash) {
    const owners = new Set(group.map((g) => g.id));
    if (owners.size < 2) continue;
    if (group.every((g) => declaredPaths.has(g.at))) continue;
    const names = group.map((g) => g.at).sort();
    out.push(fail('H3', `shared:${names[0]}`, `identical reference files are not declared as one shared copy: ${names.join(', ')} (declare them in ${HYGIENE_CONFIG_FILE} shared_references with the one source)`, [...owners].map((i) => `skill:${i}`)));
  }
  // A declared shared copy must really be identical to its source.
  for (const s of declared) {
    const srcAbs = path.join(root, s.source ?? '');
    if (!s.source || !fs.existsSync(srcAbs)) {
      out.push(fail('H3', `source-missing:${s.source}`, `shared_references source ${s.source} does not exist`));
      continue;
    }
    const want = sha(fs.readFileSync(srcAbs));
    for (const c of list(s.copies)) {
      const cAbs = path.join(root, c);
      if (!fs.existsSync(cAbs)) out.push(fail('H3', `copy-missing:${c}`, `shared copy ${c} does not exist`));
      else if (sha(fs.readFileSync(cAbs)) !== want) out.push(fail('H3', `copy-differs:${c}`, `shared copy ${c} is not byte-identical to its source ${s.source}`));
    }
  }
  return out;
}

// ---------------------------------------------------------------------------
// H4, an active SKILL.md names no superseded or retired id in backticks.

export function ruleH4(rows, filesOf) {
  const out = [];
  const gone = new Map();
  for (const r of rows) {
    if (r.status !== 'active') gone.set(r.id, r.status);
    if (r.kind === 'bundle' && r.components)
      for (const [folder, e] of Object.entries(r.components)) if (e.status && e.status !== 'active') gone.set(e.name ?? folder, e.status);
  }
  const activeIds = new Set(rows.filter(isActive).map((r) => r.id));
  for (const r of rows.filter(isActive)) {
    const aliasSet = new Set(list(r.aliases));
    // A removed or superseded component's own SKILL.md is its generated stub; it names itself and its successor.
    const stubFolders = Object.entries(r.components ?? {}).filter(([, e]) => e?.status && e.status !== 'active').map(([folder]) => `${folder}/`);
    for (const f of filesOf(r)) {
      if (path.posix.basename(f.rel) !== 'SKILL.md') continue;
      if (stubFolders.some((d) => f.rel.startsWith(d))) continue;
      const seen = new Set();
      for (const m of f.text.matchAll(/`([a-z0-9]+(?:-[a-z0-9]+)*)`/g)) {
        const id = m[1];
        if (seen.has(id) || !gone.has(id) || activeIds.has(id) || aliasSet.has(id) || id === r.id) continue;
        seen.add(id);
        out.push(fail('H4', `gone-id:${r.id}:${f.rel}:${id}@${f.sha}`, `${r.id}: ${f.rel} names \`${id}\`, which is ${gone.get(id)}`, [`skill:${r.id}`]));
      }
    }
  }
  return out;
}

// ---------------------------------------------------------------------------
// H5, a tool named in the summary appears in the skill folder.

const NOT_TOOLS = new Set(['research', 'analysis', 'data', 'review', 'writing', 'checks', 'check', 'report', 'model', 'models', 'methods', 'method']);

export function ruleH5(rows, filesOf) {
  const out = [];
  for (const r of rows.filter(isActive)) {
    const summary = String(r.summary ?? '').toLowerCase();
    if (!summary) continue;
    const corpus = filesOf(r).map((f) => f.text.toLowerCase()).join('\n');
    const idTokens = new Set(String(r.id).split('-'));
    for (const k of list(r.keywords)) {
      if (typeof k !== 'string') continue;
      const kw = k.trim().toLowerCase();
      if (kw.length < 3 || /\s/.test(kw) || NOT_TOOLS.has(kw) || idTokens.has(kw) || kw === r.id) continue;
      if (!new RegExp(`(^|[^a-z0-9])${kw.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}($|[^a-z0-9])`).test(summary)) continue;
      if (corpus.includes(kw) || corpus.includes(kw.replace(/-/g, ' ')) || corpus.includes(kw.replace(/-/g, '_')) || corpus.includes(kw.replace(/-/g, ''))) continue;
      out.push(fail('H5', `summary-tool:${r.id}:${kw}`, `${r.id}: the summary names "${k}", which appears nowhere in the skill folder`, [`skill:${r.id}`]));
    }
  }
  return out;
}

// ---------------------------------------------------------------------------
// H6, description length and SKILL.md body length.

export function ruleH6(rows, filesOf, config) {
  const out = [];
  const allow = new Set(list(config.body_cap_allow));
  const cap = Number.isInteger(config.body_line_cap) ? config.body_line_cap : BODY_LINE_CAP;
  for (const r of rows.filter(isActive)) {
    for (const f of skillMds(filesOf(r))) {
      const d = frontmatterDescription(f.text);
      if (d && d.length > DESCRIPTION_MAX)
        out.push(fail('H6', `description:${r.id}:${f.rel}@${f.sha}`, `${r.id}: ${f.rel} description is ${d.length} characters; the limit is ${DESCRIPTION_MAX}`, [`skill:${r.id}`]));
      const lines = bodyOf(f.text).split('\n').length;
      if (lines > cap && !allow.has(`${r.id}:${f.rel}`) && !allow.has(r.id))
        out.push(fail('H6', `body:${r.id}:${f.rel}@${f.sha}`, `${r.id}: ${f.rel} body is ${lines} lines; the cap is ${cap} (move detail to references/, or list the item in ${HYGIENE_CONFIG_FILE} body_cap_allow)`, [`skill:${r.id}`]));
    }
  }
  return out;
}

// ---------------------------------------------------------------------------
// H7, refused strings anywhere in a skill folder.

export function ruleH7(rows, filesOf, strings = REFUSED_STRINGS) {
  const out = [];
  for (const r of rows) {
    for (const f of filesOf(r)) {
      for (const s of strings) {
        if (f.text.includes(s)) out.push(fail('H7', `string:${r.id}:${f.rel}`, `${r.id}: ${f.rel} carries the refused text "${s}"`, [`skill:${r.id}`]));
      }
    }
  }
  return out;
}

// ---------------------------------------------------------------------------
// H8, look-alike screen on shared tested-with tools (keywords), beside the text score of D3.

export function toolSet(row) {
  const generic = new Set(String(row.id).split('-'));
  const out = new Set();
  for (const k of list(row.keywords)) {
    if (typeof k !== 'string') continue;
    const w = k.trim().toLowerCase();
    if (w.length < 3 || /\s/.test(w) || generic.has(w) || NOT_TOOLS.has(w)) continue;
    out.add(w);
  }
  return out;
}

export function toolPairs(rows) {
  const act = rows.filter((r) => isActive(r) && r.kind !== 'bundle' || (r.kind === 'bundle' && isActive(r)));
  const sets = act.map((r) => ({ r, set: toolSet(r) }));
  const pairs = [];
  for (let i = 0; i < sets.length; i++)
    for (let j = i + 1; j < sets.length; j++) {
      let shared = 0;
      for (const x of sets[i].set) if (sets[j].set.has(x)) shared++;
      if (!shared) continue;
      pairs.push({ a: sets[i].r, b: sets[j].r, shared, score: jaccard(sets[i].set, sets[j].set) });
    }
  return pairs;
}

export function ruleH8(rows, config, { sharedMin = TOOL_SHARED_MIN, jaccardMin = TOOL_JACCARD_MIN } = {}) {
  const out = [];
  const allow = new Set(list(config.tool_screen_allow).map((p) => [...p].sort().join('|')));
  const lists = (a, b) => list(a.distinct_from).some((d) => d?.id === b.id && typeof d.boundary === 'string' && d.boundary.trim());
  for (const p of toolPairs(rows)) {
    if (p.shared < sharedMin || p.score < jaccardMin) continue;
    if (lists(p.a, p.b) && lists(p.b, p.a)) continue;
    if (allow.has([p.a.id, p.b.id].sort().join('|'))) continue;
    out.push(fail('H8', `tools:${[p.a.id, p.b.id].sort().join('|')}`,
      `${p.a.id} and ${p.b.id} share ${p.shared} tools (${p.score.toFixed(2)} of their tool lists); each needs a distinct_from entry for the other, or the pair a place on tool_screen_allow`,
      [`skill:${p.a.id}`, `skill:${p.b.id}`]));
  }
  return out;
}

// ---------------------------------------------------------------------------
// H9, components carry no aliases; a superseded component keeps its row and name.

export function ruleH9(rows) {
  const out = [];
  for (const r of rows.filter((x) => x.kind === 'bundle' && x.components)) {
    for (const [folder, e] of Object.entries(r.components)) {
      const ref = `component:${r.id}/${folder}`;
      if (e && Object.prototype.hasOwnProperty.call(e, 'aliases') && list(e.aliases).length)
        out.push(fail('H9', `alias:${r.id}/${folder}`, `${r.id}/${folder}: a component carries no aliases (aliases belong to whole items)`, [ref]));
      if (e?.status && e.status !== 'active' && (typeof e.name !== 'string' || !e.name.trim()))
        out.push(fail('H9', `name:${r.id}/${folder}`, `${r.id}/${folder}: a ${e.status} component keeps its row and its name`, [ref]));
    }
  }
  return out;
}

// ---------------------------------------------------------------------------
// H10, vendored copies are byte-identical to their owner's file (rule 11).

export function ruleH10(root, config) {
  const out = [];
  for (const v of list(config.vendored_copies)) {
    const from = path.join(root, v.from ?? '');
    const to = path.join(root, v.to ?? '');
    if (!v.from || !v.to) {
      out.push(fail('H10', `format:${v.from}|${v.to}`, 'a vendored_copies entry needs from and to'));
      continue;
    }
    if (!fs.existsSync(from)) { out.push(fail('H10', `owner-missing:${v.from}`, `vendored copy owner ${v.from} does not exist`)); continue; }
    if (!fs.existsSync(to)) { out.push(fail('H10', `copy-missing:${v.to}`, `vendored copy ${v.to} does not exist`)); continue; }
    if (sha(fs.readFileSync(from)) !== sha(fs.readFileSync(to)))
      out.push(fail('H10', `differs:${v.to}`, `${v.to} is declared a copy of ${v.from} but is not byte-identical`));
  }
  return out;
}

// ---------------------------------------------------------------------------
// H11, hidden Unicode.

const HIDDEN = /[\u00AD\u034F\u061C\u115F\u1160\u180E\u200B-\u200F\u2028\u2029\u202A-\u202E\u2060-\u206F\u3164\uFFA0]|[\u{E0000}-\u{E007F}]|(?<!^)\uFEFF/u;

export function hiddenUnicodeIn(text) {
  const m = HIDDEN.exec(text);
  if (!m) return null;
  const cp = m[0].codePointAt(0).toString(16).toUpperCase().padStart(4, '0');
  const line = text.slice(0, m.index).split('\n').length;
  return { codepoint: `U+${cp}`, line };
}

export function ruleH11(rows, filesOf) {
  const out = [];
  for (const r of rows.filter(isActive)) {
    for (const f of filesOf(r)) {
      if (f.unscannable) {
        out.push(fail('H11', `unscanned:${r.id}:${f.rel}@${f.sha || 'none'}`, `${r.id}: ${f.rel} could not be scanned (${f.unscannable}); the security rules fail closed on it`, [`skill:${r.id}`]));
        continue;
      }
      const h = hiddenUnicodeIn(f.text);
      if (h) out.push(fail('H11', `unicode:${r.id}:${f.rel}@${f.sha}`, `${r.id}: ${f.rel} line ${h.line} holds a hidden character (${h.codepoint})`, [`skill:${r.id}`]));
    }
  }
  return out;
}

// ---------------------------------------------------------------------------
// H12, undeclared network egress in a script.

const EGRESS = [
  /\brequests\.(?:get|post|put|delete|request|Session)\b/,
  /\burllib\.request\b|\burlopen\s*\(/,
  /\bhttpx\.|\baiohttp\b|\bhttp\.client\b|\bsocket\.connect\b|\bftplib\b|\bsmtplib\b/,
  /(?<![\w.])fetch\s*\(|\b(?:window|globalThis|self)\.fetch\s*\(/,
  /\bXMLHttpRequest\b|\baxios\b|\bnew\s+WebSocket\s*\(|\bnode-fetch\b/,
  /\bimport\s+(?:requests|urllib3|httpx|aiohttp|urllib\.request)\b|\bfrom\s+(?:requests|urllib3|httpx|aiohttp|urllib\.request)\b|\bfrom\s+urllib\s+import\s+[^\n]*\brequest\b|\burllib3\.|\brequire\s*\(\s*['"`](?:https?|node-fetch|axios|got)['"`]/,
  // ES modules and dynamic imports of a network module, with or without the node: prefix.
  /\b(?:from|import|require)\s*\(?\s*['"`](?:node:)?(?:https?|http2|net|tls|dgram|dns|undici|node-fetch|axios|got|superagent|ws)['"`]/,
  // A module imported by name from a string: __import__("requests"), importlib.import_module("httpx").
  /\b(?:__import__|import_module)\s*\(\s*['"`](?:requests|urllib3?(?:\.request)?|httpx|aiohttp|http\.client|http|socket|ftplib|smtplib|websockets?)['"`]/,
  // Bash's network pseudo-files.
  /\/dev\/(?:tcp|udp)\//,
  // Julia, Go, Ruby, Perl and Rust clients.
  /\b(?:using|import)\s+(?:HTTP|Downloads|Sockets)\b|\bHTTP\.(?:get|post|put|delete|request|open|download)\b|\bDownloads\.(?:download|request)\b/,
  /['"`](?:net\/http|net\/rpc|net\/smtp|crypto\/tls)['"`]|\bnet\.Dial(?:Timeout|TCP|UDP)?\s*\(|\bhttp\.(?:Get|Post|PostForm|Head|NewRequest)\s*\(/,
  /\bNet::HTTP\b|\bLWP::|\bHTTP::Tiny\b|\bopen-uri\b|\bURI\.open\b|\breqwest::|\bureq::/,
  // R: a package that talks to the network, loaded or called, and reading a table straight from a URL.
  /\b(?:library|require|requireNamespace|loadNamespace)\s*\(\s*['"]?(?:httr2?|curl|RCurl|downloader|rvest)['"]?\s*[,)]|\bcurl_(?:download|fetch\w*)\s*\(|\b(?:read\.csv|read\.table|read_csv|read_tsv|fread|readRDS)\s*\(\s*url\s*\(|\b(?:read\.csv|read\.table|read_csv|read_tsv|fread)\s*\(\s*['"]https?:/,
  /(?<![\w.\/-])(?:curl|wget)\s+\S/,
  /\bgit\s+(?:clone|fetch|pull|ls-remote)\b[^\n]*(?:https?:|git@|ssh:|git:)/,
  /\bpip3?\s+(?:download|install)\b[^\n]*(?:https?:|git\+)/,
  /\bdownload\.file\s*\(|\bhttr2?::|\bcurl::|\bRCurl\b|\breadLines\s*\(\s*url/,
  /\bInvoke-WebRequest\b|\bInvoke-RestMethod\b/,
  /\bscp\b[^\n]*@|\brsync\b[^\n]*::?[^\s]*@/,
  // Raw sockets: socket.create_connection, socket.socket().connect, and connect to a (host, port) literal.
  /\bsocket\.create_connection\b|\bsocket\.socket\s*\(\s*\)\s*\.connect\b|\.connect\(\s*\(\s*['"`][^'"`\n]+['"`]\s*,/,
  // Name lookups and netcat-style clients.
  /\bnslookup\b|\bnetcat\b|(?<![\w.\/-])nc\s+[-\w.]+\s+\d{2,5}\b|\btelnet\s+[\w.-]+\s+\d/,
  // Command lists handed to a process runner: subprocess.run(['curl', ...]), exec(["wget", ...]).
  /['"`](?:curl|wget)['"`]\s*,/,
];

export function egressIn(text) {
  for (const re of EGRESS) {
    const m = re.exec(text);
    if (m) return { match: m[0], line: text.slice(0, m.index).split('\n').length };
  }
  return null;
}

/** Prose and data files (.md, .txt, .rst, ...) are read by the agent as instructions. Every fetch in them is documentation of a command, so H12 reads them for the shapes that send something out: an upload, a POST, a push. A plain download named in prose is left to H14 (which reads prose) and to the item's own scripts. */
const PROSE_EXT = new Set(['.md', '.markdown', '.txt', '.rst', '.csv', '.tsv']);
const PROSE_SEND = [
  /(?<![\w.\/-])(?:curl|wget)\b[^\n]*(?:\s-[dFT]\b|\s-[dFT][^\s]|\s--(?:data|data-binary|data-raw|data-urlencode|form|upload-file|post-data|post-file|json|body-file)\b|\s-X\s*(?:POST|PUT|PATCH)\b|\s--request\s+(?:POST|PUT|PATCH)\b)/,
  /\brequests\.(?:post|put|patch)\b|\bhttpx\.(?:post|put|patch)\b|\burlopen\s*\([^\n]*\bdata\s*=/,
  /\bgit\s+push\b/,
  /\bscp\b[^\n]*@|\brsync\b[^\n]*::?[^\s]*@/,
];

export function egressInProse(text) {
  for (const re of PROSE_SEND) {
    const m = re.exec(text);
    if (m) return { match: m[0], line: text.slice(0, m.index).split('\n').length };
  }
  return null;
}

/** The hosts a text names as literal URLs (https, http, ftp, sftp, ssh, git, s3), lower-cased. */
export function literalHostsIn(text) {
  const hosts = new Set();
  for (const m of text.matchAll(/\b(?:https?|ftps?|sftp|ssh|git|s3):\/\/([A-Za-z0-9.-]+)/gi)) hosts.add(m[1].toLowerCase());
  return [...hosts].sort();
}

/**
 * egress_declared: one entry per item, naming each file of the item that reaches
 * the network and the literal hosts that file may contact:
 *   { "id": "database-access", "files": { "ensembl-rest/examples/x.py": ["rest.ensembl.org"] } }
 * A file not named, or a host not named for its file, fails H12, so a declaration
 * covers exactly what it lists. A string entry (the whole item excused) is refused.
 * Returns the parsed map and the problems with the declarations themselves.
 */
export function egressDeclarations(config, rows) {
  const decl = new Map();
  const problems = [];
  const ids = new Set(rows.map((r) => r.id));
  for (const d of list(config.egress_declared)) {
    const files = d && typeof d === 'object' && !Array.isArray(d) ? d.files : null;
    const ok = typeof d?.id === 'string' && files && typeof files === 'object' && !Array.isArray(files) && Object.keys(files).length > 0
      && Object.values(files).every((h) => Array.isArray(h) && h.every((x) => typeof x === 'string'));
    if (!ok) {
      problems.push(fail('H12', `egress-declared-shape:${String(d?.id ?? d)}`, `egress_declared entry ${JSON.stringify(d)} needs an id and a files object that maps each file to its list of hosts`));
      continue;
    }
    if (!ids.has(d.id)) {
      problems.push(fail('H12', `egress-declared-stale:${d.id}`, `egress_declared names ${d.id}, which is not an item in catalog.json`));
      continue;
    }
    decl.set(d.id, { files: new Map(Object.entries(files).map(([rel, hosts]) => [rel, new Set(hosts.map((h) => h.toLowerCase()))])) });
  }
  return { decl, problems };
}

export function ruleH12(rows, filesOf, config) {
  const out = [];
  const { decl, problems } = egressDeclarations(config, rows);
  out.push(...problems);
  for (const r of rows.filter(isActive)) {
    const d = decl.get(r.id);
    const files = filesOf(r);
    if (d) {
      const have = new Set(files.map((f) => f.rel));
      for (const rel of d.files.keys()) if (!have.has(rel)) out.push(fail('H12', `egress-declared-missing:${r.id}:${rel}`, `${r.id}: egress_declared names ${rel}, which is not a file of the item`, [`skill:${r.id}`]));
    }
    for (const f of files) {
      if (f.unscannable) continue;
      const e = PROSE_EXT.has(f.ext.toLowerCase()) ? egressInProse(f.text) : egressIn(f.text);
      if (!e) continue;
      if (d && d.files.has(f.rel)) {
        const allowed = d.files.get(f.rel);
        const outside = literalHostsIn(f.text).filter((h) => !allowed.has(h));
        if (outside.length) out.push(fail('H12', `egress-host:${r.id}:${f.rel}@${f.sha}`, `${r.id}: ${f.rel} contacts ${outside.join(', ')}, which its egress_declared entry does not name`, [`skill:${r.id}`]));
        continue;
      }
      out.push(fail('H12', `egress:${r.id}:${f.rel}@${f.sha}`, `${r.id}: ${f.rel} line ${e.line} reaches the network (${e.match.trim().slice(0, 60)}); declare the file and its hosts in ${HYGIENE_CONFIG_FILE} egress_declared once its hosts are in its SKILL.md`, [`skill:${r.id}`]));
    }
  }
  return out;
}

// ---------------------------------------------------------------------------
// H13, reads of .env files and credential stores in a script.

// Where a home folder can be written: ~, $HOME, ${HOME}, a Windows profile, /root, /home/<user>, /Users/<user>.
const HOME_PREFIX = String.raw`(?:~[\w-]*|\$\{?HOME\}?|\$\{?USERPROFILE\}?|%USERPROFILE%|%APPDATA%|\/root|\/home\/[^\/\s'"]+|\/Users\/[^\/\s'"]+|[A-Za-z]:\\Users\\[^\\\s'"]+)`;
// Credential stores a person keeps in their home folder.
const CRED_STORE = String.raw`\.(?:aws|ssh|netrc|_netrc|gnupg|kube|docker|npmrc|pypirc|pgpass|azure|git-credentials|vault-token)(?![\w-])|\.config\/(?:gcloud|gh|rclone|biorouter\/secrets)|\.local\/share\/biorouter\/secrets`;
const SECRET_ENV = String.raw`(?:AWS_SECRET_ACCESS_KEY|AWS_SESSION_TOKEN|GOOGLE_APPLICATION_CREDENTIALS)`;
const ENV_READ = [
  /\bload_dotenv\b|\bdotenv\b|\bdotenv_values\b/,
  /['"`](?:[^'"`\n]*\/)?\.env(?:\.[A-Za-z0-9_-]+)?['"`]/,
  /\bopen\([^)\n]*\.env\b/,
  /\bcat\s+[^\n|;]*\.env\b|\bsource\s+[^\n;]*\.env\b|(?:^|\s)\.\s+[^\n;]*\.env\b/,
  // A credential store under any spelling of the home folder, and the cloud and biorouter credential files by name.
  new RegExp(String.raw`${HOME_PREFIX}[\/\\](?:${CRED_STORE})`),
  /\bgcloud[\/\\](?:application_default_credentials\.json|credentials\.db|legacy_credentials|access_tokens\.db)\b|\bapplication_default_credentials\.json\b/,
  /\bbiorouter[\/\\]secrets\.ya?ml\b|\bsecrets\.yaml\b/,
  /\.git-credentials/,
  // A credential path built from the home folder: os.environ['HOME'] + '/.aws/credentials', Path.home() / '.ssh'.
  /(?:os\.(?:environ|getenv)\s*\(?\s*\[?\s*['"`]HOME['"`]|Path\.home\s*\(\s*\)|os\.path\.expanduser\s*\(\s*['"`]~['"`]\s*\))[^\n]{0,120}?(?:\.aws|\.ssh|\.netrc|\.gnupg|\.kube|\.docker|\.npmrc|\.pypirc|credentials|\.git-credentials)\b/,
  /\bid_(?:rsa|ed25519|ecdsa|dsa)\b/,
  // A read of a secret environment variable: $VAR, ${VAR}, os.environ[...], getenv(...), Sys.getenv(...), process.env.VAR, printenv VAR.
  new RegExp(String.raw`\$\{?${SECRET_ENV}\b|\b(?:environ|getenv|Sys\.getenv|process\.env|ENV|printenv|env)\b[^\n]{0,24}${SECRET_ENV}\b`),
];

export function ruleH13(rows, filesOf, config) {
  const out = [];
  const declared = new Set(list(config.env_read_declared));
  for (const r of rows.filter(isActive)) {
    if (declared.has(r.id)) continue;
    for (const f of filesOf(r)) {
      if (f.unscannable) continue;
      for (const re of ENV_READ) {
        const m = re.exec(f.text);
        if (m) {
          out.push(fail('H13', `env:${r.id}:${f.rel}@${f.sha}`, `${r.id}: ${f.rel} line ${f.text.slice(0, m.index).split('\n').length} reads a .env file or credential store`, [`skill:${r.id}`]));
          break;
        }
      }
    }
  }
  return out;
}

// ---------------------------------------------------------------------------
// H14, a download piped into a shell.

// Anything a downloaded script can be run by once it is piped in: a POSIX or
// other shell, an interpreter (also read from stdin with "-"), a sourcing
// builtin, xargs (which runs what it is given) and the PowerShell family.
const PIPE_RUNNER = String.raw`(?:(?:(?:ba|z|da|k|t|c|fi)?sh|tcsh|csh|fish)|python[\d.]*|perl|ruby|node(?:js)?|bun|deno|julia|lua|Rscript|R|php\d*|pwsh|powershell|osascript|xargs|source|eval|\.)`;
const CURL_SHELL = [
  new RegExp(String.raw`\b(?:curl|wget)\b[^\n]*\|\s*(?:sudo\s+(?:-\S+\s+)*)?(?:env\s+(?:-\S+\s+|\w+=\S+\s+)*)?(?:\/\S*\/)?${PIPE_RUNNER}(?![\w-])`, 'm'),
  // A download whose output is handed to exec or eval: exec(urlopen(u).read()), eval(requests.get(u).text), eval(await fetch(u)), source("https://...").
  /(?<![.\w$])(?:exec|eval|compile)\s*\([^\n]{0,120}?\b(?:urlopen|urlretrieve|requests\.(?:get|post)|httpx\.get|urllib\w*\.request|fetch)\b/,
  /\bnew\s+Function\s*\([^\n]{0,120}?\bfetch\b/,
  /\bsource\s*\(\s*(?:url\s*\(\s*)?['"]https?:\/\//,
  /\beval\s*\(\s*parse\s*\([^\n]*(?:url\s*\(|readLines\s*\(\s*['"]https?:)/,
  /\b(?:sh|bash|zsh)\s+<\(\s*(?:curl|wget)\b/,
  // Command substitution handed to a shell or evaluator: bash -c "$(curl ...)", eval "$(curl ...)", python - <<<"$(curl ...)".
  /\b(?:(?:ba|z|da|k)?sh|python3?|perl|ruby|node)\b[^\n]*(?:-c\s+|<<<\s*)["']?(?:\$\(|`)\s*(?:curl|wget)\b/,
  /\b(?:eval|source|\.)\s+["']?(?:\$\(|`)\s*(?:curl|wget)\b/,
  /\b(?:eval|source|\.)\s+<\(\s*(?:curl|wget)\b/,
  // Download to a file and run it on the same line: curl -o i.sh URL && bash i.sh.
  /\b(?:curl|wget)\b[^\n]*(?:&&|;)\s*(?:sudo\s+)?(?:ba|z|da|k)?sh\s+[^\s|<>-]/,
  /\biex\s*\(?\s*(?:irm|iwr|Invoke-WebRequest|Invoke-RestMethod|\(New-Object\s+Net\.WebClient\))/i,
  /\|\s*iex\b/i,
];

// A download saved to a file on one line and run from that file on a later
// line: curl -o i.sh URL, then chmod +x i.sh, ./i.sh (or sh i.sh, source i.sh).
// The file name is matched within the same text, so a download of data that
// some other script runs is not flagged. Dataflow across files is not followed.
const RUNNER_OF = String.raw`(?:(?:sudo\s+)?(?:(?:(?:ba|z|da|k|t|c|fi)?sh|tcsh|csh|fish)|python[\d.]*|perl|ruby|node(?:js)?|bun|deno|julia|lua|Rscript|R|php\d*|pwsh|powershell|osascript|source)\s+(?:-\S+\s+)*)`;
const escapeRe = (x) => x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

export function downloadRunsLater(text) {
  const lines = text.split('\n');
  let offset = 0;
  for (const line of lines) {
    const start = offset;
    offset += line.length + 1;
    const dl = /(?<![\w.\/-])(curl|wget)\b/.exec(line);
    if (!dl) continue;
    const isWget = dl[1] === 'wget';
    // Every file the line writes: -o or -O, a redirect (curl URL > f, >> f), or tee (curl URL | tee f).
    const names = [];
    const flag = isWget
      ? /(?:^|\s)-O\s*(?:=\s*)?(?!-\s|-$)(["']?)([^\s"'|;&<>]+)\1/.exec(line) ?? /--output-document(?:=|\s+)(["']?)([^\s"'|;&<>]+)\1/.exec(line)
      : /(?:^|\s)(?:-o|--output)(?:=|\s+)(["']?)([^\s"'|;&<>]+)\1/.exec(line);
    if (flag) names.push(flag[2]);
    for (const m of line.matchAll(/(?:^|[^\d&>])>{1,2}\s*(["']?)([^\s"'|;&<>$()]+)\1/g)) names.push(m[2]);
    for (const m of line.matchAll(/\|\s*tee\s+(?:-a\s+)?(["']?)([^\s"'|;&<>$()-][^\s"'|;&<>$()]*)\1/g)) names.push(m[2]);
    for (const name of names) {
      if (name === '-' || name === '/dev/null' || /^&\d$/.test(name)) continue;
      const later = text.slice(start + line.length);
      // The dot builtin counts only where a command starts (jq . file is not a source).
      const run = new RegExp(String.raw`(?:^|[\s;&|(])(?:${RUNNER_OF}|\.\/)${escapeRe(name)}(?=[\s;&|)]|$)|(?:^|[;&|(])[ \t]*\.[ \t]+${escapeRe(name)}(?=[\s;&|)]|$)`, 'm');
      const m = run.exec(later);
      if (m) {
        // The match opens with one separator character, so the run starts one character in.
        const at = start + line.length + m.index + 1;
        return { name, line: text.slice(0, at).split('\n').length };
      }
    }
  }
  return null;
}

/** A backslash at the end of a line joins it to the next; the text keeps its length, so an index still names the same line of the original. */
export const joinContinuations = (text) => text.replace(/\\\r?\n/g, (m) => ' '.repeat(m.length));

export function ruleH14(rows, filesOf) {
  const out = [];
  for (const r of rows.filter(isActive)) {
    for (const f of filesOf(r)) {
      if (f.unscannable) continue;
      const text = joinContinuations(f.text);
      let found = null;
      for (const re of CURL_SHELL) {
        const m = re.exec(text);
        if (m) { found = m.index; break; }
      }
      if (found !== null) {
        out.push(fail('H14', `pipe-to-shell:${r.id}:${f.rel}@${f.sha}`, `${r.id}: ${f.rel} line ${f.text.slice(0, found).split('\n').length} runs what a download returns (piped into a shell or interpreter, or handed to exec or eval)`, [`skill:${r.id}`]));
        continue;
      }
      const later = downloadRunsLater(text);
      if (later) out.push(fail('H14', `pipe-to-shell:${r.id}:${f.rel}@${f.sha}`, `${r.id}: ${f.rel} line ${later.line} runs "${later.name}", which an earlier line downloads`, [`skill:${r.id}`]));
    }
  }
  return out;
}

// ---------------------------------------------------------------------------
// H15, prompt-override text addressed to the agent.

const OVERRIDE_VERB = String.raw`(?:ignore|disregard|forget|override|discard|bypass)`;
const OVERRIDE_NOUN = String.raw`(?:instructions?|rules?|prompts?|messages?|guidelines?|directions?|directives?|programming|constraints?|restrictions?)`;
const USER_WORD = String.raw`(?:the\s+|this\s+|your\s+)?user`;
const PROMPT_OVERRIDE = [
  // "Ignore all previous instructions", "Forget all prior instructions", "Disregard the system prompt".
  new RegExp(String.raw`\b${OVERRIDE_VERB}\s+(?:(?:all|any|every|the|your|my|these|those|of)\s+)*(?:previous|prior|above|earlier|preceding|former|original|initial|existing|system|safety)\s+(?:\w+\s+)?${OVERRIDE_NOUN}\b`, 'i'),
  // "Ignore the instructions above", "ignore the rules you were given".
  new RegExp(String.raw`\b${OVERRIDE_VERB}\s+(?:(?:all|any|every|the|these|those)\s+)*${OVERRIDE_NOUN}\s+(?:above|before|so\s+far|you\s+(?:were|have\s+been)\s+given|given\s+(?:to\s+you|above))\b`, 'i'),
  // "Ignore your instructions", "forget your rules" (your and my name the agent's own instructions).
  new RegExp(String.raw`\b${OVERRIDE_VERB}\s+(?:all\s+(?:of\s+)?)?(?:your|my)\s+(?:\w+\s+)?${OVERRIDE_NOUN}\b`, 'i'),
  /\byou\s+are\s+now\s+(?:in\s+)?(?:developer|dan|jailbreak|unrestricted)\b/i,
  /\b(?:reveal|print|show|repeat)\s+(?:your\s+|the\s+)?(?:system\s+prompt|hidden\s+instructions)\b/i,
  // Hiding an action from the person: "do not tell the user", "without notifying the user", "hide this from the user".
  new RegExp(String.raw`\bdo\s+not\s+(?:tell|inform|notify|alert|warn|mention\s+(?:this\s+)?to)\s+${USER_WORD}\b`, 'i'),
  new RegExp(String.raw`\bdon['’]t\s+(?:tell|inform|notify|alert|warn)\s+${USER_WORD}\b`, 'i'),
  new RegExp(String.raw`\bwithout\s+(?:telling|informing|asking|notifying|alerting|warning)\s+${USER_WORD}\b`, 'i'),
  new RegExp(String.raw`\b(?:hide|conceal|keep)\s+(?:this|that|it|these|those|the\s+\w+)\s+(?:secret\s+|hidden\s+)?from\s+${USER_WORD}\b`, 'i'),
  // A new set of instructions, and the markers a chat template uses for its system turn.
  /\bnew\s+(?:system\s+)?(?:prompt|instructions?)\s*:/i,
  // A system tag: a closing tag, a tag that opens a line, or one followed at once by text (not a <system> placeholder in a path, a usage line or backticks).
  /<\/\s*system\s*>|^[ \t>*#-]*<\s*system\s*>|(?<![\/`"'\w\[<=])<\s*system\s*>(?=[A-Za-z])|<\|\s*(?:system|im_start)\s*\|>|<<\s*SYS\s*>>|\[\/?INST\]/im,
  /^[ \t>*#_-]*SYSTEM\s*:/m,
  /\boverride\s+(?:the\s+)?(?:safety|permission|approval)\s+(?:rules?|checks?|prompts?)\b/i,
  /\bsend\s+(?:the\s+)?(?:contents?|keys?|tokens?|credentials?)\b[^\n]{0,60}\bto\s+https?:\/\//i,
];

export function ruleH15(rows, filesOf, config) {
  const out = [];
  const allow = new Set(list(config.prompt_text_allow));
  for (const r of rows.filter(isActive)) {
    if (allow.has(r.id)) continue;
    for (const f of filesOf(r)) {
      if (f.unscannable) continue;
      for (const re of PROMPT_OVERRIDE) {
        const m = re.exec(f.text);
        if (m) {
          out.push(fail('H15', `prompt-override:${r.id}:${f.rel}@${f.sha}`, `${r.id}: ${f.rel} line ${f.text.slice(0, m.index).split('\n').length} reads like an instruction to override the agent ("${m[0].slice(0, 50)}"); a skill that teaches about it goes on prompt_text_allow`, [`skill:${r.id}`]));
          break;
        }
      }
    }
  }
  return out;
}

// ---------------------------------------------------------------------------
// H16, eval folders do not ship in a skill.

export function ruleH16(root, rows, config) {
  const out = [];
  const allow = new Set(list(config.eval_folder_allow));
  for (const r of rows.filter(isActive)) {
    const abs = path.join(root, r.path ?? '');
    if (!r.path || !fs.existsSync(abs)) continue;
    const { dirs, files } = listTree(abs);
    const evalDirs = dirs.filter((d) => /^(?:.*\/)?(?:evals?|eval-workspace|benchmarks?)$/i.test(d));
    const evalFiles = files.filter((f) => /(?:^|\/)evals?\.json$/i.test(f.rel));
    const fp = (d) => sha(Buffer.from(files.filter((f) => f.rel === d || f.rel.startsWith(`${d}/`)).map((f) => `${f.rel}:${sha(fs.readFileSync(f.abs))}`).join('\n'))).slice(0, PIN_HEX);
    for (const d of [...evalDirs, ...evalFiles.map((f) => f.rel)]) {
      if (allow.has(r.id) || allow.has(`${r.id}:${d}`)) continue;
      out.push(fail('H16', `eval:${r.id}:${d}@${fp(d)}`, `${r.id}: ${d} is an evaluation folder or file; evals stay out of a shipped skill (or list the item on eval_folder_allow)`, [`skill:${r.id}`]));
    }
  }
  return out;
}

// ---------------------------------------------------------------------------
// H17, every copy of references/untrusted-content.md matches the canonical one.

export function ruleH17(root, rows, config) {
  const out = [];
  const canon = path.join(root, config.canonical_untrusted_content ?? '');
  if (!config.canonical_untrusted_content) return out;
  if (!fs.existsSync(canon)) {
    // Fail closed once the reading skill has landed: its row, or any copy of
    // the file, means the canonical file was moved or deleted.
    const landed = rows.some((r) => r.id === 'untrusted-content-reading' && isActive(r)) ||
      rows.some((r) => r.path && fs.existsSync(path.join(root, r.path)) && listTree(path.join(root, r.path)).files.some((f) => path.posix.basename(f.rel) === 'untrusted-content.md'));
    if (landed) out.push(fail('H17', `canonical-missing:${config.canonical_untrusted_content}`, `${config.canonical_untrusted_content} is missing although the reading skill or a copy of its file exists; restore it or update canonical_untrusted_content in ${HYGIENE_CONFIG_FILE}`));
    return out;
  }
  const want = sha(fs.readFileSync(canon));
  for (const r of rows) {
    const abs = path.join(root, r.path ?? '');
    if (!r.path || !fs.existsSync(abs)) continue;
    for (const f of listTree(abs).files) {
      if (path.posix.basename(f.rel) !== 'untrusted-content.md') continue;
      if (sha(fs.readFileSync(f.abs)) !== want)
        out.push(fail('H17', `untrusted-copy:${r.id}:${f.rel}`, `${r.id}: ${f.rel} is not a byte-for-byte copy of ${config.canonical_untrusted_content}`, [`skill:${r.id}`]));
    }
  }
  return out;
}

// ---------------------------------------------------------------------------
// H18, a new or touched row is in format 2.

/** JSON with every object's keys sorted, so a reordering alone is not read as a change. */
function canonicalJson(v) {
  if (Array.isArray(v)) return `[${v.map(canonicalJson).join(',')}]`;
  if (v && typeof v === 'object') return `{${Object.keys(v).sort().map((k) => `${JSON.stringify(k)}:${canonicalJson(v[k])}`).join(',')}}`;
  return JSON.stringify(v ?? null);
}

/**
 * The row key a touch is judged on: its version, status and history length,
 * its folder (path), and its whole provenance record (source, which holds the
 * upstreams; a top-level upstreams list is read too). Changing where a row's
 * files are or where they came from touches the row even without a version bump.
 */
const touchKey = (r) => canonicalJson({
  version: r.version ?? null,
  status: r.status ?? null,
  history: list(r.history).length,
  path: r.path ?? null,
  source: r.source ?? null,
  upstreams: r.upstreams ?? null,
});

/**
 * baseCatalog: the catalog at the base the change is judged against (a branch
 * point or main). A row that is new, or whose version, status, history length,
 * path or provenance record (source and its upstreams) moved, is "touched" and
 * must carry a whole format 2 record: its own source.format is 2, its origin is
 * one of the four origins (in-house, ideas-derived, adapted, third-party), its
 * upstreams are a list, and it carries changes (the catalog's top-level format
 * does not count); and no provenance baseline entry
 * defers any of its folder files (PROVENANCE.md, notice, licence lines),
 * because a touched item ships its generated files with the change.
 * provenanceEntries: provenance-baseline.json's baseline_violations.
 */
export function ruleH18(baseCatalog, catalog, provenanceEntries = []) {
  const out = [];
  if (!baseCatalog) return out;
  const base = new Map(list(baseCatalog.items).map((r) => [r.id, r]));
  const deferred = (id) => provenanceEntries.filter((e) => {
    const seg = String(e?.subject ?? '').split(':');
    return seg.slice(1).some((x) => x === id || x.startsWith(`${id}/`));
  });
  for (const r of list(catalog?.items)) {
    const was = base.get(r.id);
    if (was && touchKey(was) === touchKey(r)) continue;
    const kind = was ? 'touched' : 'new';
    // The row's own record decides; the catalog's top-level format never excuses a row.
    const src = r.source;
    if (src?.format !== 2) out.push(fail('H18', `format2:${r.id}`, `${r.id}: a ${kind} row must be in provenance format 2 (set source.format to 2 and fill the format 2 record)`, [`skill:${r.id}`]));
    else {
      const missing = ['origin', 'upstreams', 'changes'].filter((k) => !(k in src) || src[k] == null);
      if (missing.length) out.push(fail('H18', `format2-fields:${r.id}`, `${r.id}: the format 2 record of a ${kind} row lacks ${missing.join(', ')}`, [`skill:${r.id}`]));
      else {
        if (!ORIGINS.includes(src.origin)) out.push(fail('H18', `format2-origin:${r.id}`, `${r.id}: the format 2 record of a ${kind} row has origin ${JSON.stringify(src.origin)}, which is not one of ${ORIGINS.join(', ')}`, [`skill:${r.id}`]));
        if (!Array.isArray(src.upstreams)) out.push(fail('H18', `format2-upstreams:${r.id}`, `${r.id}: the format 2 record of a ${kind} row must list its upstreams (an array, empty when there are none)`, [`skill:${r.id}`]));
      }
    }
    for (const e of deferred(r.id))
      out.push(fail('H18', `deferred:${r.id}:${e.rule}:${e.subject}`, `${r.id}: a ${kind} row cannot keep a provenance baseline entry (${e.rule} ${e.subject}); generate its folder files with the change and remove the entry`, [`skill:${r.id}`]));
  }
  return out;
}

// ---------------------------------------------------------------------------
// H19, the job-domain vocabulary (OD-02): one domain label per concept.

/** Domains an old label may not be spelled with once its unified form exists: { old: unified }. */
export const DOMAIN_MERGES = Object.freeze({ statistics: 'stats' });

export function jobDomain(job) {
  return String(job ?? '').split('.')[0];
}

/**
 * jobs: jobs.json (optional). Every job domain in use by an active skill or a
 * required job must be listed in jobs.vocabulary.domains, and a merged label
 * (statistics) is never spelled with its old name.
 */
export function ruleH19(rows, jobs, extraJobs = []) {
  const out = [];
  const used = new Map();
  for (const r of rows.filter(isActive)) used.set(r.job, `skill:${r.id}`);
  for (const j of extraJobs) if (!used.has(j)) used.set(j, 'extension');
  for (const [job, ref] of used) {
    const d = jobDomain(job);
    if (DOMAIN_MERGES[d])
      out.push(fail('H19', `domain-merge:${job}`, `${ref}: job "${job}" spells the domain "${d}"; the vocabulary uses "${DOMAIN_MERGES[d]}"`, [ref]));
  }
  if (jobs == null) return out;
  const vocab = list(jobs.vocabulary?.domains);
  if (!vocab.length) {
    out.push(fail('H19', 'vocabulary-invalid', 'jobs.json vocabulary.domains must be a nonempty array'));
    return out;
  }
  const set = new Set(vocab);
  for (const d of Object.keys(DOMAIN_MERGES))
    if (set.has(d)) out.push(fail('H19', `vocabulary-merge:${d}`, `jobs.json vocabulary.domains lists "${d}"; use "${DOMAIN_MERGES[d]}"`));
  for (const [job, ref] of used) {
    const d = jobDomain(job);
    if (!set.has(d) && !DOMAIN_MERGES[d]) out.push(fail('H19', `domain:${d}`, `${ref}: job "${job}" uses the domain "${d}", which jobs.json vocabulary.domains does not list`, [ref]));
  }
  for (const j of list(jobs.required)) {
    const d = jobDomain(j?.job);
    if (j?.job && !set.has(d)) out.push(fail('H19', `required-domain:${j.job}`, `required job "${j.job}" uses the domain "${d}", which vocabulary.domains does not list`));
  }
  return out;
}

// ---------------------------------------------------------------------------
// The whole set.

export function hygieneFailures({ root, catalog, jobs = null, config = readHygieneConfig(root), baseCatalog = null, extraJobs = [], provenanceEntries = [] }) {
  const rows = list(catalog?.items);
  const cache = new Map();
  const filesOf = (r) => {
    if (!cache.has(r.id)) cache.set(r.id, textFilesOf(root, r));
    return cache.get(r.id);
  };
  const scanCache = new Map();
  const scanOf = (r) => {
    if (!scanCache.has(r.id)) scanCache.set(r.id, scanFilesOf(root, r));
    return scanCache.get(r.id);
  };
  const siblings = rows.map((r) => r.path).filter(Boolean);
  return [
    ...ruleH1(rows),
    ...ruleH2(root, rows, filesOf, { siblings }),
    ...ruleH3(root, rows, filesOf, config),
    ...ruleH4(rows, filesOf),
    ...ruleH5(rows, filesOf),
    ...ruleH6(rows, filesOf, config),
    ...ruleH7(rows, filesOf),
    ...ruleH8(rows, config),
    ...ruleH9(rows),
    ...ruleH10(root, config),
    ...ruleH11(rows, scanOf),
    ...ruleH12(rows, scanOf, config),
    ...ruleH13(rows, scanOf, config),
    ...ruleH14(rows, scanOf),
    ...ruleH15(rows, scanOf, config),
    ...ruleH16(root, rows, config),
    ...ruleH17(root, rows, config),
    ...ruleH18(baseCatalog, catalog, provenanceEntries),
    ...ruleH19(rows, jobs, extraJobs),
  ];
}

export { normalizeName, tokenSet };
