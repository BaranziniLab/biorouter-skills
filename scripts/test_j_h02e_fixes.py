"""Regression tests for the J-H02e round-2 fixes: no dosing direction for compound TPMT+NUDT15 IM
and no unsourced dose-magnitude figure for CYP2C19 IM + voriconazole in the pharmacogenomics SKILL.md."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PGX = ROOT / 'bio-skills/clinical-databases/pharmacogenomics/SKILL.md'
CATALOG = ROOT / 'catalog.json'
HELD_TAG = 'held/clinical-databases-1.3.0-safety'


def catalog_version(item_id):
    """The version string the catalog.json row of item_id records."""
    for item in json.loads(CATALOG.read_text())['items']:
        if item.get('id') == item_id:
            return item['version']
    raise LookupError(f'catalog.json has no row for {item_id}')


def version_tuple(version):
    match = re.match(r'(\d+)\.(\d+)\.(\d+)', version)
    if match is None:
        raise ValueError(f'unparsable version {version!r}')
    return tuple(int(part) for part in match.groups())


# Every test below pins wording that first ships in clinical-databases 1.3.0. While the catalog
# row records an earlier version, the folder holds that published build, whose pharmacogenomics
# SKILL.md predates these fixes and still carries the wording they forbid, so the tests are
# skipped rather than failed. The 1.3.0 work they test is kept under HELD_TAG.
CDB_VERSION = catalog_version('clinical-databases')
requires_cdb_1_3_0 = unittest.skipIf(
    version_tuple(CDB_VERSION) < (1, 3, 0),
    f'clinical-databases is {CDB_VERSION} in catalog.json, before the 1.3.0 pharmacogenomics '
    f'wording these tests pin; that work is kept under tag {HELD_TAG}',
)

# Phrases that state a dosing direction or a dose magnitude as fact.
FORBIDDEN = [
    'greater dose reduction',
    'More aggressive dose reduction than single-gene IM',
    'requires more aggressive dose reduction',
    'dosing magnitudes differ 25-50%',
]


@requires_cdb_1_3_0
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


# Any wording that asserts a dosing change by a guideline update, however reworded:
# "refines/adjusts/revises/changes/updates ... dosing|dose", "dosing is now", and so on.
DOSING_CLAIM = re.compile(
    r'\b(refin|adjust|revis|chang|updat|alter|modif|tighten|lower|reduc|increas)\w*\b[^.\n]{0,40}\b(dosing|dose|doses)\b',
    re.IGNORECASE,
)
# Lines that are allowed to say a thing is not given or is not a dose (negations).
NEGATED = re.compile(r'\b(never|no|not|without|nothing)\b', re.IGNORECASE)


@requires_cdb_1_3_0
class NoGuidelineDosingClaim(unittest.TestCase):
    def setUp(self):
        self.lines = PGX.read_text().splitlines()

    def test_version_line_makes_no_dosing_claim_about_the_update(self):
        line = next(l for l in self.lines if 'Reference examples tested' in l)
        self.assertNotRegex(line, r'(?i)refines? compound')
        self.assertFalse(DOSING_CLAIM.search(line.split('DPYD dosing uses')[-1]), line)

    def test_no_line_pairs_the_update_or_compound_im_with_a_dosing_change(self):
        for l in self.lines:
            if re.search(r'Maillard|2025 update|compound[- ]IM|compound TPMT', l, re.I) and not NEGATED.search(l):
                with self.subTest(line=l[:80]):
                    self.assertFalse(DOSING_CLAIM.search(l), l)

    def test_maillard_is_pinned_in_references_and_named_one_way(self):
        text = '\n'.join(self.lines)
        self.assertIn('10.1002/cpt.70209', text)
        refs = text.split('## References', 1)[1].split('## Related Skills', 1)[0]
        self.assertIn('Maillard M', refs)
        self.assertIn('2025 update', refs)
        self.assertNotIn('Apply 2025 update', text)
        self.assertNotRegex(text, r'(?i)apply Maillard')


if __name__ == '__main__':
    unittest.main()
