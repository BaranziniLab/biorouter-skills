'''Pharmacogenomics research helpers: ClinPGx (formerly PharmGKB) evidence lookup + fail-closed phenotype grouping.

RESEARCH USE ONLY. Nothing here produces a dose, a drug choice or a treatment change.
Reference: requests 2.31+ | Verify CPIC guideline versions if differs.
Activity values follow Caudle 2020 *Clin Transl Sci* (CYP2D6 *10 reset to 0.25).
DPYD follows the CPIC activity-score framework (Amstutz 2018 Clin Pharmacol Ther 103:210).

Fail-closed rules, each tested in test_pgx_fail_closed.py:
  * an unknown allele, a malformed diplotype or an uncounted copy number is Indeterminate,
    never a normal-function guess;
  * an empty variant list is a score only when the caller states every table variant was called;
  * one heterozygous DPYD *2A is activity 1.0 (one no-function allele plus one reference allele);
  * CYP2C19 *2/*17 is Intermediate, not Normal.

A real person's genotype (a diplotype, carried rsIDs, a VCF) belongs only in a chat on a
private model. The ClinPGx calls below send only public gene symbols. For routine lookups the
Public Bio Databases extension (unifiedpublicdatabaselookupagent) reaches the same service.
'''

import re

# PharmGKB was renamed ClinPGx; the API moved from api.pharmgkb.org to api.clinpgx.org (v1 paths unchanged,
# except that guideline records are served by data/guidelineAnnotation).
CLINPGX = 'https://api.clinpgx.org/v1'

# RESEARCH USE ONLY. These functions group genotypes into CPIC phenotype categories for
# a cohort or an evidence review. They never produce a dose, a drug choice or a treatment
# change, and they never fill a gap with a "normal" guess: anything not in a table below,
# not fully called, or not in the exact form expected comes back as Indeterminate.

INDETERMINATE = 'Indeterminate'


def _indeterminate(reason, **extra):
    return {'status': 'indeterminate', 'phenotype': INDETERMINATE, 'reason': reason, **extra}


# Caudle 2020 activity values; *10 reset from 0.5 (pre-2020) to 0.25 (2020+).
# East-Asian populations carrying *10 were reclassified from NM to IM.
CYP2D6_ACTIVITY = {
    '*1': 1.0, '*2': 1.0, '*35': 1.0,
    '*3': 0.0, '*4': 0.0, '*5': 0.0, '*6': 0.0, '*7': 0.0, '*8': 0.0,
    '*11': 0.0, '*12': 0.0, '*13': 0.0, '*15': 0.0, '*19': 0.0, '*20': 0.0,
    '*36': 0.0, '*40': 0.0, '*42': 0.0, '*68': 0.0,
    '*9': 0.5, '*41': 0.5, '*17': 0.5, '*29': 0.5,
    '*10': 0.25,
}

# CYP2C19 allele function (CPIC): phenotype comes from the pair of functions, not from a sum.
CYP2C19_FUNCTION = {
    '*1': 'normal', '*17': 'increased',
    '*2': 'none', '*3': 'none', '*4': 'none', '*5': 'none',
    '*6': 'none', '*7': 'none', '*8': 'none',
}

# CYP2C9 activity values (CPIC). *5/*6/*8/*11 are the African-ancestry alleles that the
# COAG warfarin algorithm omitted (Daneshjou 2014).
CYP2C9_ACTIVITY = {
    '*1': 1.0, '*2': 0.5, '*3': 0.0,
    '*5': 0.0, '*6': 0.0, '*8': 0.5, '*11': 0.5,
}

# DPYD CPIC activity values (Amstutz 2018 Clin Pharmacol Ther 103:210; CPIC update 2024).
# The table is a SELECTION of the CPIC variants, not the whole gene.
DPYD_ACTIVITY = {
    'c.1905+1G>A': 0.0,  # DPYD*2A; splice donor
    'c.1679T>G': 0.0,    # DPYD*13; p.I560S
    'c.2846A>T': 0.5,    # p.D949V
    'HapB3': 0.5,        # c.1129-5923C>G + c.1236G>A linked
    'c.85T>C': 1.0,      # DPYD*9A: NOT in the CPIC actionable set; no decrement
}


