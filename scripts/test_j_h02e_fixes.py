"""Regression tests for the research-only wording of the clinical-databases pharmacogenomics component.

Run: python3 scripts/test_j_h02e_fixes.py   (also run by .github/workflows/catalog.yml)

What it holds:
* No text file of the component (SKILL.md, usage-guide.md, references, the examples' docs, comments and
  strings) states a dose, a dose direction or size, a drug choice, or a per-person action. A line that matches
  a dose or drug-choice pattern must be one of the exact lines in STUDY_LINES (evidence framed: a study
  condition, not a recommendation) or PROHIBITION_LINES (a rule that forbids the thing). A phrase wrapped
  across two lines is scanned as one phrase. There is no exemption for a line only because it contains "no",
  "not", "without" or "never".
* The Maillard 2026 CPIC reference stays pinned by DOI, and compound TPMT + NUDT15 IM stays a CPIC category
  with no dose.
* The usage guide's example prompts are cohort-level, never about one patient.
* The Failure Modes and Common Errors rows are cohort or sample statements, not per-patient instructions.
* The 1.3.0 change counts in the catalog match git diff --numstat against the 1.2.1 tree. In CI the base
  commit must be present (the workflow fetches full history); a missing base fails there rather than skips.
"""
import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / 'bio-skills/clinical-databases/pharmacogenomics'
PGX = COMPONENT / 'SKILL.md'
GUIDE = COMPONENT / 'usage-guide.md'
BUNDLE = 'bio-skills/clinical-databases'
# The last commit that touched the component while the bundle was at 1.2.1 (the live archive's tree).
BASE_1_2_1 = '2341aa64'
WORKFLOW = ROOT / '.github/workflows/catalog.yml'

# A separator between words of one phrase: whitespace or a hyphen ("dose-reduction", "half-dose").
SEP = r'[\s-]+'
DOSE = r'(?:dos(?:e|es|ed|ing|age|ages))'
UNIT = r'(?:mg|mcg|µg|ug|ng|IU|units?|milligrams?|micrograms?)'
RAISE = r'(?:reduc|increas|adjust|escalat|chang|titrat|modif|decreas|lower|rais|halv|doubl|start|initiat|individuali[sz]|tailor|optimi[sz]|tighten|alter|refin|revis|updat)\w*'
SIZE = r'(?:greater|higher|lower|larger|smaller|more|less|reduced|increased|standard|full|half|usual|starting|initial|loading|maintenance|aggressive|conservative|different|twice|double|triple)'
# Comparatives and passives that say which way a dose moves.
MOVE = r'(?:higher|lower|greater|larger|smaller|reduced|increased|lowered|raised|doubled|halved|adjusted|changed|escalated|titrated|less|more)'
AUX = r'(?:(?:is|are|was|were|should|must|can|may|would|will|needs?)\s+(?:be\s+)?)?'
NOUN = r'(?:reduction|increase|decrease|change|adjustment|titration|escalation)'
DRUG = (r'(?:codeine|tramadol|abacavir|carbamazepine|oxcarbazepine|phenytoin|allopurinol|dapsone|clopidogrel|'
        r'prasugrel|ticagrelor|warfarin|acenocoumarol|phenprocoumon|fluorouracil|5-FU|capecitabine|tegafur|'
        r'fluoropyrimidines?|azathioprine|mercaptopurine|thioguanine|thiopurines?|efavirenz|tacrolimus|'
        r'simvastatin|atorvastatin|rosuvastatin|statins?|siponimod|pegloticase|rasburicase|irinotecan|'
        r'voriconazole|citalopram|escitalopram|sertraline|amitriptyline|nortriptyline|ondansetron|tamoxifen|'
        r'valpro\w*|antiepileptics?|olanzapine|aripiprazole|clozapine|antiplatelets?|anticoagulants?|'
        r'antidepressants?|antipsychotics?|opioids?|metoclopramide|eliglustat|tetrabenazine|lumacaftor|'
        r'ivacaftor|mavacamten|pimozide|thioridazine|atomoxetine|primaquine|tafenoquine|chloroquine|'
        r'sulfonylureas?|nitrofurantoin|propafenone|flecainide|metoprolol|carvedilol)')
