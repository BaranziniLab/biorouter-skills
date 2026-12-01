import sys
import unittest
from pathlib import Path

CITATION_SCRIPTS = (
    Path(__file__).resolve().parents[1]
    / 'citation-library-management/references/citation-management/scripts'
)
sys.path.insert(0, str(CITATION_SCRIPTS))

from _common import parse_bibtex, render_entry
from format_bibtex import BibTeXFormatter


class CitationIdentifierTests(unittest.TestCase):
    def test_identifier_values_round_trip(self):
        fields = {
            'title': 'Café & Methods',
            'doi': '10.1234/Vol.2(3):abc_def&part%5',
            'url': 'https://example.org/one_two%20three?q=part&view=all#top',
            'isbn': '978-0-306-40615-7',
            'issn': '1234-567X',
        }
        bibtex = render_entry('article', 'example', fields)
        entry, = parse_bibtex(bibtex)
        for name in ('doi', 'url', 'isbn', 'issn'):
            self.assertEqual(entry['fields'][name], fields[name])
        self.assertEqual(BibTeXFormatter().format_entry(entry), bibtex)

    def test_raw_and_rendered_dois_deduplicate_and_keep_suffix(self):
        doi = '10.1234/vol_2:doi:appendix'
        raw, = parse_bibtex('@article{raw, doi = {https://doi.org/' + doi + '}}')
        rendered, = parse_bibtex(render_entry('article', 'rendered', {'doi': doi}))
        formatter = BibTeXFormatter()

        fixed = formatter.fix_common_issues(raw)
        self.assertEqual(fixed['fields']['doi'], doi)
        self.assertEqual(formatter.deduplicate_entries([fixed, rendered]), [fixed])

    def test_unsupported_identifier_values_are_rejected(self):
        for name, value in (
            ('doi', '10.1234/with a space'),
            ('url', 'https://example.org/with a space'),
            ('isbn', '978-0-306-40615'),
            ('issn', '123-4567'),
        ):
            with self.subTest(name=name), self.assertRaises(ValueError):
                render_entry('article', 'example', {name: value})


if __name__ == '__main__':
    unittest.main()
