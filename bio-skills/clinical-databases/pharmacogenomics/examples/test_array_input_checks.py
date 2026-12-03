"""Tests for array_input_checks.py. Invented genotypes and positions only; no network, no files.

Made by the Baranzini Lab (Wanjun Gu, UCSF). Apache-2.0.

Run: python3 -B -I test_array_input_checks.py   (from this folder or by absolute path)
"""
import importlib.util
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('array_input_checks', os.path.join(HERE, 'array_input_checks.py'))
aic = importlib.util.module_from_spec(spec)
spec.loader.exec_module(aic)

HDR = '#rsid\tchromosome\tposition\tgenotype'


def f23(*rows):
    return [HDR] + ['\t'.join(str(c) for c in r) for r in rows]


# Invented SNP table: rsIDs below are made up and carry no real position or allele meaning.
PANEL = {'rsQ1': ('G', 'A'), 'rsQ2': ('C', 'T'), 'rsQ3': ('A', 'T')}


class Calls(unittest.TestCase):
    def test_complete_call(self):
        self.assertEqual(aic.normalise_call('ga'), (('A', 'G'), None))

    def test_missing_forms(self):
        for raw in ('--', '00', '0', '', None, '.', 'NN', '0 0'):
            self.assertEqual(aic.normalise_call(raw), (None, 'no-call'), raw)

    def test_partial_call_is_missing(self):
        self.assertEqual(aic.normalise_call('A-'), (None, 'partial-call'))
        self.assertEqual(aic.normalise_call('A0'), (None, 'partial-call'))

    def test_single_letter_only_off_autosomes(self):
        self.assertEqual(aic.normalise_call('A', chrom='10'), (None, 'partial-call'))
        self.assertEqual(aic.normalise_call('A', chrom='X'), (('A',), None))
        self.assertEqual(aic.normalise_call('A', chrom='chrMT'), (('A',), None))
        self.assertEqual(aic.normalise_call('A', chrom='chr10'), (None, 'partial-call'))

    def test_indel_codes_are_not_alleles(self):
        for raw in ('DD', 'II', 'DI', 'D'):
            self.assertEqual(aic.normalise_call(raw, chrom='X')[0], None, raw)

    def test_long_call(self):
        self.assertEqual(aic.normalise_call('AGT'), (None, 'unexpected-length'))


class Build(unittest.TestCase):
    def test_grch38(self):
        recs = aic.parse_lines(f23(('rs4244285', 10, 94781859, 'GG')), '23andme')
        self.assertEqual(aic.detect_build(recs), 'GRCh38')

    def test_grch37(self):
        recs = aic.parse_lines(f23(('rs4244285', 10, 96541616, 'GG'), ('rs1801133', 1, 11856378, 'GA')), '23andme')
        self.assertEqual(aic.detect_build(recs), 'GRCh37')

    def test_neither_is_unknown(self):
        recs = aic.parse_lines(f23(('rs4244285', 10, 12345, 'GG')), '23andme')
        self.assertEqual(aic.detect_build(recs), 'unknown_build')

    def test_tie_is_unknown(self):
        recs = aic.parse_lines(f23(('rs4244285', 10, 94781859, 'GG'), ('rs1801133', 1, 11856378, 'GA')), '23andme')
        self.assertEqual(aic.detect_build(recs), 'unknown_build')

    def test_wrong_chromosome_is_not_a_match(self):
        recs = aic.parse_lines(f23(('rs4244285', 'chr11', 94781859, 'GG')), '23andme')
        self.assertEqual(aic.detect_build(recs), 'unknown_build')

    def test_no_positions_means_not_asserted(self):
        recs = aic.parse_lines(f23(('rs4244285', 10, 0, 'GG')), '23andme')
        self.assertIsNone(aic.detect_build(recs))
        recs = aic.parse_lines(f23(('rsQ1', 1, 5, 'GG')), '23andme')
        self.assertIsNone(aic.detect_build(recs))


class Parsing(unittest.TestCase):
    def test_unknown_format_is_refused(self):
        with self.assertRaises(ValueError):
            aic.parse_lines(['x'], 'spreadsheet')

    def test_vendor_ids_are_not_rsids(self):
        recs = aic.parse_lines(f23(('i7001234', 1, 5, 'AA'), ('rsQ1', 1, 5, 'GA')), '23andme')
        self.assertEqual(list(recs), ['rsQ1'])

    def test_ancestry_layout(self):
        lines = ['#c', 'rsid\tchromosome\tposition\tallele1\tallele2', 'rsQ1\t1\t5\tG\tA', 'rsQ2\t1\t6\t0\t0']
        recs = aic.parse_lines(lines, 'ancestry')
        self.assertEqual(aic.snp_status(recs['rsQ1'], 'G', 'A')['status'], 'called')
        self.assertEqual(aic.snp_status(recs['rsQ2'], 'C', 'T')['reason'], 'no-call')

    def test_myheritage_layout(self):
        lines = ['#c', 'RSID,CHROMOSOME,POSITION,RESULT', 'rsQ1,1,5,GA', 'rsQ2,1,6,--']
        recs = aic.parse_lines(lines, 'myheritage')
        self.assertEqual(aic.snp_status(recs['rsQ1'], 'G', 'A')['status'], 'called')
        self.assertEqual(aic.snp_status(recs['rsQ2'], 'C', 'T')['status'], 'indeterminate')