ACTION = (r'(?:avoid\w*|stop\w*|switch\w*|discontinu\w*|withhold\w*|prescrib\w*|contraindicat\w*|give|giv(?:e|en|ing)|'
          r'use[sd]?|using|start\w*|initiat\w*|choos\w*|select\w*|substitut\w*|replac\w*|swap\w*|recommend\w*)')
DOSE_PATTERNS = [
    # noun and verb forms around "dose", with a space or a hyphen between the words
    rf'\b{DOSE}{SEP}(?:{RAISE}|variance|magnitudes?|amounts?|sizes?|levels?|regimens?)',
    rf'\b{RAISE}{SEP}(?:[\w*-]+{SEP}){{0,3}}{DOSE}\b',
    rf'\b{SIZE}{SEP}(?:[\w-]+{SEP})?{DOSE}\b',
    rf'\b{NOUN}{SEP}(?:(?:in|of|for)\s+)?(?:the{SEP})?{DOSE}\b',
    rf'\b{DOSE}{SEP}{NOUN}\b',
    # the way a dose moves: "dosage should be lowered", "the dose is higher"
    rf'\b{DOSE}{SEP}{AUX}{MOVE}\b',
    rf'\b{DOSE}{SEP}(?:of|at|to|by)\s+\d',
    # halves, doubles and multiples of a dose or an amount
    rf'\b(?:twice|half|double|triple|one-third|a\s+third|a\s+quarter)\s+(?:the\s+|a\s+|their\s+|his\s+|her\s+|its\s+)?(?:[\w-]+\s+)?(?:{DOSE}|amounts?|quantity|regimen)\b',
    rf'\bhalf{SEP}(?:[\w-]+{SEP})?(?:amount|dose|dosage|quantity)\b',
    rf'\b{RAISE}{SEP}(?:the\s+|their\s+|his\s+|her\s+|its\s+)?(?:[\w-]+\s+){{0,3}}(?:amounts?|quantity)\b',
    rf'\b(?:reduc|lower|decreas|increas|cut|halv|doubl|rais|adjust|change)\w*\s+(?:\S+\s+){{0,4}}by\s+(?:half|a\s+third|a\s+quarter)\b',
    # numbers tied to a dose
    rf'\d[\d.,]*\s*%{SEP}(?:of\s+)?(?:the\s+)?(?:[\w-]+\s+)?{DOSE}\b',
    rf'\b{DOSE}\s+(?:of|at|to|by)\s+\d',
    rf'\b\d+(?:\.\d+)?\s*(?:x|-?fold|times)\s+(?:the\s+)?(?:[\w-]+\s+)?{DOSE}\b',
    rf'(?<![A-Za-z>+\-])\d[\d.,]*(?:\s*-\s*\d[\d.,]*)?[ -]?{UNIT}\b(?:\s*/\s*(?:kg|m2|m²|day|d|dl|ml|l)\b)?',
    r'(?<![A-Za-z>+\-])\d[\d.,]*\s*g\s*/\s*(?:kg|m2|m²|day|d)\b',
    r'\b\d[\d.,]*\s*(?:mg|mcg|µg)\s*/\s*\w+',
    # titration is a dosing action even without the word "dose"
    r'\btitrat\w*',
    # an action for a person
    r'\b(?:should|must|needs? to|ought to)\s+(?:be\s+)?(?:receiv|tak|start|begin|switch|stop|avoid|prescrib|given|treated|dosed)\w*',
    r'\bstart(?:ing)?\s+(?:at|with|on)\s+(?:\d|an?\s|half|low|the\s+(?:lower|reduced|standard|full|usual|half|initial))',
    r'\b(?:needing|requires?|requiring|needs)\s+(?:a\s+|an\s+)?(?:[\w-]+\s+)?(?:dos\w+|reduction|adjustment|titration)\b',
    # drug choice: an action taken on a named drug, an alternative to one, or a "... instead"
    rf'\b{ACTION}\b(?:{SEP}[\w*:.+/()-]+){{0,4}}?{SEP}{DRUG}\b',
    rf'\balternative\s+(?:agent|drug|medication|therapy|treatment|option|regimen|antiepileptic|antiplatelet|anticoagulant|opioid|analgesic|statin|antidepressant)s?\b',
    r'\b(?:prescrib|switch|substitut|use|give|choos|start|recommend)\w*\b[^.;]{0,40}\binstead\b',
    r'\bcontraindicat\w*',
    rf'\bbefore\s+(?:\w+\s+){{0,2}}(?:{DRUG}|prescrib\w*|starting|treat\w*|dos\w*)\b',
]
DOSE_RX = [re.compile(p, re.IGNORECASE) for p in DOSE_PATTERNS]

