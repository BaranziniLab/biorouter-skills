#!/usr/bin/env node
// Generates the README tables, the NOTICE file and the provenance folder files from catalog.json.
//
//   node scripts/render-readme.mjs          # rewrite README.md's generated sections, NOTICE and the folder files
//   node scripts/render-readme.mjs --check  # fail when any of them differs from what the catalog generates
//   node scripts/render-readme.mjs --root <dir>   # another checkout (the tests use a throwaway one)
//
// README.md keeps its hand-written prose; only the text between
// <!-- catalog:begin NAME --> and <!-- catalog:end NAME --> is generated.
//
// The folder files are written only for rows where folderProvenanceWanted()
// holds (format 2, and no PV9 deferral in provenance-baseline.json): the
// item's PROVENANCE.md, and metadata.origin, metadata.credit and
// metadata.curated_by in every SKILL.md of the item (the format 1 keys
// upstream_licence, upstream_author and source go, and upstream unless it
// names a source of the row). A deferred row's files wait for its next
// release, and --check leaves them alone.

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  CURATED_BY,
  SHIPPED_USES,
  creditLine,
  currentIdeas,
  folderProvenanceWanted,
  frontmatterCredits,
  groupSources,
  isLabOwned,
  isPublication,
  labCopyrightLine,
  licenceTokens,
  provenanceFormat,
  subjectId,
  sourceKey,
  sourceName,
  sourceUrl,
  usesOf,
} from './lib/catalog-rules.mjs';
import { readProvenanceBaseline } from './lib/provenance-baseline.mjs';
import { PROVENANCE_FILE, mdCode, mdLink, mdText, oneLine, renderProvenanceMd } from './lib/provenance-md.mjs';
import { retiredMetadataKey, setMetadata } from './lib/frontmatter.mjs';
import { REPO_ROOT, skillFilesIn } from './lib/repo.mjs';

const BSD = new Set(['BSD-2-Clause', 'BSD-3-Clause']);
const esc = (s) => String(s ?? '').replace(/\|/g, '\\|').replace(/\n/g, ' ');
const link = (repo) => `[${repo}](https://github.com/${repo})`;
const list = (x) => (Array.isArray(x) ? x : []);
const uniq = (xs) => [...new Set(xs)];
const shipped = (u) => usesOf(u).some((x) => SHIPPED_USES.includes(x));
const ORIGIN_LABELS = { 'in-house': 'In-house', 'ideas-derived': 'Ideas-derived', adapted: 'Adapted', 'third-party': 'Third-party' };
const NOT_CLASSIFIED = 'Not yet classified';

function invocation(row) {
  if (row.kind === 'bundle') return `Bundle, ${Object.values(row.components ?? {}).filter((c) => c.status === 'active').length} skills`;
  return row.invocation === 'user' ? `\`/${row.id}\`` : 'Auto';
}

function itemTable(rows) {
  const lines = ['| Skill | Version | Invocation | Licence | What it does |', '|---|---|---|---|---|'];
  for (const r of rows) {
    lines.push(`| [\`${r.id}\`](${r.path}) | ${r.version} | ${invocation(r)} | ${esc(r.licence)} | ${esc(r.summary)} |`);
  }
  return lines.join('\n');
}

function bioTable(rows) {
  const lines = ['| Bundle | Version | Skills | What it covers |', '|---|---|---|---|'];
  for (const r of rows) {
    const n = Object.values(r.components ?? {}).filter((c) => c.status === 'active').length;
    lines.push(`| [\`${r.id}\`](${r.path}) | ${r.version} | ${n} | ${esc(r.summary)} |`);
  }
  return lines.join('\n');
}

function movedTable(rows, byId) {
  if (!rows.length) return 'Nothing has moved or retired yet.';
  const lines = ['| Old skill | Final version | Status | Use instead |', '|---|---|---|---|'];
  for (const r of rows) {
    let use;
    if (r.status.startsWith('superseded_by:builtin:')) use = `the built-in \`${r.status.slice('superseded_by:builtin:'.length)}\` skill (update Biorouter)`;
    else if (r.status.startsWith('superseded_by:')) {
      const t = r.status.slice('superseded_by:'.length);
      use = `[\`${t}\`](${byId.get(t)?.path ?? t})`;
    } else {
      const u = r.retired?.use;
      use = u ? (u.startsWith('builtin:') ? `the built-in \`${u.slice(8)}\` skill` : `[\`${u}\`](${byId.get(u)?.path ?? u})`) : 'nothing';
    }
    const status = r.status === 'retired' ? `Retired: ${esc(r.retired?.reason)}` : 'Merged';
    lines.push(`| \`${r.id}\` | ${r.version} | ${status} | ${use} |`);
  }
  return lines.join('\n');
}