def _split_diplotype(diplotype):
    parts = str(diplotype).split('/')
    if len(parts) != 2 or not all(p.strip() for p in parts):
        return None
    return parts[0].strip(), parts[1].strip()


def _cyp2d6_allele(allele):
    '''Activity of one CYP2D6 allele (copy-number aware) or None when it cannot be scored.

    *4xN is clinically silent: a no-function allele times N is still 0. A functional allele
    needs a counted copy number (*1x3); a bare xN on a functional allele is unquantified,
    so it is not scored.
    '''
    m = re.fullmatch(r'(\*\d+)(?:x(\d+|N))?', allele)
    if not m:
        return None
    base, copies = m.group(1), m.group(2)
    if base not in CYP2D6_ACTIVITY:
        return None
    activity = CYP2D6_ACTIVITY[base]
    if copies is None:
        return activity
    if activity == 0.0:
        return 0.0
    if copies == 'N' or int(copies) < 2:
        return None
    return activity * int(copies)


def cyp2d6_phenotype(diplotype):
    '''CYP2D6 diplotype -> activity score + Caudle 2020 phenotype bin, or Indeterminate.

    Diplotype string format: '*1/*4' or '*4xN/*10' or '*2x3/*17'.
    '''
    pair = _split_diplotype(diplotype)
    if pair is None:
        return _indeterminate('expected two alleles written like *1/*4', diplotype=diplotype)
    scores = [_cyp2d6_allele(a) for a in pair]
    unscored = [a for a, s in zip(pair, scores) if s is None]
    if unscored:
        return _indeterminate('allele not in the table or copy number not counted: '
                              + ', '.join(unscored), diplotype=diplotype)
    total = sum(scores)
    if total == 0:
        phenotype = 'Poor Metabolizer'
    elif total < 1.25:
        phenotype = 'Intermediate Metabolizer'
    elif total <= 2.25:
        phenotype = 'Normal Metabolizer'
    else:
        phenotype = 'Ultrarapid Metabolizer'
    return {'status': 'ok', 'diplotype': diplotype, 'activity_score': total, 'phenotype': phenotype}


def cyp2c19_phenotype(diplotype):
    '''CYP2C19 diplotype -> CPIC phenotype from allele function, or Indeterminate.

    *1/*17 Rapid, *17/*17 Ultrarapid, *2/*17 and *1/*2 Intermediate, *2/*2 Poor.
    '''
    pair = _split_diplotype(diplotype)
    if pair is None:
        return _indeterminate('expected two alleles written like *1/*2', diplotype=diplotype)
    functions = [CYP2C19_FUNCTION.get(a) for a in pair]
    unknown = [a for a, f in zip(pair, functions) if f is None]
    if unknown:
        return _indeterminate('allele not in the table: ' + ', '.join(unknown), diplotype=diplotype)
    n_none = functions.count('none')
    n_increased = functions.count('increased')
    if n_none == 2:
        phenotype = 'Poor Metabolizer'
    elif n_none == 1:
        phenotype = 'Intermediate Metabolizer'
    elif n_increased == 1:
        phenotype = 'Rapid Metabolizer'
    elif n_increased == 2:
        phenotype = 'Ultrarapid Metabolizer'
    else:
        phenotype = 'Normal Metabolizer'
    return {'status': 'ok', 'diplotype': diplotype, 'phenotype': phenotype}


def cyp2c9_phenotype(diplotype):
    '''CYP2C9 diplotype -> activity score and CPIC phenotype, or Indeterminate.'''
    pair = _split_diplotype(diplotype)
    if pair is None:
        return _indeterminate('expected two alleles written like *1/*3', diplotype=diplotype)
    scores = [CYP2C9_ACTIVITY.get(a) for a in pair]
    unknown = [a for a, s in zip(pair, scores) if s is None]
    if unknown:
        return _indeterminate('allele not in the table: ' + ', '.join(unknown), diplotype=diplotype)
    total = sum(scores)
    if total >= 2.0:
        phenotype = 'Normal Metabolizer'
    elif total >= 1.0:
        phenotype = 'Intermediate Metabolizer'
    else:
        phenotype = 'Poor Metabolizer'
    return {'status': 'ok', 'diplotype': diplotype, 'activity_score': total, 'phenotype': phenotype}