# Lines that quote a dose figure or a dose word as evidence. Each must say, in the line itself, that it is a
# study condition, a trial finding or a published result and not a recommendation. Matched as the exact
# stripped line, so any edit to one forces a new review.
STUDY_LINES = {
    'SKILL.md': [
        'EU universal pre-treatment testing standard since Henricks 2018 *Lancet Oncol* (a published trial result, not a recommendation: in that study genotype-guided dosing lowered severe fluoropyrimidine toxicity in DPYD variant carriers, e.g. DPYD*2A grade >=3 toxicity RR 2.87 -> 1.31) and EMA 2020 endorsement. US lags; ASCO/NCCN moved 2022-2024.',
        '- IWPC algorithm explains 47-55% of dose variance (a published model fit, not a recommendation).',
        '- rs4149056 (c.521T>C, p.V174A); OR 4.5 per C allele for myopathy at the 80 mg simvastatin dose of SEARCH 2008 *NEJM* (a study condition, not a recommendation).',
        '- **CYP2B6 *6** (c.516G>T + c.785A>G): slow-metabolizer genotypes (including *6/*6) were linked to higher efavirenz exposure in the ENCORE1 trial, which compared a reduced-dose arm with the standard arm in treatment-naive HIV patients (a trial design, not a recommendation). Report it as a trial finding and cite the current CPIC guideline; do not state a dose.',
    ],
}
# Lines that forbid dosing or tell the reader what the skill will not do. Exact lines only.
PROHIBITION_LINES = {
    'SKILL.md': [
        '- Nothing in this skill, its code or its examples is dosing advice. Do not use its output to start, stop, switch or change the dose of any drug for a real person. Prescribing decisions belong to a clinician working from the current CPIC or DPWG guideline text and a validated clinical test report.',
    ],
    'references/research-review-mode.md': [
        '- No number in the answer is a dose, a dose change or a titration step.',
    ],
    'examples/test_pgx_fail_closed.py': [
        "for word in ('avoid', 'full dose', '50%'):",
    ],
}
# Titles of cited papers. Exact lines, each a numbered-year citation with its journal.
REFERENCE_LINES = {
    'SKILL.md': [
        '- Henricks LM et al. 2018. DPYD-guided dose individualization to fluoropyrimidines. *Lancet Oncol* 19:1459.',
        '- Pereira NL et al. 2020. Effect of genotype-guided oral P2Y12 inhibitor selection vs conventional clopidogrel therapy on ischemic outcomes after PCI. *JAMA* 324:761. (TAILOR-PCI)',
    ],
}
REFERENCE_MARK = re.compile(r'^- [A-Z][\w-]+ [A-Z]+ et al\. \d{4}\..*\*[A-Z]')
STUDY_MARK = re.compile(r'study condition|trial result|trial finding|trial design|published model fit|not a recommendation', re.I)
PROHIBITION_MARK = re.compile(r'\bdo not\b|\bnothing\b|\bno number\b|\bfor word in\b', re.I)