class Status(unittest.TestCase):
    def recs(self, *rows):
        return aic.parse_lines(f23(*rows), '23andme')

    def test_absent_is_not_tested_not_reference(self):
        self.assertEqual(aic.snp_status(None, 'G', 'A')['status'], 'not_tested')

    def test_conflicting_duplicate_rows(self):
        r = self.recs(('rsQ1', 1, 5, 'GG'), ('rsQ1', 1, 5, 'GA'))
        self.assertEqual(aic.snp_status(r['rsQ1'], 'G', 'A')['reason'], 'conflicting rows for the same rsID')

    def test_agreeing_duplicate_rows_are_fine(self):
        r = self.recs(('rsQ1', 1, 5, 'GA'), ('rsQ1', 1, 5, 'AG'))
        self.assertEqual(aic.snp_status(r['rsQ1'], 'G', 'A')['status'], 'called')

    def test_allele_outside_table(self):
        r = self.recs(('rsQ1', 1, 5, 'CT'))
        self.assertTrue(aic.snp_status(r['rsQ1'], 'G', 'A')['reason'].startswith('allele-not-in-table'))

    def test_palindromic_homozygous_needs_the_strand(self):
        r = self.recs(('rsQ3', 1, 5, 'AA'), ('rsQ4', 1, 6, 'AT'))
        self.assertEqual(aic.snp_status(r['rsQ3'], 'A', 'T')['status'], 'indeterminate')
        self.assertEqual(aic.snp_status(r['rsQ3'], 'A', 'T', strand_confirmed=True)['status'], 'called')
        self.assertEqual(aic.snp_status(r['rsQ4'], 'A', 'T')['status'], 'called')

    def test_gene_with_a_gap_is_indeterminate_and_reports_n_of_m(self):
        r = self.recs(('rsQ1', 1, 5, 'GA'))
        g = aic.gene_status(['rsQ1', 'rsQ2'], r, PANEL)
        self.assertEqual(g['gene_status'], 'Indeterminate')
        self.assertEqual(g['tested'], '1 of 2')
        self.assertIn('rsQ2', g['reasons'])

    def test_empty_snp_list_is_indeterminate_never_fully_read(self):
        g = aic.gene_status([], {}, PANEL)
        self.assertEqual(g['gene_status'], 'Indeterminate')
        self.assertEqual(g['tested'], '0 of 0')
        self.assertIn('snps', g['reasons'])

    def test_gene_fully_read(self):
        r = self.recs(('rsQ1', 1, 5, 'GA'), ('rsQ2', 1, 6, 'CC'))
        g = aic.gene_status(['rsQ1', 'rsQ2'], r, PANEL)
        self.assertEqual(g['tested'], '2 of 2')
        self.assertEqual(g['reasons'], {})

    def test_full_read_status_cannot_be_read_as_clear(self):
        r = self.recs(('rsQ1', 1, 5, 'GA'), ('rsQ2', 1, 6, 'CC'))
        g = aic.gene_status(['rsQ1', 'rsQ2'], r, PANEL)
        self.assertIn('not assessable', g['gene_status'])
        self.assertNotIn('normal', g['gene_status'].lower())


class Block(unittest.TestCase):
    def test_unknown_build_withholds_every_gene(self):
        lines = f23(('rs4244285', 10, 777, 'GG'), ('rsQ1', 1, 5, 'GA'))
        b = aic.data_quality_block(lines, '23andme', {'GENEQ': ['rsQ1']}, PANEL)
        self.assertTrue(b['all_genes_withheld'])
        self.assertEqual(b['genes']['GENEQ']['gene_status'], 'Indeterminate')
        self.assertEqual(b['genes']['GENEQ']['tested'], 'withheld')

    def test_block_holds_no_genotype(self):
        lines = f23(('rs4244285', 10, 94781859, 'GG'), ('rsQ1', 1, 5, 'GA'))
        b = aic.data_quality_block(lines, '23andme', {'GENEQ': ['rsQ1']}, PANEL)
        text = repr(b)
        self.assertNotIn("'GA'", text)
        self.assertNotIn('GG', text)
        self.assertEqual(b['build'], 'GRCh38')

    def test_block_states_the_r9_limits(self):
        lines = f23(('rs4244285', 10, 94781859, 'GG'), ('rsQ1', 1, 5, 'GA'))
        b = aic.data_quality_block(lines, '23andme', {'GENEQ': ['rsQ1']}, PANEL)
        text = ' '.join(b['gene_limits']).lower()
        for word in ('cyp2d6', 'ugt1a1', 'cyp3a5', 'phase'):
            self.assertIn(word, text)


if __name__ == '__main__':
    unittest.main()