/** The format 1 label, as the catalog records it: every distinct licence of one repository. */
function sourceLabel(row) {
  const s = row.source ?? {};
  if (s.origin === 'adapted') {
    const repos = new Map();
    for (const u of s.upstreams ?? []) {
      if (!repos.has(u.repo)) repos.set(u.repo, []);
      const lics = repos.get(u.repo);
      for (const t of licenceTokens(u.licence)) if (!lics.includes(t)) lics.push(t);
    }
    return [...repos].map(([repo, lics]) => `${link(repo)} (${lics.join(', ')})`).join(', ');
  }
  if (s.origin === 'lab') return 'Lab-original';
  const insp = s.inspired_by ?? [];
  return insp.length ? `Native rewrite inspired by ${insp.map(link).join(' and ')}; no upstream text copied` : 'Native';
}

const USE_NOTES = { dependency: 'a dependency', launched: 'run at run time', hosted: "run on its publisher's servers" };

/** The README's words for a source whose repository has no licence file at its pin, as PROVENANCE.md's licence cell writes them. */
const NO_LICENCE_FILE = 'no licence file in its repository';

/**
 * One source group of a format 2 row: "[name](url) by credit (licences)", noting a source that is not redistributed.
 * A group whose entries all record licence_file false makes no licence claim (only the lab's own work may be such a source).
 */
function groupLabel(g) {
  const u = g.entries.find((e) => e.url) ?? g.entries[0];
  const url = sourceUrl(u) ?? (u.repo ? `https://github.com/${u.repo}` : null);
  const lic = g.entries.every((e) => e.licence_file === false) ? NO_LICENCE_FILE : g.licences.join(', ') || 'licence not recorded';
  let s = `${mdLink(g.name, url)} by ${mdText(g.credit) || 'an uncredited author'} (${lic})`;
  if (!g.entries.some(shipped)) {
    const notes = uniq(g.entries.flatMap(usesOf).map((x) => USE_NOTES[x] ?? x));
    if (notes.length) s += `, ${notes.join(' and ')}`;
  }
  return s;
}

/** The Origin and Sources and credit cells of one active row. */
function provenanceCells(row, catalogFormat) {
  if (provenanceFormat(row, catalogFormat) === 1) return [NOT_CLASSIFIED, sourceLabel(row)];
  const origin = row.source?.origin;
  const groups = groupSources(list(row.source?.upstreams)).map(groupLabel).join(', ');
  if (origin === 'in-house' || origin === 'ideas-derived') {
    const line = mdText(creditLine(row));
    return [ORIGIN_LABELS[origin], groups ? `${line} Sources: ${groups}` : line];
  }
  return [ORIGIN_LABELS[origin] ?? mdText(origin), groups || mdText(creditLine(row))];
}