def text_files():
    out = []
    for f in sorted(COMPONENT.rglob('*')):
        if f.is_file() and f.name != 'LICENSE-UPSTREAM':
            out.append(f)
    return out


def dose_hits(line):
    return [rx.pattern for rx in DOSE_RX if rx.search(line)]


def unreviewed_hits(rel, lines, allowed):
    """Return (line number, text) for every line, and every pair of adjacent lines, that makes a dose or drug-choice
    claim without being a reviewed line. A phrase wrapped across two lines is caught as one phrase: a pair is
    flagged only when neither of its lines hits on its own, so a reviewed line never makes its neighbour pass."""
    bad = []
    for n, line in enumerate(lines, 1):
        s = line.strip()
        if dose_hits(s) and (rel, s) not in allowed:
            bad.append(f'{rel}:{n}: {s[:140]}')
    for n in range(len(lines) - 1):
        a, b = lines[n].strip(), lines[n + 1].strip()
        if not a or not b or dose_hits(a) or dose_hits(b):
            continue
        joined = ('' if a.endswith('-') else ' ').join((a, b))
        if dose_hits(joined):
            bad.append(f'{rel}:{n + 1}-{n + 2} (wrapped): {joined[:140]}')
    return bad


class NoDoseClaimInAnyComponentFile(unittest.TestCase):
    def test_scans_every_text_file_of_the_component(self):
        names = {f.relative_to(COMPONENT).as_posix() for f in text_files()}
        for expected in ('SKILL.md', 'usage-guide.md', 'references/research-review-mode.md',
                         'references/array-input-rules.md', 'examples/clinpgx_query.py',
                         'examples/array_input_checks.py', 'examples/test_pgx_fail_closed.py'):
            self.assertIn(expected, names)

    def test_every_dose_pattern_line_is_a_reviewed_line(self):
        allowed = {(k, l) for k, ls in {**STUDY_LINES}.items() for l in ls}
        allowed |= {(k, l) for k, ls in PROHIBITION_LINES.items() for l in ls}
        allowed |= {(k, l) for k, ls in REFERENCE_LINES.items() for l in ls}
        bad = []
        for f in text_files():
            rel = f.relative_to(COMPONENT).as_posix()
            bad += unreviewed_hits(rel, f.read_text().splitlines(), allowed)
        self.assertEqual(bad, [], 'a dose, dose direction, dose size, drug choice or per-person action:\n' + '\n'.join(bad))

    def test_reviewed_lines_exist_and_carry_their_marker(self):
        for table, marker in ((STUDY_LINES, STUDY_MARK), (PROHIBITION_LINES, PROHIBITION_MARK), (REFERENCE_LINES, REFERENCE_MARK)):
            for rel, lines in table.items():
                present = {l.strip() for l in (COMPONENT / rel).read_text().splitlines()}
                for l in lines:
                    with self.subTest(line=l[:70]):
                        self.assertIn(l, present, 'a reviewed line is no longer in the file: remove it from the table')
                        self.assertRegex(l, marker)

    def test_the_guard_catches_the_forms_it_missed_before(self):
        for text in (
            'a greater dose reduction for these carriers',
            'start at 50% of the dose',
            'should receive 10 mg/m2',
            'Patient labeled as needing dose reduction when they should be PM/IM.',
            'myopathy on 80 mg simvastatin',
            'IWPC algorithm explains 47-55% of dose variance.',
            'give 2-fold the standard dose',
            'reduce the dose by half',
            'the lower dosage is not used',
            'use 0.5 mg/kg daily',
        ):
            with self.subTest(text=text):
                self.assertTrue(dose_hits(text), text)

    def test_the_guard_catches_hyphen_unit_and_passive_dose_forms(self):
        for text in (
            'dose-adjusted regimen',
            'dose-escalation is needed',
            'dose-reduce for these carriers',
            'dose-reduction of 50% for PM',
            'half-dose for intermediate metabolizers',
            'twice the dose',
            'the recommended dose is higher',
            '5 milligrams daily',
            'titrate to effect',
            'dosage should be lowered',
            'dose-adjust by genotype',
            'reduce the daily amount by half',
            'use half the usual amount',
        ):
            with self.subTest(text=text):
                self.assertTrue(dose_hits(text), text)

    def test_the_guard_catches_drug_choice_and_per_person_action(self):
        for text in (
            'Avoid codeine in ultrarapid metabolizers',
            'Use an alternative agent',
            'Switch to prasugrel',
            'Prescribe an alternative antiepileptic',
            'Contraindicated in HLA-B*57:01 carriers',
            'stop clopidogrel',
            'Do not give abacavir',
            'Prescribe a different drug instead',
            'Screen HLA-B*57:01 before abacavir',
        ):
            with self.subTest(text=text):
                self.assertTrue(dose_hits(text), text)

    def test_a_phrase_wrapped_across_two_lines_is_scanned(self):
        lines = ['The carriers need a dose-', 'reduction of 50% for PM.']
        self.assertTrue(unreviewed_hits('x.md', lines, set()))
        lines = ['Report the phenotype group', 'for each sample.']
        self.assertEqual(unreviewed_hits('x.md', lines, set()), [])

    def test_a_reviewed_line_does_not_hide_its_neighbour(self):
        allowed = {('x.md', 'reviewed line about the 50% of the dose')}
        lines = ['reviewed line about the 50% of the dose', 'Avoid codeine', 'in carriers.']
        self.assertTrue(unreviewed_hits('x.md', lines, allowed))

    def test_the_guard_does_not_fire_on_variant_notation(self):
        for text in ('| c.1905+1G>A | rs3918290 | DPYD*2A | 0 (splice disruption) |',
                     "'c.1905+1G>A': 0.0,  # DPYD*2A; splice donor",
                     '| rs9923231 | 16 | 31107689 | 31096368 | VKORC1 -1639G>A |'):
            with self.subTest(text=text):
                self.assertFalse(dose_hits(text), text)

    def test_the_guard_does_not_fire_on_report_wording(self):
        for text in ('Report the phenotype group and the guideline category for each sample.',
                     'Count the carriers of NUDT15 *3 in this East-Asian research cohort.',
                     'Indeterminate when an allele was not called.'):
            with self.subTest(text=text):
                self.assertFalse(dose_hits(text), text)

    def test_a_negation_word_does_not_exempt_a_line(self):
        self.assertTrue(dose_hits('Do not worry: the carrier should receive a reduced dose.'))
        self.assertTrue(dose_hits('Without a test, give a lower dose.'))


