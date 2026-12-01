#!/usr/bin/env python3
"""Export a .bib file to RIS or CSL JSON, refusing entries whose authors are damaged.

Standard library only. Offline. Reads the .bib file, writes to stdout or to a new
file. It never overwrites an existing file.

  bib_export.py refs.bib --to ris                 > refs.ris
  bib_export.py refs.bib --to csl-json -o refs.json

CSL JSON is what Pandoc's citeproc and Zotero read to render a bibliography in
any CSL style, so this is the bridge for the restyle route in
references/citation-restyle.md.

Author-integrity gate. An export that silently shortens a name list cannot be
undone later, so an entry is refused when its author or editor field:
  - is missing on a work type that needs one (article, book, inproceedings, ...),
  - ends in "others" (a list cut short by hand),
  - holds an empty name, or a literal "et al".
By default one refused entry stops the whole export (exit status 1, nothing
written). With --skip-refused the other entries are exported and the refused
ones are listed on stderr.

Names. "Last, First and Last2, First2" and "First Last" are both read. A name in
a double brace group, such as {World Health Organization}, is kept whole as an
institutional author.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from typing import Dict, List, Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import _TEXT_ESCAPES, parse_bibtex  # noqa: E402

_NEEDS_AUTHOR = {'article', 'book', 'inbook', 'incollection', 'inproceedings', 'conference',
                 'phdthesis', 'mastersthesis', 'techreport', 'unpublished'}
_REVERSE_ESCAPES = sorted(((v, k) for k, v in _TEXT_ESCAPES.items()), key=lambda p: -len(p[0]))

CSL_TYPE = {
    'article': 'article-journal', 'inproceedings': 'paper-conference', 'conference': 'paper-conference',
    'book': 'book', 'inbook': 'chapter', 'incollection': 'chapter', 'phdthesis': 'thesis',
    'mastersthesis': 'thesis', 'techreport': 'report', 'misc': 'document', 'unpublished': 'manuscript',
    'online': 'webpage', 'software': 'software', 'dataset': 'dataset',
}
RIS_TYPE = {
    'article': 'JOUR', 'inproceedings': 'CPAPER', 'conference': 'CPAPER', 'book': 'BOOK',
    'inbook': 'CHAP', 'incollection': 'CHAP', 'phdthesis': 'THES', 'mastersthesis': 'THES',
    'techreport': 'RPRT', 'misc': 'GEN', 'unpublished': 'UNPB', 'online': 'ELEC',
    'software': 'COMP', 'dataset': 'DATA',
}


def plain(text: str) -> str:
    """Turn a stored field value back into readable text."""
    for token, char in _REVERSE_ESCAPES:
        text = text.replace(token, char)
    text = text.replace('{', '').replace('}', '')
    return re.sub(r'\s+', ' ', text).strip()


def _split_names(value: str) -> List[str]:
    names, depth, current, i = [], 0, [], 0
    while i < len(value):
        ch = value[i]
        if ch == '{':
            depth += 1
        elif ch == '}':
            depth -= 1
        if depth == 0 and value[i:i + 5] == ' and ':
            names.append(''.join(current).strip())
            current = []
            i += 5
            continue
        current.append(ch)
        i += 1
    names.append(''.join(current).strip())
    return names


def parse_names(value: str) -> List[Dict[str, str]]:
    people = []
    for raw in _split_names(value):
        if not raw:
            raise ValueError('empty name')
        if raw.startswith('{') and raw.endswith('}') and raw.count('{') == 1:
            people.append({'literal': plain(raw)})
        elif ',' in raw:
            family, _, given = raw.partition(',')
            people.append({'family': plain(family), 'given': plain(given)})
        else:
            words = plain(raw).split(' ')
            people.append({'family': words[-1], 'given': ' '.join(words[:-1])} if len(words) > 1
                          else {'literal': words[0]})
    return people


def author_gate(entry: Dict) -> Optional[str]:
    fields = entry['fields']
    present = False
    for name in ('author', 'editor'):
        value = fields.get(name, '').strip()
        if not value:
            continue
        present = True
        parts = [p.strip().lower() for p in _split_names(value)]
        if any(p in ('others', 'et al', 'et al.') for p in parts):
            return f'{name} list is cut short ("others" or "et al")'
        if any(not p for p in parts):
            return f'{name} list holds an empty name'
    if not present and entry['type'] in _NEEDS_AUTHOR:
        return f"no author or editor on an @{entry['type']}"
    return None


def _year(fields: Dict[str, str]) -> Optional[int]:
    match = re.search(r'\d{4}', fields.get('year', '') or fields.get('date', ''))
    return int(match.group()) if match else None


def to_csl(entry: Dict) -> Dict:
    f = entry['fields']
    item: Dict = {'id': entry['key'], 'type': CSL_TYPE.get(entry['type'], 'document')}
    if entry['type'] == 'misc' and (f.get('eprint') or 'arxiv' in f.get('howpublished', '').lower()):
        item['type'] = 'article'
    if f.get('author'):
        item['author'] = parse_names(f['author'])
    if f.get('editor'):
        item['editor'] = parse_names(f['editor'])
    if f.get('title'):
        item['title'] = plain(f['title'])
    container = f.get('journal') or f.get('booktitle')
    if container:
        item['container-title'] = plain(container)
    year = _year(f)
    if year:
        item['issued'] = {'date-parts': [[year]]}
    for src, dst in (('volume', 'volume'), ('number', 'issue'), ('publisher', 'publisher'),
                     ('doi', 'DOI'), ('url', 'URL'), ('isbn', 'ISBN'), ('issn', 'ISSN'),
                     ('edition', 'edition')):
        if f.get(src):
            item[dst] = plain(f[src]) if src not in ('doi', 'url') else f[src]
    if f.get('pages'):
        item['page'] = re.sub(r'-{2,3}|–|—', '–', plain(f['pages']))
    if f.get('eprint'):
        item['number'] = plain(f['eprint'])
    return item


def to_ris(entry: Dict) -> str:
    f = entry['fields']
    lines = [f"TY  - {RIS_TYPE.get(entry['type'], 'GEN')}"]
    if entry['type'] == 'misc' and (f.get('eprint') or 'arxiv' in f.get('howpublished', '').lower()):
        lines[0] = 'TY  - PPR'

    def add(tag: str, value: Optional[str]) -> None:
        if value:
            one_line = re.sub(r'\s+', ' ', value).strip()
            lines.append(f'{tag}  - {one_line}')

    for person in parse_names(f['author']) if f.get('author') else []:
        add('AU', person.get('literal') or f"{person['family']}, {person['given']}".rstrip(', '))
    for person in parse_names(f['editor']) if f.get('editor') else []:
        add('ED', person.get('literal') or f"{person['family']}, {person['given']}".rstrip(', '))
    add('TI', plain(f.get('title', '')))
    add('T2', plain(f.get('journal') or f.get('booktitle') or ''))
    year = _year(f)
    add('PY', str(year) if year else None)
    add('VL', plain(f.get('volume', '')))
    add('IS', plain(f.get('number', '')))
    pages = plain(f.get('pages', ''))
    if pages:
        start, _, end = re.sub(r'-{2,3}|–|—', '-', pages).partition('-')
        add('SP', start.strip())
        add('EP', end.strip())
    add('PB', plain(f.get('publisher', '')))
    add('DO', f.get('doi'))
    add('UR', f.get('url'))
    add('SN', f.get('issn') or f.get('isbn'))
    add('ID', entry['key'])
    lines.append('ER  - ')
    return '\n'.join(lines)


def export(entries: List[Dict], target: str) -> Tuple[str, List[Tuple[str, str]]]:
    refused: List[Tuple[str, str]] = []
    kept = []
    for entry in entries:
        reason = author_gate(entry)
        if reason:
            refused.append((entry['key'], reason))
        else:
            kept.append(entry)
    if target == 'csl-json':
        body = json.dumps([to_csl(e) for e in kept], indent=2, ensure_ascii=False) + '\n'
    else:
        body = '\n\n'.join(to_ris(e) for e in kept) + ('\n' if kept else '')
    return body, refused


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description='Export BibTeX to RIS or CSL JSON')
    parser.add_argument('file')
    parser.add_argument('--to', choices=['ris', 'csl-json'], required=True)
    parser.add_argument('-o', '--output', help='write here (a new file; never overwrites)')
    parser.add_argument('--skip-refused', action='store_true',
                        help='export the entries that pass the author gate and list the rest')
    args = parser.parse_args(argv)

    with open(args.file, encoding='utf-8') as handle:
        entries = parse_bibtex(handle.read(), expand=True)
    try:
        body, refused = export(entries, args.to)
    except ValueError as error:
        print(f'error: {error}', file=sys.stderr)
        return 1
    for key, reason in refused:
        print(f'refused {key}: {reason}', file=sys.stderr)
    if refused and not args.skip_refused:
        print('nothing written; fix the entries above or pass --skip-refused', file=sys.stderr)
        return 1
    if args.output:
        if os.path.exists(args.output):
            print(f'error: {args.output} exists; choose a new path', file=sys.stderr)
            return 1
        with open(args.output, 'x', encoding='utf-8') as handle:
            handle.write(body)
    else:
        sys.stdout.write(body)
    print(f'{len(entries) - len(refused)} exported, {len(refused)} refused', file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