function skillNames(list_) {
  const noun = list_.every((r) => r.kind === 'bundle') ? 'bundles' : 'skills';
  return `${list_.length > 12 ? `${list_.length} ${noun}: ` : ''}${list_.map((r) => `\`${r.id}\``).join(', ')}`;
}

/** Rows grouped by identical cells, in first-appearance order. */
function groupedTable(header, rows, cellsOf) {
  const groups = new Map();
  for (const r of rows) {
    const cells = cellsOf(r);
    if (!cells) continue;
    const key = JSON.stringify(cells);
    if (!groups.has(key)) groups.set(key, { cells, rows: [] });
    groups.get(key).rows.push(r);
  }
  const lines = [`| ${header.join(' | ')} |`, `|${header.map(() => '---').join('|')}|`];
  for (const g of groups.values()) lines.push(`| ${[skillNames(g.rows), ...g.cells.map(esc)].join(' | ')} |`);
  return { lines, count: groups.size };
}

function provenanceTable(rows, catalogFormat) {
  return groupedTable(['Skills', 'Origin', 'Sources and credit', 'Licence'], rows, (r) => [...provenanceCells(r, catalogFormat), r.licence ?? '']).lines.join('\n');
}

/** "[name](url) (credit, with people)": an idea or a reference, and the people it names. */
const ideaRef = (i) => {
  const people = list(i.people).map(mdText).filter(Boolean);
  const who = [mdText(i.credit), people.length ? `with ${people.join(', ')}` : ''].filter(Boolean).join(', ');
  return `${mdLink(i.name, i.url)}${who ? ` (${who})` : ''}`;
};

/** Ideas, references and earlier versions of one active row, or null when it records none. */
function ideasCells(row, catalogFormat) {
  if (provenanceFormat(row, catalogFormat) === 1) {
    const insp = row.source?.inspired_by ?? [];
    return insp.length ? [insp.map(link).join(', '), '', ''] : null;
  }
  const src = row.source ?? {};
  const ideas = currentIdeas(row).map(ideaRef);
  const refs = list(src.references).map(ideaRef);
  for (const [folder, c] of Object.entries(row.kind === 'bundle' ? row.components ?? {} : {})) {
    for (const w of list(c.written_for_biorouter)) {
      const wi = currentIdeas(w).map(ideaRef);
      if (wi.length) ideas.push(`${mdCode(`${folder}/${w.path}`)}: ${wi.join(', ')}`);
      const wr = list(w.references).map(ideaRef);
      if (wr.length) refs.push(`${mdCode(`${folder}/${w.path}`)}: ${wr.join(', ')}`);
    }
    const ci = currentIdeas(c).map(ideaRef);
    if (ci.length) ideas.push(`${mdCode(folder)}: ${ci.join(', ')}`);
    const cr = list(c.references).map(ideaRef);
    if (cr.length) refs.push(`${mdCode(folder)}: ${cr.join(', ')}`);
  }
  const earlier = [];
  for (const h of list(row.history)) {
    if (!h?.origin && !h?.licence) continue;
    earlier.push(`${mdText(h.version)}: ${[h.origin, h.licence].filter(Boolean).map(mdText).join(', ')}`);
  }
  const old = list(src.ideas_from).filter((i) => i?.applies_to === 'earlier').map(ideaRef);
  if (old.length) earlier.push(`Ideas from ${old.join(', ')}`);
  if (!ideas.length && !refs.length && !earlier.length) return null;
  return [ideas.join('; '), refs.join('; '), earlier.join('; ')];
}

function ideasTable(rows, catalogFormat) {
  const t = groupedTable(['Skills', 'Ideas', 'References', 'Earlier versions'], rows, (r) => ideasCells(r, catalogFormat));
  return t.count ? t.lines.join('\n') : 'No item records ideas, references or earlier versions yet.';
}

function subjectOf(ids, singular, plural) {
  return ids.length === 1 ? `${ids[0]} ${singular}` : `${ids.join(', ')} ${plural}`;
}

// A block names where its material sits, always by path entry and never as a
// bare count (the #48 finding: "4 folders" names nothing). A recorded path is
// one folder or file, or a comma-joined list of files (one string per item).
// While the distinct files number at most WHERE_LIST_LIMIT they are listed as
// recorded. Past that the files are grouped by
// entry, the first two path segments of a file three or more segments deep, so
// a long list reads "skills/integrity-auditor (13 files)"; when every file falls
// under one such entry (a catalog root such as skills/.curated) the grouping
// goes a segment deeper. An entry holding one file keeps that file's full path,
// and no entry is dropped however many there are.
const WHERE_LIST_LIMIT = 20;
function entriesAt(files, depth) {
  const entries = new Map();
  for (const f of files) {
    const seg = f.split('/');
    const key = seg.length > depth ? seg.slice(0, depth).join('/') : f;
    if (!entries.has(key)) entries.set(key, []);
    entries.get(key).push(f);
  }
  return entries;
}
function whereText(paths) {
  const files = [...new Set(paths.flatMap((p) => String(p).split(', ')))];
  if (files.length <= WHERE_LIST_LIMIT) return paths.join(', ');
  const deepest = Math.max(...files.map((f) => f.split('/').length));
  let depth = 2;
  let entries = entriesAt(files, depth);
  while (entries.size === 1 && depth < deepest - 1) entries = entriesAt(files, ++depth);
  return [...entries].map(([key, fs]) => (fs.length === 1 ? fs[0] : `${key} (${fs.length} files)`)).join(', ');
}

function pinText(u) {
  if (u.commit) return `commit ${u.commit}`;
  // A publication is named by its title in the block, so its DOI, or its URL, says which one.
  if (isPublication(u)) return u.doi ? `DOI ${u.doi}` : u.url ?? (u.version ? `version ${u.version}` : '');
  if (u.version) return `version ${u.version}`;
  return '';
}

const HOLDERLESS = 'its licence names no copyright holder';
/** A guideline or paper with no copyright line: the record keeps the article's own statement whenever the article has one. */
const HOLDERLESS_PUBLICATION = 'the publication names no copyright holder';

/** "<copyright line>, licensed under X." without doubling the line's own full stop. */
function copyrightAndLicence(copyright, licence) {
  const line = String(copyright).trim();
  return /\.$/.test(line) ? `${line} Licensed under ${licence}.` : `${line}, licensed under ${licence}.`;
}
/** A record's note as a sentence of its own: capitalised, with one full stop. */
function noteSentence(note) {
  const t = oneLine(note);
  return `${t[0].toUpperCase()}${t.slice(1)}${/[.!?]$/.test(t) ? '' : '.'}`;
}
/** The lab's own work, which the copyright line at the top of the NOTICE covers. */
const LAB_WORK = "the Baranzini Lab's own work, under the copyright line at the top of this file";

const squash = (s) => String(s).toLowerCase().replace(/\s+/g, ' ').trim();

/**
 * A bracket that is wholly a company name ("InkVell Inc.", "Acme Co., Ltd.",
 * "Acme GmbH") adds no one to a credit. The test is on the whole bracket: a
 * name of at least two words ending in a legal-entity suffix. Suffixes that
 * are also ordinary surnames (Co, Sa, Ag, Bv) count only in the company
 * spelling (Co. with its stop, SA, AG, BV in capitals), so "Maria Sa",
 * "Tom Co" and "Li Ag" stay people.
 */
const SURE_SUFFIX = /^(inc|incorporated|ltd|limited|llc|llp|gmbh|corp|corporation|plc|pbc)\.?$/i;
const SPELLING_SUFFIX = /^(Co\.|CO|CO\.|SA|S\.A\.|AG|BV|B\.V\.)$/;
function isEntityBracket(raw) {
  const words = String(raw).trim().replace(/[,;\s]+$/, '').split(/[\s,]+/).filter(Boolean);
  if (words.length < 2) return false;
  const last = words[words.length - 1];
  return SURE_SUFFIX.test(last) || SPELLING_SUFFIX.test(last);
}

/** The credit with its brackets removed, case, spacing and a final stop ignored. */
const creditBase = (c) => squash(String(c).replace(/\([^)]*\)/g, ' ')).replace(/[.,;:\s]+$/, '');

/** The brackets of a credit that name something beyond a legal entity (a person, a team, a role). */
const creditBrackets = (c) =>
  [...String(c).matchAll(/\(([^)]*)\)/g)].filter((m) => !isEntityBracket(m[1])).map((m) => squash(m[1]).replace(/[.,;:\s]+$/, '')).filter(Boolean);

/**
 * Whether two credits are one organisation spelled twice: the same name once
 * brackets are set aside, and the brackets of one (leaving out a legal-entity
 * name) all found in the other. "Acme (Jane Doe)" and "Acme (John Roe)" are
 * two credits; "Synthetic Sciences (InkVell Inc.)" and "Synthetic Sciences" are one.
 */
function sameCredit(a, b) {
  if (creditBase(a) !== creditBase(b)) return false;
  const ba = creditBrackets(a);
  const bb = creditBrackets(b);
  return ba.every((x) => bb.includes(x)) || bb.every((x) => ba.includes(x));
}

/**
 * The parts of a credit line that each name someone: split at commas, semicolons and
 * "and", brackets kept whole, each part trimmed of a leading "the" and a final stop.
 */
function creditParts(c) {
  return String(c)
    .replace(/\([^)]*\)/g, (m) => m.replace(/[,;]/g, '\u0000').replace(/ and /g, '\u0001'))
    .split(/\s*[,;]\s*|\s+and\s+/)
    .map((p) => p.replace(/\u0000/g, ',').replace(/\u0001/g, ' and ').replace(/^\s*the\s+/i, '').replace(/-/g, ' ').replace(/[.\s]+$/, '').trim())
    .filter(Boolean);
}

/**
 * True when every part of credit `a` is exactly one whole part of credit `b` (the same
 * name under `sameCredit`'s normalisation), so printing `a` as well says nothing `b` does
 * not. A part that merely sits inside another name ("Li" in "Wei Li", "Anthropic" in
 * "Anthropic Foundation") is not contained: a duplicated credit is acceptable, a lost
 * one is not.
 */
export function containedIn(a, b) {
  const hay = creditParts(b);
  // The part must carry nothing its match lacks: every bracket of the part (beyond a legal entity) is in the match's.
  const same = (p, h) => creditBase(p) === creditBase(h) && creditBrackets(p).every((x) => creditBrackets(h).includes(x));
  return creditParts(a).every((p) => hay.some((h) => same(p, h)));
}

/** What makes two citations the same: case, spacing and a final full stop do not. */
const citeKey = (c) => squash(c).replace(/[.\s]+$/, '');

/**
 * Credit lines with each organisation named once: credits that differ only in
 * spelling (see `sameCredit`) collapse to the fullest spelling, in the place of
 * the first. A compound credit ("X and Jane Doe") is printed as its source
 * gave it, because its wording is the source's own.
 */
export function dedupeCredits(credits) {
  const kept = [];
  for (const c of credits) {
    const i = kept.findIndex((k) => sameCredit(k, c));
    if (i < 0) kept.push(c);
    else if (creditBrackets(c).length > creditBrackets(kept[i]).length || (creditBrackets(c).length === creditBrackets(kept[i]).length && c.length > kept[i].length)) kept[i] = c;
  }
  // A credit that is exactly one whole part of a compound credit of the same line ("K-Dense Inc."
  // beside "K-Dense Inc., Timothy Kassis") is not printed twice; every name stays in the line.
  return kept.filter((c, i) => !kept.some((o, j) => j !== i && containedIn(c, o) && (!containedIn(o, c) || j < i)));
}

/** Citations with each one printed once (see `citeKey`), the first spelling kept. */
export function dedupeCites(cites) {
  const seen = new Set();
  return cites.filter((c) => !seen.has(citeKey(c)) && seen.add(citeKey(c)));
}

/** "a", "a and b", "a, b and c". */
function joinAnd(xs) {
  return xs.length < 2 ? xs.join('') : `${xs.slice(0, -1).join(', ')} and ${xs[xs.length - 1]}`;
}

/** `text` broken into lines of at most `width` characters, at spaces. */
function wrapText(text, width) {
  const out = [];
  let line = '';
  for (const word of text.split(' ')) {
    if (line && line.length + 1 + word.length > width) {
      out.push(line);
      line = word;
    } else line = line ? `${line} ${word}` : word;
  }
  if (line) out.push(line);
  return out;
}

/** True when credit line `credit` already names `person` (as a whole name, not inside another word). */
function namesPerson(credit, person) {
  const esc = String(person).replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  return new RegExp(`(^|[^\\p{L}\\p{N}])${esc}($|[^\\p{L}\\p{N}])`, 'u').test(String(credit));
}

/**
 * The items whose notice file still lacks an upstream line, a NOTICE or a fixed
 * text it owes (a PV7 entry, or a PV13 fixed-text entry on the notice file, in
 * `baseline`): they gain it at their next release, and the NOTICE says so.
 */
function noticeFilesPending(catalog, baseline) {
  const byId = new Map((catalog.items ?? []).map((r) => [r.id, r]));
  const ids = new Set();
  for (const b of list(baseline?.baseline_violations)) {
    const id = subjectId(b?.subject);
    const row = byId.get(id);
    if (!row || row.status !== 'active') continue;
    if (b.rule === 'PV7' || (b.rule === 'PV13' && String(b.subject).startsWith('fixed-text:') && String(b.subject).endsWith(`:${row.notice_file}`))) ids.add(id);
  }
  return [...ids].sort();
}

/** True when `baseline` defers the Apache NOTICE an item's notice file owes `key` (a PV7 notice-apache entry). */
function noticeDeferred(baseline, id, key) {
  return list(baseline?.baseline_violations).some((b) => b?.rule === 'PV7' && b.subject === `notice-apache:${id}:${key}`);
}

/**
 * The repository NOTICE. Format 1 rows keep the shape they always had (active
 * adapted rows, one block per upstream and change note); format 2 rows list
 * every source they redistribute, with its credit, and the work they use
 * without redistributing it (dependencies, programs launched at run time,
 * data and services) under "Other credited work". Each id appears once per
 * block, and a source whose licence names no holder says so. An Apache
 * source's NOTICE (upstream_notice) is said to ship with an item only when that
 * item's notice file carries it: an item whose PV7 notice-apache entry sits in
 * `baseline` (provenance-baseline.json) gets it at its next release, and the
 * line says so.
 */
export function renderNotice(catalog, { baseline = null } = {}) {
  const catalogFormat = catalog.format;
  const blocks = new Map();
  const others = new Map();
  const add = (map, key, make, id, p, u = null) => {
    if (!map.has(key)) map.set(key, { ...make(), ids: [], paths: [], sources: [] });
    const g = map.get(key);
    if (!g.ids.includes(id)) g.ids.push(id);
    if (p && !g.paths.includes(p)) g.paths.push(p);
    if (u) g.sources.push(u);
  };
  for (const r of (catalog.items ?? []).filter((x) => x.status === 'active')) {
    const ups = list(r.source?.upstreams);
    if (provenanceFormat(r, catalogFormat) === 1) {
      if (r.source?.origin !== 'adapted') continue;
      const changes = r.source.changes ?? '';
      for (const u of ups) {
        add(blocks, JSON.stringify([1, u.repo, u.commit, u.licence, u.copyright ?? null, changes]), () => ({ format: 1, u, changes }), r.id, u.path);
      }
      continue;
    }
    for (const u of ups) {
      // A commit pins the source on its own; the version is the key only for a source with no commit (it is what the block prints).
      if (shipped(u)) add(blocks, JSON.stringify([2, sourceKey(u), u.commit ?? null, u.commit ? null : u.version ?? null, u.licence ?? null, u.licence_file ?? null, u.copyright ?? null, u.licence_note ?? null, isLabOwned(u)]), () => ({ format: 2, u }), r.id, u.path, u);
      else add(others, JSON.stringify(['source', sourceKey(u), u.version ?? null, u.licence ?? null]), () => ({ kind: 'source', u }), r.id, null);
    }
    for (const d of list(r.source?.data_and_services)) add(others, JSON.stringify(['data', d.name, d.url ?? null]), () => ({ kind: 'data', d }), r.id, null);
  }

  const shippedText = [];
  for (const g of blocks.values()) {
    const { u } = g;
    const subject = subjectOf(g.ids, 'includes', 'include');
    const where = whereText(g.paths);
    const ident = g.format === 1 ? u.repo : u.repo ?? (isPublication(u) ? sourceName(u) : sourceUrl(u) ?? sourceName(u));
    const said = [where, pinText(u)].filter(Boolean).join(', ');
    let text = `${subject} material from ${ident}${said ? ` (${said})` : ''}`;
    // The lab's own work is under the line at the top; a repository with no
    // licence file gets no licence claim. A holder-less source gets the fixed
    // sentence only: its copyright_note is for the item's PROVENANCE.md.
    if (g.format === 2 && isLabOwned(u)) text += u.licence_file === false ? `, ${LAB_WORK}; that repository has no licence file.` : `, ${LAB_WORK}, licensed under ${u.licence}.`;
    else if (u.copyright) text += `,\n${copyrightAndLicence(u.copyright, u.licence)}`;
    else text += `, licensed under ${u.licence}; ${g.format === 2 && isPublication(u) ? HOLDERLESS_PUBLICATION : HOLDERLESS}.`;
    // A note beside the licence says what it grants where the copyright line seems to say otherwise
    // (a BMJ article's statement reads "No commercial re-use" while its licence paragraph grants CC BY 4.0).
    if (g.format === 2 && !isLabOwned(u) && oneLine(u.licence_note)) text += ` ${noteSentence(u.licence_note)}`;
    if (g.format === 1 && g.changes) text += ` Changes: ${g.changes}`;
    if (g.format === 2) {
      // One block may hold the same source as several items record it: every item's credit, people and
      // citation are printed, each once, and a person a credit already names is not repeated after it.
      const credits = dedupeCredits(uniq(g.sources.map((x) => oneLine(x.credit)).filter(Boolean)));
      const people = uniq(g.sources.flatMap((x) => list(x.people)).map(oneLine).filter(Boolean)).filter((n) => !credits.some((c) => namesPerson(c, n)));
      text += `\nCredited to ${credits.length ? joinAnd(credits) : 'an uncredited author'}${people.length ? `, with ${people.join(', ')}` : ''}.`;
      for (const c of dedupeCites(uniq(g.sources.map((x) => oneLine(x.cite)).filter(Boolean)))) text += `\nCite: ${c}`;
    }
    if (licenceTokens(u.licence).some((x) => BSD.has(x))) text += `\nThe names of the copyright holders and contributors are not used to endorse or promote Biorouter.`;
    if (g.format === 2 && u.upstream_notice === true) {
      const later = g.ids.filter((id) => noticeDeferred(baseline, id, sourceKey(u)));
      const now = g.ids.filter((id) => !later.includes(id));
      if (now.length) text += `\nIts NOTICE file is reproduced in the notice file of ${later.length ? now.join(', ') : 'each item named here'}.`;
      if (later.length) text += `\nIts NOTICE file ships in the notice file of ${later.join(', ')} from ${later.length === 1 ? 'its' : 'their'} next release.`;
    }
    shippedText.push(text);
  }

  const otherText = [];
  for (const g of others.values()) {
    const subject = subjectOf(g.ids, 'uses', 'use');
    if (g.kind === 'source') {
      const { u } = g;
      const ident = [u.repo ?? sourceUrl(u), u.version ? `version ${u.version}` : null].filter(Boolean).join(', ');
      let text = `${subject} ${sourceName(u)}${ident ? ` (${ident})` : ''} by ${oneLine(u.credit) || 'an uncredited author'}, licensed under ${u.licence}: ${oneLine(u.what)} (${usesOf(u).join(', ')}, not redistributed).`;
      if (u.cite) text += ` Cite: ${oneLine(u.cite)}`;
      otherText.push(text);
    } else {
      const { d } = g;
      let text = `${subject} ${oneLine(d.name)}${d.url ? ` (${d.url})` : ''}, a ${d.kind ?? 'source'}${d.credit ? ` by ${oneLine(d.credit)}` : ''}`;
      text += d.terms ? `; terms: ${oneLine(d.terms)}.` : '; terms not recorded.';
      if (d.cite) text += ` Cite: ${oneLine(d.cite)}`;
      otherText.push(text);
    }
  }

  const pending = noticeFilesPending(catalog, baseline);
  const one = pending.length === 1;
  const pendingText = pending.length
    ? wrapText(`The notice ${one ? 'file' : 'files'} of ${joinAnd(pending)} ${one ? 'gains' : 'gain'} the lines ${one ? 'it still lacks' : 'they still lack'} at ${one ? 'its' : 'their'} next release.`, 80)
    : [];
  return [
    'Biorouter Skills',
    labCopyrightLine(2026),
    CURATED_BY,
    '',
    'Each skill and bundle carries its own licence, recorded in catalog.json and in',
    'the license line of its SKILL.md files. Material written here is licensed under',
    'the Apache License, Version 2.0 (see LICENSE). Material adapted from upstream',
    'projects keeps its upstream licence; the archive of each such skill carries the',
    'upstream copyright line and licence text in its notice file.',
    ...pendingText,
    '',
    'This file is generated from catalog.json by scripts/render-readme.mjs.',
    '',
    'Upstream material',
    '=================',
    '',
    shippedText.join('\n\n'),
    '',
    ...(otherText.length ? ['Other credited work', '===================', '', otherText.join('\n\n'), ''] : []),
  ].join('\n');
}

export function renderSections(catalog) {
  const items = catalog.items;
  const byId = new Map(items.map((r) => [r.id, r]));
  const active = items.filter((r) => r.status === 'active');
  return {
    core: itemTable(active.filter((r) => r.category === 'core')),
    developer: itemTable(active.filter((r) => r.category === 'developer')),
    biomedical: bioTable(active.filter((r) => r.category === 'biomedical')),
    moved: movedTable(items.filter((r) => r.status !== 'active'), byId),
    provenance: provenanceTable(active, catalog.format),
    'provenance-ideas': ideasTable(active, catalog.format),
    counts: `${active.filter((r) => r.category === 'core').length} core skills, ${active.filter((r) => r.category === 'developer').length} developer skills and ${active.filter((r) => r.category === 'biomedical').length} biomedical bundles (${active.filter((r) => r.category === 'biomedical').reduce((n, r) => n + Object.values(r.components ?? {}).filter((c) => c.status === 'active').length, 0)} skills) are active; ${items.length - active.length} older skills have moved or retired.`,
  };
}

export function applySections(readme, sections) {
  let out = readme;
  for (const [name, body] of Object.entries(sections)) {
    const re = new RegExp(`(<!-- catalog:begin ${name} -->)[\\s\\S]*?(<!-- catalog:end ${name} -->)`);
    if (!re.test(out)) throw new Error(`README.md has no <!-- catalog:begin ${name} --> ... <!-- catalog:end ${name} --> block`);
    out = out.replace(re, (_, a, b) => `${a}\n${body}\n${b}`);
  }
  return out;
}

/**
 * The provenance folder files of every active row whose files are wanted now:
 * [{ rel, next, current }] with paths relative to the root (current is null
 * for a missing file). A SKILL.md without front matter is left to
 * check-catalog.mjs, which reports it.
 */
export function folderFiles(root, catalog, baseline = readProvenanceBaseline(root)) {
  const out = [];
  const read = (rel) => (fs.existsSync(path.join(root, rel)) ? fs.readFileSync(path.join(root, rel), 'utf8') : null);
  for (const row of catalog.items ?? []) {
    if (row.status !== 'active' || !row.path) continue;
    if (!folderProvenanceWanted(row, { catalogFormat: catalog.format, baseline })) continue;
    if (!fs.existsSync(path.join(root, row.path))) continue;
    const rel = `${row.path}/${PROVENANCE_FILE}`;
    out.push({ rel, next: renderProvenanceMd(row, catalog), current: read(rel) });
    for (const s of skillFilesIn(root, row.path)) {
      if (!s.ok) continue;
      const next = setMetadata(s.text, frontmatterCredits(row, s.rel), { remove: retiredMetadataKey(row) });
      out.push({ rel: `${row.path}/${s.rel}`, next, current: s.text });
    }
  }
  return out;
}

function main() {
  const argv = process.argv.slice(2);
  const check = argv.includes('--check');
  const at = argv.indexOf('--root');
  const root = at === -1 ? REPO_ROOT : path.resolve(argv[at + 1]);
  const catalog = JSON.parse(fs.readFileSync(path.join(root, 'catalog.json'), 'utf8'));
  const readmePath = path.join(root, 'README.md');
  const noticePath = path.join(root, 'NOTICE');
  const readme = fs.readFileSync(readmePath, 'utf8');
  const nextReadme = applySections(readme, renderSections(catalog));
  const baseline = readProvenanceBaseline(root);
  const nextNotice = renderNotice(catalog, { baseline });
  const files = folderFiles(root, catalog, baseline);
  const itemCount = files.filter((f) => f.rel.endsWith(`/${PROVENANCE_FILE}`)).length;
  if (check) {
    const stale = [];
    if (nextReadme !== readme) stale.push('README.md');
    if (!fs.existsSync(noticePath) || fs.readFileSync(noticePath, 'utf8') !== nextNotice) stale.push('NOTICE');
    for (const f of files) if (f.current !== f.next) stale.push(f.rel);
    if (stale.length) {
      console.error(`${stale.join(', ')} ${stale.length === 1 ? 'differs' : 'differ'} from what catalog.json generates; run node scripts/render-readme.mjs`);
      process.exit(1);
    }
    console.log(itemCount ? `README.md, NOTICE and the provenance files of ${itemCount} item(s) are current` : 'README.md and NOTICE are current');
    return;
  }
  fs.writeFileSync(readmePath, nextReadme);
  fs.writeFileSync(noticePath, nextNotice);
  let wrote = 0;
  for (const f of files) {
    if (f.current === f.next) continue;
    fs.writeFileSync(path.join(root, f.rel), f.next);
    wrote++;
  }
  console.log(wrote ? `wrote README.md, NOTICE and ${wrote} provenance file(s)` : 'wrote README.md and NOTICE');
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) main();