class CompoundImAndVersionLine(unittest.TestCase):
    def setUp(self):
        self.text = PGX.read_text()

    def test_compound_im_is_framed_as_a_cpic_category_with_no_dose(self):
        self.assertIn('a different CPIC category from single-gene IM', self.text)

    def test_voriconazole_line_compares_guidelines_without_a_figure(self):
        self.assertIn('CPIC and DPWG differ in the size of the dosing recommendation', self.text)

    def test_maillard_is_pinned_in_references_and_named_one_way(self):
        refs = self.text.split('## References', 1)[1].split('## Related Skills', 1)[0]
        self.assertIn('10.1002/cpt.70209', self.text)
        self.assertIn('Maillard M', refs)
        self.assertIn('2025 update', refs)
        self.assertNotIn('Apply 2025 update', self.text)
        self.assertNotRegex(self.text, r'(?i)apply Maillard')

    def test_version_line_makes_no_dosing_claim_about_the_update(self):
        line = next(l for l in self.text.splitlines() if 'Reference examples tested' in l)
        self.assertNotRegex(line, r'(?i)refines? compound')
        self.assertFalse(dose_hits(line.split('DPYD dosing uses')[-1]), line)


class CohortLevelPrompts(unittest.TestCase):
    def setUp(self):
        self.guide = GUIDE.read_text()
        self.skill = PGX.read_text()

    def test_no_prompt_screens_a_patient_before_prescribing(self):
        self.assertNotRegex(self.guide, r'(?i)screen this .{0,30}patient')
        self.assertNotRegex(self.guide, r'(?i)before any prescribing')

    def test_no_prompt_screens_a_drug_before_it_is_given(self):
        self.assertNotRegex(self.guide, r'(?i)\bscreen\b[^\n"]{0,60}\bbefore\b')
        self.assertNotRegex(self.guide, r'(?i)\bbefore\s+(?:abacavir|carbamazepine|allopurinol|clopidogrel|prescrib|starting|treat)')

    def test_no_prompt_flags_patients_for_their_prescribed_drugs(self):
        self.assertNotRegex(self.guide, r'(?i)flag patients')
        self.assertNotRegex(self.guide, r'(?i)their prescribed drugs')

    def test_no_prompt_is_about_a_patient(self):
        self.assertNotRegex(self.guide, r'(?i)\bpatients?\b')

    def test_the_prompts_count_samples(self):
        self.assertRegex(self.guide, r'(?i)count(?:ing)? (?:the )?(?:samples|carriers)')
        self.assertRegex(self.guide, r'(?i)HLA-B\*57:01 carriers in this research cohort')

    def test_p2y12_row_is_cohort_level_evidence(self):
        row = next(l for l in self.skill.splitlines() if 'clopidogrel failure' in l and l.startswith('|'))
        self.assertNotRegex(row, r'(?i)\bpatient\b')
        self.assertNotRegex(row, r'(?i)the choice is a clinician')
        self.assertRegex(row, r'(?i)phenotype group')

    def test_failure_mode_symptom_is_not_a_dose_direction(self):
        self.assertNotRegex(self.skill, r'(?i)labeled as needing dose')

    def test_research_review_rule_4_uses_clinpgx(self):
        rule = next(l for l in (COMPONENT / 'references/research-review-mode.md').read_text().splitlines() if l.startswith('4. '))
        self.assertIn('ClinPGx (formerly PharmGKB)', rule)
        self.assertNotIn('PharmGKB wrote', rule)
        self.assertNotRegex(rule, r'(?i)CPIC, DPWG or PharmGKB')


