"""Regression tests for the J-F08 fixes: exponent validation, gnomAD absence, GEO series matrix."""
import ast
import gzip
import re
import sys
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UNITS = ROOT / 'physical-science-computing/references/uncertainty-and-units/scripts'
GNOMAD = ROOT / 'bio-skills/clinical-databases/gnomad-frequencies'
GEO = ROOT / 'bio-skills/database-access/geo-data/SKILL.md'
sys.path.insert(0, str(UNITS))

import _common  # noqa: E402


def functions_from_markdown(path, names, extra=''):
    """Compile the named top-level functions out of the fenced python blocks of a SKILL.md."""
    text = Path(path).read_text()
    namespace = {}
    exec(extra, namespace)
    for block in re.findall(r'```python\n(.*?)```', text, re.S):
        try:
            tree = ast.parse(block)
        except SyntaxError:
            continue
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name in names:
                exec(compile(ast.Module([node], []), str(path), 'exec'), namespace)
    missing = set(names) - set(namespace)
    assert not missing, missing
    return namespace


def run_with_timeout(fn, seconds=5):
    box = {}

    def target():
        try:
            box['value'] = fn()
        except Exception as exc:  # noqa: BLE001
            box['error'] = exc

    t = threading.Thread(target=target, daemon=True)
    t.start()
    t.join(seconds)
    if t.is_alive():
        raise AssertionError('call did not finish: possible hang')
    if 'error' in box:
        raise box['error']
    return box['value']


class ExponentTests(unittest.TestCase):
    def test_accepted(self):
        for text in ('x**2', 'x**-2', 'x**+2', 'x**-(2)', 'x**64', 'x**-64', 'x**2.5',
                     'sqrt(a**2+b**2)', 'x**2 * y**-3 + z**0.5'):
            with self.subTest(text=text):
                run_with_timeout(lambda: _common.parse_expression(text))

    def test_rejected(self):
        for text in ('x**65', 'x**-65', 'x**y', 'x**(y+1)', '2**x', 'x**2**3',
                     'x**y**z', '(x**2)**2', '(a**2+b**2)**0.5', 'x**--2'):
            with self.subTest(text=text):
                with self.assertRaises(_common.CliError):
                    run_with_timeout(lambda: _common.parse_expression(text))

    def test_both_callers_use_the_parser(self):
        for name in ('propagate_uncertainty.py', 'check_plausibility.py'):
            source = (UNITS / name).read_text()
            self.assertIn('_common.parse_expression(', source, name)


class GnomadTests(unittest.TestCase):
    def namespaces(self):
        skill = functions_from_markdown(GNOMAD / 'SKILL.md', {'grpmax_faf95', 'apply_bs1_ba1'})
        example = {}
        text = (GNOMAD / 'examples/gnomad_query.py').read_text()
        tree = ast.parse(text)
        keep = [n for n in tree.body if isinstance(n, ast.FunctionDef)
                and n.name in ('grpmax_faf95', 'apply_acmg_freq_codes')]
        exec(compile(ast.Module(keep, []), 'gnomad_query.py', 'exec'), example)
        return skill, example

    def test_three_cases(self):
        present = {'exome': {'faf95': {'popmax': 0.001, 'popmax_population': 'nfe'}, 'filters': []}}
        no_value = {'exome': {'faf95': {'popmax': None}}, 'genome': None}
        for ns in self.namespaces():
            g = ns['grpmax_faf95']
            self.assertEqual(g(None)['source'], 'absent')
            self.assertIsNone(g(None)['faf95'])
            self.assertEqual(g(no_value)['source'], 'no_faf95')
            self.assertIsNone(g(no_value)['faf95'])
            self.assertEqual(g(present)['faf95'], 0.001)
            self.assertEqual(g(present)['source'], 'exome')

    def test_pm2_only_for_true_absence(self):
        skill, example = self.namespaces()
        self.assertEqual(skill['apply_bs1_ba1'](None, 0.001, source='absent'), 'PM2_Supporting')
        self.assertIsNone(skill['apply_bs1_ba1'](None, 0.001, source='no_faf95'))
        self.assertEqual(example['apply_acmg_freq_codes'](None, 0.001, source='absent'), 'PM2_Supporting')
        self.assertIsNone(example['apply_acmg_freq_codes'](None, 0.001, source='no_faf95'))
        self.assertEqual(example['apply_acmg_freq_codes'](0.06, 0.001), 'BA1')


class GeoTests(unittest.TestCase):
    def setUp(self):
        try:
            import pandas
        except ImportError:
            self.skipTest('pandas not installed')
        self.ns = functions_from_markdown(
            GEO, {'check_gse', 'series_directory', 'parse_series_matrix'},
            extra='import gzip, re\nimport pandas as pd\nGSE_PATTERN = re.compile(r"GSE[0-9]+")')

    def test_parse_keeps_every_row(self):
        content = (
            '!Series_title\t"Invented series"\n'
            '!Sample_characteristics_ch1\t"tissue: liver"\t"tissue: liver"\n'
            '!Sample_characteristics_ch1\t"age: 5"\t"age: 9"\n'
            '!Sample_characteristics_ch1\t"treatment: none"\t"treatment: drug"\n'
            '!series_matrix_table_begin\n'
            'ID_REF\tGSM1\tGSM2\n'
            'g1\t1.0\t2.0\n'
            '!series_matrix_table_end\n')
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'm.txt.gz'
            with gzip.open(path, 'wt') as f:
                f.write(content)
            meta, expr = self.ns['parse_series_matrix'](str(path))
        rows = meta['!Sample_characteristics_ch1']
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[1], ['age: 5', 'age: 9'])
        self.assertEqual(expr.shape, (1, 2))

    def test_accession_validation(self):
        check = self.ns['check_gse']
        self.assertEqual(check('GSE123456'), 'GSE123456')
        for bad in ('../x', 'GSE12; rm', 'gse1', '', None):
            with self.assertRaises(ValueError):
                check(bad)
        self.assertEqual(self.ns['series_directory']('GSE123456'), 'GSE123nnn')


if __name__ == '__main__':
    unittest.main()
