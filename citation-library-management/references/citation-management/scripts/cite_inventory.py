#!/usr/bin/env python3
"""List the citations in a manuscript source and check them against a .bib file.

Standard library only. Offline. Reads files, never edits them.

Two subcommands:

  inventory SOURCE [SOURCE ...] [--bib refs.bib] [-o report.json]
      Finds every citation in Pandoc Markdown or LaTeX sources, with its line,
      key and locator, and the first-appearance order of the cited works. With
      --bib it also reports keys that are cited but missing from the .bib file
      and entries that are in the .bib file but never cited (the two-way
      check). Exit status 1 when a cited key is missing.

  compare BEFORE.json AFTER.json
      Compares two inventories and reports every difference that a restyle or
      an edit should not cause: a different set of cited works, a different
      number of citations, a lost or changed locator, and a changed order of
      first appearance (which renumbers a numbered style). Exit status 1 when
      anything differs.

Citation forms read:
  Pandoc   [@key], [see @a, p. 33; @b], [-@key], and narrative @key. A bracket
           may wrap across lines, but not across a blank line.
  LaTeX    \\cite, \\citep, \\citet, \\citeauthor, \\citeyear, \\citeyearpar,
           \\parencite, \\textcite, \\autocite, \\footcite, \\nocite and the
           capitalised forms (\\Cite, \\Parencite), plus the plural biblatex
           macros (\\parencites[pre][post]{a}[pre][post]{b}, \\cites, \\textcites,
           \\autocites, \\footcites). Optional arguments and key lists may wrap
           across lines.

Limits: a citation macro that is not in these lists (a custom \\newcommand, a
journal class's own) is not read, and is not warned about, because it cannot be
told from other text. The report's "warnings" list and stderr do name every
listed citation command or "[@" bracket that was found but could not be read
(for example an unclosed brace), so those are flagged rather than silent.

Code fences and YAML front matter in Markdown, and % comment lines in LaTeX, are
skipped. The output is data about the manuscript: it holds keys and locators,
not manuscript prose.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from typing import Dict, List, Optional

_BASE_MACROS = (
    'cite', 'citep', 'citet', 'citealp', 'citealt', 'citeauthor', 'citeyear',
    'citeyearpar', 'citetitle', 'citenum', 'parencite', 'textcite', 'autocite',
    'footcite', 'smartcite', 'supercite', 'nocite',
)
# biblatex also has a capitalised form of most of these (\Cite, \Parencite).
LATEX_MACROS = _BASE_MACROS + tuple(m.capitalize() for m in _BASE_MACROS if m != 'nocite')
# The plural macros take several [pre][post]{keys} groups in a row.
PLURAL_MACROS = ('cites', 'parencites', 'textcites', 'autocites', 'footcites',
                 'smartcites', 'supercites')
PLURAL_MACROS = PLURAL_MACROS + tuple(m.capitalize() for m in PLURAL_MACROS)
_GROUP = r'((?:\s*\[[^\]]*\]){0,2})\s*\{([^{}]*)\}'
_LATEX = re.compile(r'\\(' + '|'.join(LATEX_MACROS) + r')\*?' + _GROUP)
_LATEX_PLURAL = re.compile(r'\\(' + '|'.join(PLURAL_MACROS) + r')\*?((?:' + _GROUP + r')+)')
_LATEX_ANY = re.compile(r'\\(?:' + '|'.join(LATEX_MACROS + PLURAL_MACROS) + r')\*?(?![A-Za-z])')
# A Pandoc key starts with a letter, digit or underscore and may hold single
# internal punctuation marks.
_PANDOC_KEY = re.compile(r'(?<![\w\\])(-?)@([A-Za-z0-9_](?:[A-Za-z0-9_]|[:.#$%&+?<>~/-](?=[A-Za-z0-9_]))*)')
# A bracket may wrap across lines but never across a blank line (a paragraph).
_BRACKET = re.compile(r'\[((?:(?!\n[ \t]*\n)[^\[\]])*@(?:(?!\n[ \t]*\n)[^\[\]])*)\]')
_BRACKET_OPEN = re.compile(r'\[[^\[\]\n]*?(?<![\w\\])-?@[A-Za-z0-9_]')
_FENCE = re.compile(r'^\s*(```|~~~)')
_FRONT_MATTER_FENCE = re.compile(r'^---\s*$')


def _kind_of(path: str, text: str, requested: str) -> str:
    if requested != 'auto':
        return requested
    if path.lower().endswith(('.tex', '.ltx', '.latex')):
        return 'latex'
    if _LATEX_ANY.search(text):
        return 'latex'
    return 'pandoc'


def _strip_tex_comment(line: str) -> str:
    out = []
    escaped = False
    for ch in line:
        if ch == '%' and not escaped:
            break
        escaped = (ch == '\\') and not escaped
        out.append(ch)
    return ''.join(out)


def _line_of(text: str, offset: int) -> int:
    return text.count('\n', 0, offset) + 1


def _normal(text: str) -> str:
    return re.sub(r'\s+', ' ', text).strip()


def _latex_citations(lines: List[str], source: str, warnings: List[str]) -> List[Dict]:
    """Read LaTeX citations over the whole text, so a command may wrap lines."""
    text = '\n'.join(_strip_tex_comment(raw) for raw in lines)
    found: List[Dict] = []
    covered = []

    def add(macro: str, options: str, keys: str, offset: int) -> None:
        bracketed = re.findall(r'\[([^\]]*)\]', options)
        # With two optional arguments the second is the post-note, the
        # locator. With one, it is the post-note as well (natbib, biblatex).
        locator = _normal(bracketed[-1]) if bracketed else ''
        for key in (k.strip() for k in keys.split(',')):
            if key:
                found.append({'source': source, 'line': _line_of(text, offset), 'key': key,
                              'locator': locator, 'form': macro, '_at': offset})

    for match in _LATEX_PLURAL.finditer(text):
        covered.append((match.start(), match.end()))
        for group in re.finditer(_GROUP, match.group(2)):
            add(match.group(1), group.group(1), group.group(2), match.start())
    for match in _LATEX.finditer(text):
        if any(start <= match.start() < end for start, end in covered):
            continue
        covered.append((match.start(), match.end()))
        add(match.group(1), match.group(2), match.group(3), match.start())
    for match in _LATEX_ANY.finditer(text):
        if not any(start <= match.start() < end for start, end in covered):
            warnings.append(f'{source}: line {_line_of(text, match.start())}: a citation command '
                            f'({match.group().strip()}) was not read; check it for an unclosed brace')
    found.sort(key=lambda c: c.pop('_at'))
    return found


def _pandoc_citations(lines: List[str], source: str, warnings: List[str]) -> List[Dict]:
    """Read Pandoc citations over the text with code and front matter blanked."""
    kept: List[str] = []
    in_fence = False
    in_front = False
    for number, line in enumerate(lines, 1):
        blank = False
        if number == 1 and _FRONT_MATTER_FENCE.match(line):
            in_front, blank = True, True
        elif in_front:
            blank = True
            if _FRONT_MATTER_FENCE.match(line) or line.strip() == '...':
                in_front = False
        elif _FENCE.match(line):
            in_fence, blank = not in_fence, True
        elif in_fence:
            blank = True
        kept.append('' if blank else line)
    text = '\n'.join(kept)

    found: List[Dict] = []
    taken = []
    for group in _BRACKET.finditer(text):
        taken.append((group.start(), group.end()))
        body, base = group.group(1), group.start(1)
        offset = 0
        for part in body.split(';'):
            match = _PANDOC_KEY.search(part)
            if match:
                key = match.group(2).rstrip('.:;,')
                locator = _normal(part[match.end():].lstrip(' ,\n'))
                found.append({'source': source, 'line': _line_of(text, base + offset + match.start()),
                              'key': key, 'locator': locator, 'form': 'bracket',
                              '_at': base + offset + match.start()})
            offset += len(part) + 1
    for match in _PANDOC_KEY.finditer(text):
        if any(start <= match.start() < end for start, end in taken):
            continue
        key = match.group(2).rstrip('.:;,')
        if key:
            found.append({'source': source, 'line': _line_of(text, match.start()), 'key': key,
                          'locator': '', 'form': 'narrative', '_at': match.start()})
    for match in _BRACKET_OPEN.finditer(text):
        if not any(start <= match.start() < end for start, end in taken):
            warnings.append(f'{source}: line {_line_of(text, match.start())}: a "[@" citation bracket '
                            'is not closed, so its keys were read as narrative citations without locators')
    found.sort(key=lambda c: c.pop('_at'))
    return found


def bib_keys(path: str) -> List[str]:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from _common import parse_bibtex  # noqa: E402

    with open(path, encoding='utf-8') as handle:
        return [entry['key'] for entry in parse_bibtex(handle.read())]


def build_inventory(paths: List[str], requested: str = 'auto',
                    bib: Optional[str] = None) -> Dict:
    citations: List[Dict] = []
    warnings: List[str] = []
    for path in paths:
        with open(path, encoding='utf-8') as handle:
            text = handle.read()
        lines = text.splitlines()
        kind = _kind_of(path, text, requested)
        name = os.path.basename(path)
        found = (_latex_citations(lines, name, warnings) if kind == 'latex'
                 else _pandoc_citations(lines, name, warnings))
        citations.extend(found)

    wildcard = any(c['key'] == '*' for c in citations)
    cited = [c for c in citations if c['key'] != '*']
    order: List[str] = []
    for citation in cited:
        if citation['key'] not in order:
            order.append(citation['key'])

    report: Dict = {
        'citations': cited,
        'citation_count': len(cited),
        'cited_works': len(order),
        'first_appearance_order': order,
        'nocite_all': wildcard,
        'warnings': warnings,
    }
    if bib:
        keys = bib_keys(bib)
        counts: Dict[str, int] = {}
        for key in keys:
            counts[key] = counts.get(key, 0) + 1
        have = set(keys)
        report['bib_entries'] = len(keys)
        report['duplicate_bib_keys'] = sorted(k for k, n in counts.items() if n > 1)
        report['missing_from_bib'] = [k for k in order if k not in have]
        report['uncited_in_bib'] = [] if wildcard else [k for k in dict.fromkeys(keys) if k not in set(order)]
    return report


def compare_inventories(before: Dict, after: Dict) -> List[str]:
    problems: List[str] = []
    b_order, a_order = before['first_appearance_order'], after['first_appearance_order']
    removed = [k for k in b_order if k not in a_order]
    added = [k for k in a_order if k not in b_order]
    if removed:
        problems.append('works no longer cited: ' + ', '.join(removed))
    if added:
        problems.append('works newly cited: ' + ', '.join(added))
    if before['citation_count'] != after['citation_count']:
        problems.append(f"citation count changed from {before['citation_count']} to {after['citation_count']}")

    def by_key(report: Dict) -> Dict[str, List[str]]:
        table: Dict[str, List[str]] = {}
        for citation in report['citations']:
            table.setdefault(citation['key'], []).append(citation['locator'])
        return table

    b_loc, a_loc = by_key(before), by_key(after)
    for key in b_order:
        if key in a_loc and b_loc[key] != a_loc[key]:
            problems.append(f'locators for {key} changed from {b_loc[key]} to {a_loc[key]}')
    common_before = [k for k in b_order if k in a_order]
    common_after = [k for k in a_order if k in b_order]
    if common_before != common_after:
        problems.append('order of first appearance changed, so a numbered style would renumber: '
                        + ' '.join(common_before) + ' -> ' + ' '.join(common_after))
    return problems


def _write(report: Dict, destination: Optional[str]) -> None:
    text = json.dumps(report, indent=2, ensure_ascii=False) + '\n'
    if not destination:
        sys.stdout.write(text)
        return
    if os.path.exists(destination):
        raise SystemExit(f'refusing to overwrite {destination}; choose a new path')
    with open(destination, 'x', encoding='utf-8') as handle:
        handle.write(text)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description='Inventory and compare manuscript citations')
    sub = parser.add_subparsers(dest='command', required=True)

    inv = sub.add_parser('inventory', help='list citations and run the two-way check')
    inv.add_argument('sources', nargs='+', help='Markdown or LaTeX files')
    inv.add_argument('--bib', help='BibTeX file for the two-way check')
    inv.add_argument('--format', choices=['auto', 'pandoc', 'latex'], default='auto')
    inv.add_argument('-o', '--output', help='write the JSON report here (a new file; never overwrites)')

    cmp_ = sub.add_parser('compare', help='compare two inventory reports')
    cmp_.add_argument('before')
    cmp_.add_argument('after')

    args = parser.parse_args(argv)

    if args.command == 'inventory':
        report = build_inventory(args.sources, args.format, args.bib)
        _write(report, args.output)
        summary = (f"{report['citation_count']} citations of {report['cited_works']} works")
        if args.bib:
            summary += (f"; {len(report['missing_from_bib'])} missing from the .bib, "
                        f"{len(report['uncited_in_bib'])} uncited in it")
        print(summary, file=sys.stderr)
        for warning in report['warnings']:
            print('warning: ' + warning, file=sys.stderr)
        return 1 if args.bib and report['missing_from_bib'] else 0

    with open(args.before, encoding='utf-8') as handle:
        before = json.load(handle)
    with open(args.after, encoding='utf-8') as handle:
        after = json.load(handle)
    problems = compare_inventories(before, after)
    for problem in problems:
        print(problem)
    if not problems:
        print('no differences in cited works, citation count, locators or order')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