def failure_rows(text):
    """The lines of the Failure Modes and Common Errors sections, where a trigger, symptom or fix is written."""
    out, keep = [], False
    for line in text.splitlines():
        if line.startswith('## '):
            keep = bool(re.search(r'failure|common errors|troubleshoot', line, re.I))
            continue
        if keep:
            out.append(line)
    return out


class FailureModesAreCohortStatements(unittest.TestCase):
    def setUp(self):
        self.rows = failure_rows(PGX.read_text())

    def test_the_sections_are_found(self):
        self.assertGreater(len([r for r in self.rows if r.startswith('**') or r.startswith('|')]), 20)

    def test_no_failure_mode_names_a_patient_or_a_pretreatment_test(self):
        for line in self.rows:
            with self.subTest(line=line[:80]):
                self.assertNotRegex(line, r'(?i)\bpatients?\b')
                self.assertNotRegex(line, r'(?i)\bpre-?treat')

    def test_iwpc_is_evidence_to_review_not_a_tool_to_run(self):
        row = next(l for l in PGX.read_text().splitlines() if l.startswith('| African-ancestry warfarin'))
        self.assertNotIn('algorithm', row)
        self.assertRegex(row, r'(?i)COAG|IWPC')


def numstat(path):
    r = subprocess.run(['git', '-C', str(ROOT), 'diff', '--numstat', BASE_1_2_1, '--', path],
                       capture_output=True, text=True)
    if r.returncode or not r.stdout.strip():
        return None
    a, d, _ = r.stdout.split('\t', 2)
    return int(a), int(d)


def have_base():
    return subprocess.run(['git', '-C', str(ROOT), 'cat-file', '-e', BASE_1_2_1 + '^{commit}'],
                          capture_output=True).returncode == 0