def dpyd_activity(allele_a, allele_b, all_table_variants_called=False):
    '''CPIC DPYD gene activity score from the two alleles, or Indeterminate.

    allele_a and allele_b are the variants each allele carries, one list per allele
    ([] is a reference allele; ['c.1905+1G>A'] is a het *2A on one allele). Each allele
    takes the lowest activity of the variants it carries, and the gene score is the sum
    of the two alleles. Phase matters, so a caller who cannot say which variants share an
    allele gets no score.

    all_table_variants_called must be True: the caller states that every variant in
    DPYD_ACTIVITY was genotyped and called (no missing or no-call). Without it an empty
    list would be indistinguishable from "not tested", so it is refused.

    Returns an activity score and a CPIC phenotype group only. It gives no dose and no
    drug advice: the action for a score is in the current CPIC guideline for each drug,
    and a person must apply it.
    '''
    if all_table_variants_called is not True:
        return _indeterminate('every variant in the table must be called before a score is given')
    alleles = []
    for allele in (allele_a, allele_b):
        if not isinstance(allele, (list, tuple)):
            return _indeterminate('each allele is a list of variant names; use [] for a reference allele')
        unknown = [v for v in allele if v not in DPYD_ACTIVITY]
        if unknown:
            return _indeterminate('variant not in the table: ' + ', '.join(map(str, unknown)))
        alleles.append(min([DPYD_ACTIVITY[v] for v in allele], default=1.0))
    score = sum(alleles)
    if score >= 2.0:
        phenotype = 'Normal Metabolizer (for the variants in this table only)'
    elif score >= 1.0:
        phenotype = 'Intermediate Metabolizer'
    else:
        phenotype = 'Poor Metabolizer'
    return {'status': 'ok', 'allele_activity': alleles, 'gene_activity_score': score,
            'phenotype': phenotype,
            'note': 'Research category only. The action for this score is in the current CPIC '
                    'DPYD guideline for the specific drug; apply it with a clinician.'}


def clinpgx_clinical_annotations(gene_symbol):
    '''ClinPGx clinical annotations for a gene; ClinPGx level 1A/1B/2A/2B/3/4.

    Sends only a public gene symbol to ClinPGx, never a genotype.
    '''
    import requests
    r = requests.get(f'{CLINPGX}/data/clinicalAnnotation',
                     params={'view': 'base', 'location.genes.symbol': gene_symbol},
                     timeout=30)
    r.raise_for_status()
    return r.json().get('data', [])


def cpic_guidelines(gene_symbol):
    '''CPIC guideline annotations for a gene via the ClinPGx API (public gene symbol only).'''
    import requests
    r = requests.get(f'{CLINPGX}/data/guidelineAnnotation',
                     params={'view': 'base', 'relatedGenes.symbol': gene_symbol, 'source': 'CPIC'},
                     timeout=30)
    r.raise_for_status()
    return r.json().get('data', [])


