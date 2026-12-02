"""Tests for the fail-closed pharmacogenomics helpers. Invented genotypes only; no network.

Made by the Baranzini Lab (Wanjun Gu, UCSF). Apache-2.0.

Run: python3 -I test_pgx_fail_closed.py   (from this folder or by absolute path)
"""
import importlib.util
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('pharmgkb_query', os.path.join(HERE, 'pharmgkb_query.py'))
pq = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pq)


def indeterminate(result):
    return result['status'] == 'indeterminate' and result['phenotype'] == 'Indeterminate'


class DPYD(unittest.TestCase):
    def test_not_stated_is_indeterminate(self):
        self.assertTrue(indeterminate(pq.dpyd_activity([], [])))

    def test_reference_is_normal_only_when_called(self):
        r = pq.dpyd_activity([], [], all_table_variants_called=True)
        self.assertEqual(r['gene_activity_score'], 2.0)

    def test_het_2a_is_not_zero(self):
        r = pq.dpyd_activity(['c.1905+1G>A'], [], all_table_variants_called=True)
        self.assertEqual(r['gene_activity_score'], 1.0)
        self.assertEqual(r['phenotype'], 'Intermediate Metabolizer')

    def test_hom_2a_is_poor(self):
        r = pq.dpyd_activity(['c.1905+1G>A'], ['c.1905+1G>A'], all_table_variants_called=True)
        self.assertEqual(r['gene_activity_score'], 0.0)
        self.assertEqual(r['phenotype'], 'Poor Metabolizer')

    def test_phase_changes_the_score(self):
        cis = pq.dpyd_activity(['c.1905+1G>A', 'c.2846A>T'], [], all_table_variants_called=True)
        trans = pq.dpyd_activity(['c.1905+1G>A'], ['c.2846A>T'], all_table_variants_called=True)
        self.assertEqual((cis['gene_activity_score'], trans['gene_activity_score']), (1.0, 0.5))

    def test_unknown_variant_and_bad_shape(self):
        self.assertTrue(indeterminate(pq.dpyd_activity(['c.1A>G'], [], True)))
        self.assertTrue(indeterminate(pq.dpyd_activity('c.1905+1G>A', [], True)))

    def test_no_dose_in_output(self):
        text = str(pq.dpyd_activity([], [], True)).lower()
        for word in ('avoid', 'full dose', '50%'):
            self.assertNotIn(word, text)


class CYP2C19(unittest.TestCase):
    def test_pairs(self):
        want = {'*1/*1': 'Normal', '*1/*17': 'Rapid', '*17/*17': 'Ultrarapid',
                '*2/*17': 'Intermediate', '*1/*2': 'Intermediate', '*2/*3': 'Poor'}
        for dip, name in want.items():
            self.assertEqual(pq.cyp2c19_phenotype(dip)['phenotype'], name + ' Metabolizer', dip)

    def test_unknown_or_malformed(self):
        for bad in ('*1/*99', '*1', '', '*1/*1/*2', '*1/', '*22/*1', None):
            self.assertTrue(indeterminate(pq.cyp2c19_phenotype(bad)), bad)


class CYP2D6(unittest.TestCase):
    def test_known(self):
        self.assertEqual(pq.cyp2d6_phenotype('*4/*4')['phenotype'], 'Poor Metabolizer')
        r = pq.cyp2d6_phenotype('*4xN/*10')
        self.assertEqual((r['activity_score'], r['phenotype']), (0.25, 'Intermediate Metabolizer'))
        self.assertEqual(pq.cyp2d6_phenotype('*1x3/*1')['phenotype'], 'Ultrarapid Metabolizer')

    def test_never_defaults_to_normal(self):
        for bad in ('*1xN/*4', '*1x1/*4', '*1/*99', '*1', '*14/*1', 'foo/bar', '*1x0/*4', '*1/*4x'):
            self.assertTrue(indeterminate(pq.cyp2d6_phenotype(bad)), bad)


class CYP2C9(unittest.TestCase):
    def test_known_and_unknown(self):
        self.assertEqual(pq.cyp2c9_phenotype('*1/*3')['phenotype'], 'Intermediate Metabolizer')
        self.assertTrue(indeterminate(pq.cyp2c9_phenotype('*1/*40')))


class HLA(unittest.TestCase):
    def test_unlisted_and_underspecified_are_not_safe(self):
        r = pq.hla_pgx_screen(['HLA-B*57:01', 'HLA-A*02:01', 'HLA-B*57'])
        self.assertEqual([m['allele'] for m in r['matches']], ['HLA-B*57:01'])
        self.assertEqual([n['allele'] for n in r['not_screened']], ['HLA-B*57'])
        self.assertIn('not shown to be safe', r['note'])


if __name__ == '__main__':
    unittest.main()
