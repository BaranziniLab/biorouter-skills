"""Tests for the 1.2.0 citation scripts. Invented data only; no network.

Run: python3 -I -m unittest scripts/test_citation_restyle_repair.py
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

CITATION_SCRIPTS = (
    Path(__file__).resolve().parents[1]
    / 'citation-library-management/references/citation-management/scripts'
)
sys.path.insert(0, str(CITATION_SCRIPTS))

import bib_export  # noqa: E402
import bib_repair  # noqa: E402
import cite_inventory  # noqa: E402
from _common import parse_bibtex  # noqa: E402

BIB = """% a user comment
@string{jrnl = "Journal of Invented Results"}

@article{smith2024tumor,
  author = {Smith, Jane and Doe, Alex},
  title = {Tumour growth in {AlphaFold} models},
  journal = {Journal of Invented Results},
  year = {2024},
  doi = {10.5555/invented.001}
}

@article{smith2024tumorcopy,
  author = {Smith, Jane and Doe, Alex},
  title = {Tumour growth in AlphaFold models},
  year = {2024},
  doi = {https://doi.org/10.5555/INVENTED.001}
}

@misc{lee2023cells,
  author = {Lee, Kim},
  title = {Cells in motion},
  eprint = {2301.00001},
  howpublished = {arXiv}
}

@article{lee2024cells,
  author = {Lee, Kim},
  title = {Cells in motion},
  journal = {Journal of Invented Results},
  year = {2024}
}

@article{cut2022,
  author = {Roe, Pat and Poe, Sam and others},
  title = {A list cut short},
  year = {2022}
}
"""


def tmp():
    return tempfile.TemporaryDirectory()


class DuplicateTests(unittest.TestCase):
    def test_reports_each_kind_and_never_edits(self):
        groups = bib_repair.find_duplicates(bib_repair.parse_active(BIB))
        kinds = {g['kind'] for g in groups}
        self.assertIn('same_doi', kinds)
        self.assertIn('preprint_and_published', kinds)
        doi = [g for g in groups if g['kind'] == 'same_doi'][0]
        self.assertEqual(doi['keys'], ['smith2024tumor', 'smith2024tumorcopy'])

    def test_percent_line_inside_a_field_does_not_hide_the_entry(self):
        text = (
            "@article{pct1,\n  author = {Lee, A},\n  title = {Rates of growth\n% of cells in motion},\n"
            "  doi = {10.5555/pct.1},\n  year = {2024}\n}\n"
            "@article{pct2,\n  author = {Lee, A},\n  title = {Rates of growth of cells in motion},\n"
            "  doi = {10.5555/pct.1},\n  year = {2024}\n}\n"
            "% @article{old1, title = {commented out}}\n"
        )
        entries = bib_repair.parse_active(text)
        self.assertEqual([e['key'] for e in entries], ['pct1', 'pct2'])
        groups = bib_repair.find_duplicates(entries)
        self.assertTrue(any(g['kind'] == 'same_doi' for g in groups))

    def test_different_first_author_is_not_a_duplicate(self):
        text = (BIB + "@article{x1, author = {Zed, Q}, title = {Cells in motion}, year = {2024}}\n")
        groups = bib_repair.find_duplicates(bib_repair.parse_active(text))
        self.assertFalse(any('x1' in g.get('keys', []) for g in groups))


class ApplyTests(unittest.TestCase):
    def patches(self):
        return [
            {'key': 'smith2024tumor', 'action': 'fix',
             'sources': ['https://doi.org/10.5555/invented.001'],
             'explanation': 'volume and pages added from the registry record',
             'fields': {'volume': '12', 'pages': '100--110'}},
            {'key': 'cut2022', 'action': 'not_found', 'explanation': 'no record in Crossref or PubMed'},
            {'key': 'lee2023cells', 'action': 'duplicate', 'duplicate_of': 'lee2024cells',
             'explanation': 'same title and first author as the published version'},
        ]

    def test_audit_trail_and_untouched_text(self):
        result, summary = bib_repair.apply_patches(BIB, self.patches())
        self.assertIn('% a user comment', result)
        self.assertIn('@string{jrnl', result)
        self.assertIn('% @article{smith2024tumor,', result)
        self.assertIn('% citation-repair: https://doi.org/10.5555/invented.001', result)
        self.assertEqual(summary['entries_before'], 5)
        self.assertEqual(summary['entries_after'], 4)
        keys = [e['key'] for e in bib_repair.parse_active(result)]
        self.assertNotIn('cut2022', keys)
        fixed = [e for e in bib_repair.parse_active(result) if e['key'] == 'smith2024tumor'][0]
        self.assertEqual(fixed['fields']['volume'], '12')
        self.assertEqual(fixed['fields']['pages'], '100--110')
        self.assertIn('AlphaFold', fixed['fields']['title'])
        # untouched entries are byte for byte what they were
        self.assertIn(BIB[BIB.index('@article{lee2024cells'):BIB.index('@article{cut2022')].rstrip(), result)

    def test_second_run_ignores_commented_entries(self):
        first, _ = bib_repair.apply_patches(BIB, self.patches())
        again, summary = bib_repair.apply_patches(first, [
            {'key': 'lee2024cells', 'action': 'review', 'sources': ['https://example.org/record'],
             'explanation': 'volume unclear'}])
        self.assertEqual(summary['entries_before'], 4)
        self.assertEqual(summary['entries_after'], 4)

    def test_injection_through_text_is_neutralised(self):
        patch = [{'key': 'lee2024cells', 'action': 'fix', 'sources': ['https://example.org/r'],
                  'explanation': 'line one\n@article{evil, title={x}}',
                  'fields': {'title': r'\input{secret} } @article{evil2, title={y}}'}}]
        result, _ = bib_repair.apply_patches(BIB, patch)
        keys = [e['key'] for e in bib_repair.parse_active(result)]
        self.assertNotIn('evil', keys)
        self.assertNotIn('evil2', keys)
        self.assertNotIn('\\input{secret}', result.replace('\\textbackslash{}input', ''))

    def test_refusals(self):
        for bad in (
            [{'key': 'nope', 'action': 'review', 'sources': [], 'explanation': 'x'}],
            [{'key': 'lee2024cells', 'action': 'fix', 'sources': [], 'explanation': 'x', 'fields': {'volume': '1'}}],
            [{'key': 'lee2024cells', 'action': 'fix', 'sources': ['http://insecure.example'], 'explanation': 'x',
              'fields': {'volume': '1'}}],
            [{'key': 'lee2024cells', 'action': 'delete', 'explanation': 'x'}],
            [{'key': 'lee2024cells', 'action': 'review', 'explanation': ''}],
        ):
            with self.assertRaises(ValueError):
                bib_repair.apply_patches(BIB, bad)

    def test_doi_added_is_listed(self):
        patch = [{'key': 'lee2024cells', 'action': 'fix', 'sources': ['https://example.org/r'],
                  'explanation': 'doi added', 'fields': {'doi': '10.5555/invented.002'}}]
        _, summary = bib_repair.apply_patches(BIB, patch)
        self.assertEqual(summary['doi_added'], ['lee2024cells'])

    def test_files_never_overwritten(self):
        with tmp() as d:
            bib, patches, out = (os.path.join(d, n) for n in ('r.bib', 'p.json', 'out.bib'))
            Path(bib).write_text(BIB, encoding='utf-8')
            Path(patches).write_text(json.dumps(self.patches()), encoding='utf-8')
            self.assertEqual(bib_repair.main(['apply', bib, patches, '-o', out]), 0)
            self.assertEqual(Path(bib).read_text(encoding='utf-8'), BIB)
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(bib_repair.main(['apply', bib, patches, '-o', out]), 1)
            self.assertEqual(bib_repair.main(['apply', bib, patches, '--in-place']), 0)
            self.assertEqual(Path(bib + '.orig').read_text(encoding='utf-8'), BIB)
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(bib_repair.main(['apply', bib, patches, '--in-place']), 1)
            self.assertEqual(Path(bib).read_text(encoding='utf-8'), Path(out).read_text(encoding='utf-8'))


class ExportTests(unittest.TestCase):
    def test_gate_refuses_cut_author_lists(self):
        entries = parse_bibtex(BIB)
        body, refused = bib_export.export(entries, 'csl-json')
        self.assertEqual([k for k, _ in refused], ['cut2022'])
        items = json.loads(body)
        self.assertNotIn('cut2022', [i['id'] for i in items])

    def test_csl_and_ris_content(self):
        entries = [e for e in parse_bibtex(BIB) if e['key'] == 'smith2024tumor']
        item = json.loads(bib_export.export(entries, 'csl-json')[0])[0]
        self.assertEqual(item['author'][0], {'family': 'Smith', 'given': 'Jane'})
        self.assertEqual(item['title'], 'Tumour growth in AlphaFold models')
        self.assertEqual(item['issued'], {'date-parts': [[2024]]})
        ris = bib_export.export(entries, 'ris')[0]
        self.assertIn('TY  - JOUR', ris)
        self.assertIn('AU  - Smith, Jane', ris)
        self.assertTrue(ris.rstrip().endswith('ER  -'))

    def test_institutional_author_kept_whole(self):
        entries = parse_bibtex('@techreport{who1, author = {{World Health Organization}}, title = {T}, year = {2020}}')
        item = json.loads(bib_export.export(entries, 'csl-json')[0])[0]
        self.assertEqual(item['author'], [{'literal': 'World Health Organization'}])


MD = """---
title: invented
bibliography: refs.bib
---
Growth is known [@smith2024tumor, p. 12; @lee2024cells] and @doe2020 agrees.
Email someone@example.org is not a citation.

```
[@not_a_citation]
```
Again [-@smith2024tumor].
"""
TEX = r"""Known \citep[see][p.~4]{smith2024tumor,lee2024cells} and \citet{doe2020}.
% \cite{commented}
\nocite{ghost}
"""


class InventoryTests(unittest.TestCase):
    def inventory(self, text, name, bib=None):
        with tmp() as d:
            src = os.path.join(d, name)
            Path(src).write_text(text, encoding='utf-8')
            if bib:
                bibpath = os.path.join(d, 'refs.bib')
                Path(bibpath).write_text(bib, encoding='utf-8')
                bib = bibpath
            return cite_inventory.build_inventory([src], 'auto', bib)

    def test_pandoc(self):
        report = self.inventory(MD, 'a.md', BIB)
        self.assertEqual(report['first_appearance_order'], ['smith2024tumor', 'lee2024cells', 'doe2020'])
        self.assertEqual(report['citation_count'], 4)
        first = report['citations'][0]
        self.assertEqual((first['key'], first['locator']), ('smith2024tumor', 'p. 12'))
        self.assertEqual(report['missing_from_bib'], ['doe2020'])
        self.assertIn('lee2023cells', report['uncited_in_bib'])
        self.assertNotIn('not_a_citation', report['first_appearance_order'])

    def test_latex(self):
        report = self.inventory(TEX, 'a.tex')
        self.assertEqual(report['first_appearance_order'], ['smith2024tumor', 'lee2024cells', 'doe2020', 'ghost'])
        self.assertEqual(report['citations'][0]['locator'], 'p.~4')
        self.assertNotIn('commented', report['first_appearance_order'])

    def test_compare_flags_every_kind_of_change(self):
        before = self.inventory(MD, 'a.md')
        changed = MD.replace('p. 12', 'p. 13').replace('Again [-@smith2024tumor].', '')
        after = self.inventory(changed, 'a.md')
        problems = ' | '.join(cite_inventory.compare_inventories(before, after))
        self.assertIn('citation count changed', problems)
        self.assertIn('locators for smith2024tumor changed', problems)
        reordered = self.inventory(MD.replace('[@smith2024tumor, p. 12; @lee2024cells]', '[@lee2024cells; @smith2024tumor, p. 12]'), 'a.md')
        self.assertIn('order of first appearance changed', ' '.join(cite_inventory.compare_inventories(before, reordered)))
        self.assertEqual(cite_inventory.compare_inventories(before, before), [])


class RoundTripTests(unittest.TestCase):
    """A repaired file must stay readable by every other script."""

    def repaired(self):
        patches = [
            {'key': 'smith2024tumor', 'action': 'fix', 'sources': ['https://doi.org/10.5555/invented.001'],
             'explanation': 'volume added', 'fields': {'volume': '12'}},
            {'key': 'cut2022', 'action': 'not_found', 'explanation': 'no record'},
        ]
        return bib_repair.apply_patches(BIB, patches)[0]

    def test_shared_parser_skips_commented_entries(self):
        keys = [e['key'] for e in parse_bibtex(self.repaired())]
        self.assertEqual(keys, ['smith2024tumor', 'smith2024tumorcopy', 'lee2023cells', 'lee2024cells'])

    def test_export_validate_and_inventory_read_the_repaired_file(self):
        import validate_citations
        with tmp() as d:
            bib = os.path.join(d, 'fixed.bib')
            Path(bib).write_text(self.repaired(), encoding='utf-8')
            body, refused = bib_export.export(
                parse_bibtex(self.repaired(), expand=True), 'csl-json')
            self.assertEqual(len(json.loads(body)), 4)
            self.assertEqual(refused, [])
            self.assertEqual(len(validate_citations._parse_bibtex_file(bib)), 4)
            src = os.path.join(d, 'a.md')
            Path(src).write_text('See [@smith2024tumor].', encoding='utf-8')
            report = cite_inventory.build_inventory([src], 'auto', bib)
            self.assertEqual(report['bib_entries'], 4)
            self.assertEqual(report['missing_from_bib'], [])
            self.assertNotIn('cut2022', report['uncited_in_bib'])


MACRO_BIB = """@string{jrnl = "Journal of Invented Results"}

@article{mac2024,
  author = {Mac, Ann},
  title = {Macro valued journal},
  journal = jrnl,
  month = jan,
  year = 2024
}
"""


class MacroTests(unittest.TestCase):
    def test_fix_keeps_macro_fields_and_export_expands_them(self):
        patch = [{'key': 'mac2024', 'action': 'fix', 'sources': ['https://example.org/r'],
                  'explanation': 'volume added', 'fields': {'volume': '3'}}]
        result, _ = bib_repair.apply_patches(MACRO_BIB, patch)
        self.assertRegex(result, r'journal\s*= jrnl,\n')
        self.assertRegex(result, r'month\s*= jan,\n')
        self.assertNotIn('{jrnl}', result)
        fields = bib_repair.parse_active(result)[0]['fields']
        self.assertEqual(fields['volume'], '3')
        item = json.loads(bib_export.export(parse_bibtex(result, expand=True), 'csl-json')[0])[0]
        self.assertEqual(item['container-title'], 'Journal of Invented Results')

    def test_patching_a_macro_field_replaces_it(self):
        patch = [{'key': 'mac2024', 'action': 'fix', 'sources': ['https://example.org/r'],
                  'explanation': 'journal named in full', 'fields': {'journal': 'Other Journal'}}]
        result, _ = bib_repair.apply_patches(MACRO_BIB, patch)
        self.assertIn('{Other Journal}', result)

    def test_expansion_of_concatenation_and_months(self):
        entry = parse_bibtex('@string{a = "Alpha"}\n@misc{k, title = a # {-Beta}, month = mar}', expand=True)[0]
        self.assertEqual(entry['fields']['title'], 'Alpha-Beta')
        self.assertEqual(entry['fields']['month'], 'March')


class WrappedCitationTests(unittest.TestCase):
    def inventory(self, text, name):
        with tmp() as d:
            src = os.path.join(d, name)
            Path(src).write_text(text, encoding='utf-8')
            return cite_inventory.build_inventory([src], 'auto', None)

    def test_pandoc_bracket_wrapped_across_lines_keeps_locators(self):
        report = self.inventory('Known [@a;\n@b, ch. 3] and more.\n', 'a.md')
        self.assertEqual([(c['key'], c['locator'], c['form']) for c in report['citations']],
                         [('a', '', 'bracket'), ('b', 'ch. 3', 'bracket')])
        self.assertEqual(report['citations'][1]['line'], 2)
        self.assertEqual(report['warnings'], [])

    def test_unclosed_pandoc_bracket_is_warned(self):
        report = self.inventory('Known [@a, p. 3 and more.\n\nNext paragraph.\n', 'a.md')
        self.assertEqual(len(report['warnings']), 1)

    def test_latex_wrapped_and_biblatex_macros(self):
        text = ('A \\cite{a,\n b} and \\Cite{c} and \\parencites[see][p.~2]{d}[]{e} '
                'and \\citeyearpar{f}.\n')
        report = self.inventory(text, 'a.tex')
        self.assertEqual(report['first_appearance_order'], ['a', 'b', 'c', 'd', 'e', 'f'])
        by_key = {c['key']: c for c in report['citations']}
        self.assertEqual(by_key['d']['locator'], 'p.~2')
        self.assertEqual(by_key['b']['line'], 1)
        self.assertEqual(report['warnings'], [])

    def test_unreadable_latex_command_is_warned(self):
        report = self.inventory('Bad \\cite{a, b and more.\n', 'a.tex')
        self.assertTrue(report['warnings'])


if __name__ == '__main__':
    unittest.main()