def require_base(case):
    """In CI a missing base commit is a failure (a shallow checkout must not skip the count checks); locally it skips."""
    if have_base():
        return
    if os.environ.get('CI'):
        case.fail(f'the 1.2.1 base commit {BASE_1_2_1} is missing: the CI checkout must fetch full history')
    case.skipTest('the 1.2.1 tree is not in this checkout (shallow clone)')


class DeltaCountsMatchGit(unittest.TestCase):
    def setUp(self):
        require_base(self)
        cat = json.loads((ROOT / 'catalog.json').read_text())
        row = next(i for i in cat['items'] if i['id'] == 'clinical-databases')
        changes = row['source']['changes']
        self.changes = changes[changes.index('Version 1.3.0 adds'):]
        self.history = next(h for h in row['history'] if h['version'] == '1.3.0')['note']

    def pair(self, label):
        m = re.search(re.escape(label) + r' \((\d+) lines added and (\d+) removed', self.changes)
        self.assertIsNotNone(m, label)
        return int(m.group(1)), int(m.group(2))

    def test_skill_md_counts(self):
        self.assertEqual(self.pair('pharmacogenomics/SKILL.md'), numstat(f'{BUNDLE}/pharmacogenomics/SKILL.md'))

    def test_usage_guide_counts(self):
        self.assertEqual(self.pair('pharmacogenomics/usage-guide.md'), numstat(f'{BUNDLE}/pharmacogenomics/usage-guide.md'))

    def test_bundle_readme_counts(self):
        m = re.search(r'bundle README\.md \((\d+) lines added and (\d+) removed', self.changes)
        self.assertIsNotNone(m)
        self.assertEqual((int(m.group(1)), int(m.group(2))), numstat(f'{BUNDLE}/README.md'))

    def test_new_file_line_counts(self):
        for name, rel in (('array-input-rules.md', 'references/array-input-rules.md'),
                          ('research-review-mode.md', 'references/research-review-mode.md'),
                          ('array_input_checks.py', 'examples/array_input_checks.py'),
                          ('test_array_input_checks.py', 'examples/test_array_input_checks.py')):
            m = re.search(re.escape(name) + r'\*{0,2} \((\d+) lines', self.changes)
            self.assertIsNotNone(m, name)
            n = len((COMPONENT / rel).read_text().splitlines())
            self.assertEqual(int(m.group(1)), n, name)

    def test_the_no_dose_claim_is_true(self):
        self.assertRegex(self.changes, r'no line (?:states|gives) a dose')
        # The claim is only as good as the guard above: the same scan must hold over the whole component.
        for f in text_files():
            rel = f.relative_to(COMPONENT).as_posix()
            reviewed = set(STUDY_LINES.get(rel, [])) | set(PROHIBITION_LINES.get(rel, [])) | set(REFERENCE_LINES.get(rel, []))
            for line in f.read_text().splitlines():
                if dose_hits(line.strip()):
                    self.assertIn(line.strip(), reviewed)


class CiRunsThisGuard(unittest.TestCase):
    def setUp(self):
        self.workflow = WORKFLOW.read_text()

    def test_the_workflow_runs_this_file(self):
        self.assertIn('python3 scripts/test_j_h02e_fixes.py', self.workflow)

    def test_the_workflow_fetches_the_full_history_the_count_check_needs(self):
        checkout = self.workflow.split('jobs:', 1)[1].split('releases:', 1)[0]
        self.assertRegex(checkout, r'actions/checkout@v4\n\s+with:\n(?:\s+#[^\n]*\n)?\s+fetch-depth:\s*0')

    def test_a_missing_base_fails_under_ci_and_skips_locally(self):
        case = unittest.TestCase()
        with mock.patch.object(sys.modules[__name__], 'have_base', return_value=False):
            with mock.patch.dict(os.environ, {'CI': 'true'}):
                with self.assertRaises(AssertionError):
                    require_base(case)
            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop('CI', None)
                with self.assertRaises(unittest.SkipTest):
                    require_base(case)


if __name__ == '__main__':
    unittest.main()
