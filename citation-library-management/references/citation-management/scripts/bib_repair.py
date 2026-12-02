#!/usr/bin/env python3
"""Repair a .bib file from a reviewed patch list, and report likely duplicates.

Standard library only. Offline: it never contacts a registry. The agent (or the
person) looks each reference up elsewhere, then records the verified result in a
patch file; this script applies that file and keeps an audit trail in the .bib.

The patch-with-an-audit-trail idea is adapted from bibtidy by Yunguan Fu (MIT,
mathpluscode/bibtidy at a575d79). The code here is written for this skill: it
uses this skill's brace-aware parser and renderer, writes a new file rather
than editing in place by default, and never deletes anything.

Subcommands:

  duplicates FILE.bib [--json]
      Report entries that look like the same work. Reports only, never edits.
        - the same DOI (after removing the URL prefix and TeX escapes),
        - the same citation key,
        - a title that is the same or nearly the same (word-set overlap of 0.90
          or more) AND the same first-author surname,
        - a preprint and a journal version of the same title and first author.

  apply FILE.bib PATCHES.json (-o OUT.bib | --in-place)
      Apply the patches. The original of every changed entry stays in the file
      as % comment lines, followed by the sources and the reason. Every other
      line of the file is kept byte for byte.

Patch file: a JSON list of objects, one per entry key.

  {"key": "smith2024tumor", "action": "fix",
   "sources": ["https://doi.org/10.5555/example"],
   "explanation": "volume and pages added from the Crossref record",
   "fields": {"volume": "12", "pages": "100--110", "note": null},
   "entry_type": "article"}                       (entry_type is optional)

  {"key": "k", "action": "not_found", "explanation": "..."}
      comments the entry out; no registry record and no web record was found.
  {"key": "k", "action": "duplicate", "duplicate_of": "other", "explanation": "..."}
      leaves the entry and adds a note above it; the person decides.
  {"key": "k", "action": "review", "sources": ["https://..."], "explanation": "..."}
      leaves the entry and adds a note above it; the evidence stayed unclear.

A field set to null is removed. A field left out is unchanged. A fix needs at
least one https source and an explanation. A DOI added to an entry that had none
is allowed but is listed in the summary so the person can confirm it.

Safety rules the script enforces:
  - Output goes to a NEW file (-o). With --in-place the original is first copied
    to FILE.bib.orig (which must not exist yet), then replaced atomically.
    Nothing is ever deleted and no existing file is overwritten.
  - Fixed entries are rendered through this skill's renderer, so text from a
    patch cannot inject TeX or extra entries.
  - Patch notes are reduced to one line and cannot start a new entry.
  - Every key in the patch file must be in the .bib exactly once.
  - The result is parsed again; the set of keys must be exactly what the patches
    should leave, or nothing is written.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from typing import Dict, List, Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import parse_bibtex, render_entry  # noqa: E402

MARK = '% citation-repair: '
ACTIONS = ('fix', 'not_found', 'duplicate', 'review')
_URL = re.compile(r'https://[^\s<>"]+')
_DOI_PREFIX = re.compile(r'^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)', re.IGNORECASE)
_TEX_ESCAPE = re.compile(r'\\([_&%#$])')


# --- helpers ---------------------------------------------------------------

def normalise_doi(value: str) -> str:
    return _TEX_ESCAPE.sub(r'\1', _DOI_PREFIX.sub('', (value or '').strip())).lower()


def _plain(text: str) -> str:
    text = re.sub(r'\\[A-Za-z]+\s*', ' ', text or '')
    text = re.sub(r'\\.', ' ', text)
    text = text.replace('{', '').replace('}', '')
    return text


def normalise_title(title: str) -> List[str]:
    import unicodedata

    folded = unicodedata.normalize('NFKD', _plain(title).lower())
    folded = ''.join(c for c in folded if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9\s]', ' ', folded).split()


def first_surname(authors: str) -> str:
    import unicodedata

    if not authors:
        return ''
    first = authors.split(' and ')[0].strip()
    if ',' in first:
        surname = first.split(',')[0]
    else:
        words = first.split()
        surname = words[-1] if words else ''
    surname = unicodedata.normalize('NFKD', _plain(surname).lower())
    return re.sub(r'[^a-z]', '', ''.join(c for c in surname if not unicodedata.combining(c)))


def jaccard(a: List[str], b: List[str]) -> float:
    sa, sb = set(a), set(b)
    return len(sa & sb) / len(sa | sb) if sa and sb else 0.0


def _is_preprint(entry: Dict) -> bool:
    fields = entry['fields']
    return bool(fields.get('eprint') or 'arxiv' in fields.get('howpublished', '').lower()
                or 'arxiv' in fields.get('journal', '').lower()
                or 'biorxiv' in fields.get('journal', '').lower()
                or 'medrxiv' in fields.get('journal', '').lower())


# --- duplicates ------------------------------------------------------------

def find_duplicates(entries: List[Dict]) -> List[Dict]:
    groups: List[Dict] = []

    by_doi: Dict[str, List[str]] = {}
    for entry in entries:
        doi = normalise_doi(entry['fields'].get('doi', ''))
        if doi:
            by_doi.setdefault(doi, []).append(entry['key'])
    for doi, keys in by_doi.items():
        if len(keys) > 1:
            groups.append({'kind': 'same_doi', 'doi': doi, 'keys': keys})

    by_key: Dict[str, int] = {}
    for entry in entries:
        by_key[entry['key']] = by_key.get(entry['key'], 0) + 1
    for key, count in by_key.items():
        if count > 1:
            groups.append({'kind': 'same_key', 'key': key, 'count': count,
                           'note': 'one entry would shadow the other, even if they are different papers'})

    prepared = [(e, normalise_title(e['fields'].get('title', '')), first_surname(e['fields'].get('author', '')))
                for e in entries]
    seen_pairs = {tuple(sorted(g['keys'])) for g in groups if g['kind'] == 'same_doi'}
    for i in range(len(prepared)):
        for j in range(i + 1, len(prepared)):
            a, ta, sa = prepared[i]
            b, tb, sb = prepared[j]
            if not ta or not tb or not sa or sa != sb:
                continue
            pair = tuple(sorted((a['key'], b['key'])))
            if pair in seen_pairs or a['key'] == b['key']:
                continue
            score = jaccard(ta, tb)
            if score >= 0.90:
                kind = 'preprint_and_published' if _is_preprint(a) != _is_preprint(b) else 'similar_title_same_first_author'
                groups.append({'kind': kind, 'keys': list(pair), 'title_overlap': round(score, 2)})
                seen_pairs.add(pair)
    return groups


# --- apply -----------------------------------------------------------------

def _one_line(text: str) -> str:
    return re.sub(r'\s+', ' ', str(text)).strip()


def _comment_out(raw: str) -> str:
    return '\n'.join('% ' + line for line in raw.split('\n'))


def _mask_comment_lines(text: str) -> str:
    """Blank full-line % comments that sit between entries.

    A line that starts with % inside an open entry is part of a field value
    (BibTeX only treats % as a comment outside entries), so it is kept. Brace
    depth is counted over the lines that are kept, ignoring escaped braces.
    """
    out = []
    depth = 0
    for line in text.split('\n'):
        if depth == 0 and line.lstrip(' \t').startswith('%'):
            out.append(re.sub(r'[^\n]', ' ', line))
            continue
        out.append(line)
        clean = re.sub(r'\\[{}]', '', line)
        depth = max(0, depth + clean.count('{') - clean.count('}'))
    return '\n'.join(out)


def parse_active(text: str) -> List[Dict]:
    """Parse the entries that are not inside full-line % comments.

    The shared parser reads every @ in the text, including entries that an
    earlier repair commented out. Masking comment lines (same length, so offsets
    hold) leaves only live entries. Each result carries the original text in
    ``raw`` and its character span in ``span``.
    """
    masked = _mask_comment_lines(text)
    entries = parse_bibtex(masked)
    position = 0
    for entry in entries:
        start = masked.find(entry['raw'], position)
        if start < 0:
            raise ValueError(f"could not locate entry {entry['key']} in the file")
        end = start + len(entry['raw'])
        entry['span'] = (start, end)
        entry['raw'] = text[start:end]
        position = end
    return entries


def validate_patch(patch: Dict, index: int) -> None:
    if not isinstance(patch, dict):
        raise ValueError(f'patch {index} is not an object')
    key, action = patch.get('key'), patch.get('action')
    if not isinstance(key, str) or not key:
        raise ValueError(f'patch {index} has no key')
    if action not in ACTIONS:
        raise ValueError(f'patch for {key}: action must be one of {", ".join(ACTIONS)}')
    if not _one_line(patch.get('explanation', '')):
        raise ValueError(f'patch for {key}: an explanation is required')
    sources = patch.get('sources', [])
    if not isinstance(sources, list) or any(not isinstance(s, str) or not _URL.fullmatch(s) for s in sources):
        raise ValueError(f'patch for {key}: sources must be https URLs')
    if action == 'fix':
        if not sources:
            raise ValueError(f'patch for {key}: a fix needs at least one https source')
        fields = patch.get('fields')
        if not isinstance(fields, dict) or not fields:
            raise ValueError(f'patch for {key}: a fix needs a fields object')
        for name, value in fields.items():
            if value is not None and not isinstance(value, str):
                raise ValueError(f'patch for {key}: field {name} must be text or null')
    if action == 'duplicate' and not _one_line(patch.get('duplicate_of', '')):
        raise ValueError(f'patch for {key}: duplicate_of is required')


def apply_patches(text: str, patches: List[Dict]) -> Tuple[str, Dict]:
    entries = parse_active(text)
    counts: Dict[str, int] = {}
    for entry in entries:
        counts[entry['key']] = counts.get(entry['key'], 0) + 1

    seen = set()
    for index, patch in enumerate(patches):
        validate_patch(patch, index)
        key = patch['key']
        if key in seen:
            raise ValueError(f'two patches name {key}')
        seen.add(key)
        if counts.get(key, 0) != 1:
            raise ValueError(f'key {key} must appear exactly once in the .bib file (found {counts.get(key, 0)})')
    by_key = {p['key']: p for p in patches}

    spans = [entry['span'] for entry in entries]
    out: List[str] = []
    cursor = 0
    summary = {'fixed': [], 'not_found': [], 'duplicate_noted': [], 'review_noted': [], 'doi_added': []}
    expected_keys: List[str] = []

    for entry, (start, end) in zip(entries, spans):
        out.append(text[cursor:start])
        cursor = end
        patch = by_key.get(entry['key'])
        if patch is None:
            out.append(entry['raw'])
            expected_keys.append(entry['key'])
            continue
        action = patch['action']
        note_lines = [MARK + url for url in sorted(set(patch.get('sources', [])))]
        note_lines.append(MARK + _one_line(patch['explanation']))
        if action == 'not_found':
            header = [MARK + 'NOT FOUND, no matching record was found; check that this reference exists'] + note_lines
            out.append('\n'.join(header) + '\n' + _comment_out(entry['raw']))
            summary['not_found'].append(entry['key'])
        elif action == 'duplicate':
            out.append(MARK + f"DUPLICATE of {_one_line(patch['duplicate_of'])}, the person decides whether to remove it\n"
                       + '\n'.join(note_lines) + '\n' + entry['raw'])
            summary['duplicate_noted'].append(entry['key'])
            expected_keys.append(entry['key'])
        elif action == 'review':
            out.append(MARK + 'REVIEW, the evidence stayed unclear\n' + '\n'.join(note_lines) + '\n' + entry['raw'])
            summary['review_noted'].append(entry['key'])
            expected_keys.append(entry['key'])
        else:
            fields = dict(entry['fields'])
            had_doi = bool(fields.get('doi'))
            for name, value in patch['fields'].items():
                name = name.lower()
                if value is None:
                    fields.pop(name, None)
                else:
                    fields[name] = value
            entry_type = patch.get('entry_type', entry['type'])
            kept_macros = {n: r for n, r in entry['macros'].items()
                           if n not in {k.lower() for k in patch['fields']}}
            rendered = render_entry(entry_type, entry['key'], fields, kept_macros)
            out.append(_comment_out(entry['raw']) + '\n' + '\n'.join(note_lines) + '\n' + rendered)
            summary['fixed'].append(entry['key'])
            expected_keys.append(entry['key'])
            if fields.get('doi') and not had_doi:
                summary['doi_added'].append(entry['key'])
    out.append(text[cursor:])
    result = ''.join(out)

    after = parse_active(result)
    if [e['key'] for e in after] != expected_keys:
        raise ValueError('the repaired file does not hold the expected entries; nothing was written')
    summary['entries_before'] = len(entries)
    summary['entries_after'] = len(after)
    return result, summary


def _write_new(path: str, text: str) -> None:
    with open(path, 'x', encoding='utf-8') as handle:
        handle.write(text)


def _replace_in_place(path: str, text: str) -> str:
    backup = path + '.orig'
    if os.path.exists(backup):
        raise ValueError(f'{backup} already exists; move it aside first')
    with open(path, encoding='utf-8') as handle:
        original = handle.read()
    _write_new(backup, original)
    directory = os.path.dirname(os.path.abspath(path))
    handle_fd, temporary = tempfile.mkstemp(prefix='.bib-repair-', dir=directory)
    try:
        with os.fdopen(handle_fd, 'w', encoding='utf-8') as handle:
            handle.write(text)
        os.replace(temporary, path)
    except BaseException:
        if os.path.exists(temporary):
            os.unlink(temporary)
        raise
    return backup


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description='Repair a .bib file from a patch list; report duplicates')
    sub = parser.add_subparsers(dest='command', required=True)

    dup = sub.add_parser('duplicates', help='report likely duplicates (never edits)')
    dup.add_argument('file')
    dup.add_argument('--json', action='store_true')

    app = sub.add_parser('apply', help='apply a reviewed patch list')
    app.add_argument('file')
    app.add_argument('patches')
    target = app.add_mutually_exclusive_group(required=True)
    target.add_argument('-o', '--output', help='write the repaired file here (a new file)')
    target.add_argument('--in-place', action='store_true',
                        help='keep FILE.orig, then replace FILE atomically')

    args = parser.parse_args(argv)

    with open(args.file, encoding='utf-8') as handle:
        text = handle.read()

    if args.command == 'duplicates':
        groups = find_duplicates(parse_active(text))
        if args.json:
            print(json.dumps(groups, indent=2, ensure_ascii=False))
        elif not groups:
            print('no likely duplicates found')
        else:
            for group in groups:
                detail = ', '.join(str(group[k]) for k in ('keys', 'key', 'doi') if k in group)
                print(f"{group['kind']}: {detail}")
        return 0

    try:
        with open(args.patches, encoding='utf-8') as handle:
            patches = json.load(handle)
        if not isinstance(patches, list):
            raise ValueError('the patch file must hold a JSON list')
        result, summary = apply_patches(text, patches)
        if args.in_place:
            backup = _replace_in_place(args.file, result)
            print(f'original kept as {backup}')
        else:
            _write_new(args.output, result)
            print(f'wrote {args.output}')
    except (ValueError, OSError, json.JSONDecodeError) as error:
        print(f'error: {error}', file=sys.stderr)
        return 1

    print(f"entries before {summary['entries_before']}, after {summary['entries_after']}: "
          f"{len(summary['fixed'])} fixed, {len(summary['not_found'])} commented out as not found, "
          f"{len(summary['duplicate_noted'])} duplicates noted, {len(summary['review_noted'])} marked for review")
    if summary['doi_added']:
        print('DOI added to an entry that had none (confirm each): ' + ', '.join(summary['doi_added']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
