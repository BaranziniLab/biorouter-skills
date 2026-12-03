"""Regression tests for the J-H02e round-2 fixes: no dosing direction for compound TPMT+NUDT15 IM
and no unsourced dose-magnitude figure for CYP2C19 IM + voriconazole in the pharmacogenomics SKILL.md."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PGX = ROOT / 'bio-skills/clinical-databases/pharmacogenomics/SKILL.md'

# Phrases that state a dosing direction or a dose magnitude as fact.
FORBIDDEN = [
    'greater dose reduction',
    'More aggressive dose reduction than single-gene IM',
    'requires more aggressive dose reduction',
    'dosing magnitudes differ 25-50%',
]


class PharmacogenomicsDoseWording(unittest.TestCase):
    def setUp(self):
        self.text = PGX.read_text()

    def test_no_dosing_direction_for_compound_tpmt_nudt15(self):
        for phrase in FORBIDDEN:
            with self.subTest(phrase=phrase):
                self.assertNotIn(phrase, self.text)

    def test_compound_im_is_framed_as_a_cpic_category_with_no_dose(self):
        self.assertIn('a different CPIC category from single-gene IM', self.text)

    def test_voriconazole_line_compares_guidelines_without_a_figure(self):
        self.assertIn('CPIC and DPWG differ in the size of the dosing recommendation', self.text)


if __name__ == '__main__':
    unittest.main()