def hla_pgx_screen(hla_alleles_4field):
    '''Check 4-field HLA alleles against the established PGx table of drug-risk alleles.

    Critical: requires 4-field resolution. B*57:01 (abacavir risk) vs B*57:03 (no risk).
    HLA-B*35:02 (minocycline DILI) vs B*35:01 (TMP-SMX DILI) -- different drugs.
    '''
    pgx_alleles = {
        'B*57:01': {'drug': 'Abacavir', 'reaction': 'HSS', 'population': 'All (5-8% NFE)',
                    'or': 100, 'cite': 'Mallal 2002 Lancet (case-control)'},
        'B*15:02': {'drug': 'Carbamazepine/oxcarbazepine', 'reaction': 'SJS/TEN',
                    'population': 'Han Chinese, Thai, Malay, Indian', 'or': 2500,
                    'cite': 'Chung 2004 Nature; FDA black-box 2007'},
        'A*31:01': {'drug': 'Carbamazepine', 'reaction': 'DRESS/SJS', 'population': 'EUR, Japanese',
                    'or': 12, 'cite': 'McCormack 2011 NEJM'},
        'B*58:01': {'drug': 'Allopurinol', 'reaction': 'SJS/TEN', 'population': 'Han Chinese, Korean, Thai',
                    'or': 580, 'cite': 'Hung 2005 PNAS'},
        'B*13:01': {'drug': 'Dapsone', 'reaction': 'DDS', 'population': 'Han Chinese, SE Asian',
                    'cite': 'Zhang 2013 NEJM'},
        'B*35:02': {'drug': 'Minocycline', 'reaction': 'DILI', 'population': 'All',
                    'cite': 'Urban 2017; NOT *35:01'},
        'B*35:01': {'drug': 'TMP-SMX', 'reaction': 'DILI', 'population': 'African American',
                    'cite': 'Li 2021 Hepatology'},
        'B*14:01': {'drug': 'TMP-SMX', 'reaction': 'DILI', 'population': 'European American',
                    'cite': 'Li 2021'},
        'B*15:13': {'drug': 'Phenytoin', 'reaction': 'SJS', 'population': 'Malaysian',
                    'cite': 'Chang 2017'},
    }
    matches = []
    not_screened = []
    for allele in hla_alleles_4field:
        normalized = str(allele).replace('HLA-', '').strip()
        if not re.fullmatch(r'[A-Z]+\*\d{2,3}:\d{2,3}[A-Z]?', normalized):
            not_screened.append({'allele': allele, 'reason': 'not a 4-digit (two-field) allele'})
        elif normalized in pgx_alleles:
            matches.append({'allele': allele, **pgx_alleles[normalized]})
    # An allele that is not in the table is "not screened", never "no risk": the table
    # lists a few well-known associations, not every allele that matters.
    return {'matches': matches, 'not_screened': not_screened,
            'note': 'An allele with no match is not shown to be safe; this table is a short list.'}


if __name__ == '__main__':
    import sys

    print('Research use only; invented example genotypes below.')
    print('\n=== CYP2D6 phenotype examples (Caudle 2020) ===')
    for dip in ['*1/*1', '*1/*4', '*4/*4', '*1/*10', '*4xN/*10', '*1xN/*4', '*2x3/*4', '*1/*99']:
        result = cyp2d6_phenotype(dip)
        print(f"  {dip:12s} AS={result.get('activity_score', 'n/a')}  {result['phenotype']}")

    print('\n=== CYP2C19 ===')
    for dip in ['*2/*17', '*1/*17', '*2/*2']:
        print(f"  {dip:12s} {cyp2c19_phenotype(dip)['phenotype']}")

    print('\n=== DPYD activity score (alleles given explicitly; not a dose) ===')
    het = dpyd_activity(['c.1905+1G>A'], [], all_table_variants_called=True)
    hom = dpyd_activity(['c.2846A>T'], ['c.2846A>T'], all_table_variants_called=True)
    empty = dpyd_activity([], [])
    print(f"  Het *2A:    AS={het['gene_activity_score']}  {het['phenotype']}")
    print(f"  Hom D949V:  AS={hom['gene_activity_score']}  {hom['phenotype']}")
    print(f"  Not stated: {empty['phenotype']} ({empty['reason']})")

    print('\n=== HLA PGx screen example ===')
    screen = hla_pgx_screen(['HLA-B*57:01', 'HLA-A*02:01', 'HLA-B*15:02', 'HLA-B*57'])
    for h in screen['matches']:
        print(f"  {h['allele']}: {h['drug']} -- {h['reaction']} ({h.get('or', '?')}x OR; {h['cite']})")
    for n in screen['not_screened']:
        print(f"  {n['allele']}: not screened ({n['reason']})")

    if '--live' in sys.argv:
        print('\n=== ClinPGx clinical annotations for CYP2D6 (first 5; sends the gene symbol only) ===')
        for ann in clinpgx_clinical_annotations('CYP2D6')[:5]:
            drug = ann['relatedChemicals'][0]['name'] if ann.get('relatedChemicals') else '?'
            level = (ann.get('levelOfEvidence') or {}).get('term', '?')
            print(f"  CYP2D6 + {drug}: Level {level}")
