"""Input checks for SNP-array genotype lines, before any star allele is called.

Rules R3 to R8, R11 and the R9 and R10 limit statements of references/array-input-rules.md, on in-memory text lines.
Research use only. It reads no file, sends nothing, prints no genotype, and never
returns "normal" for a missing read: anything it cannot trust is Indeterminate.

The rules follow the input handling of the ClawBio pharmgx-reporter skill (Manuel Corpas
and contributors, MIT, commit aff1e26a51ef). No ClawBio code is copied: this module is written
for Biorouter by the Baranzini Lab (Wanjun Gu, UCSF). Apache-2.0.
"""
import csv
import io

INDETERMINATE = 'Indeterminate'
BASES = frozenset('ACGT')
MISSING = frozenset({'', '-', '--', '0', '00', '0 0', '.', './.', 'NA', 'NN'})
HEMIZYGOUS_OK = frozenset({'X', 'Y', 'MT', 'M'})
COMPLEMENT = {'A': 'T', 'T': 'A', 'C': 'G', 'G': 'C'}

# Build panel, checked against Ensembl (GRCh38 and GRCh37 REST) on 2026-12-01.
BUILD_PANEL = {
    'rs4244285': ('10', {'GRCh37': 96541616, 'GRCh38': 94781859}),
    'rs3892097': ('22', {'GRCh37': 42524947, 'GRCh38': 42128945}),
    'rs1799853': ('10', {'GRCh37': 96702047, 'GRCh38': 94942290}),
    'rs9923231': ('16', {'GRCh37': 31107689, 'GRCh38': 31096368}),
    'rs1801133': ('1', {'GRCh37': 11856378, 'GRCh38': 11796321}),
}


def _chrom(value):
    text = str(value or '').strip()
    if text.lower().startswith('chr'):
        text = text[3:]
    return text.upper()


def normalise_call(raw, chrom='1'):
    """Return (alleles, reason). alleles is a sorted tuple of A/C/G/T, or None with a reason."""
    text = str(raw if raw is not None else '').strip().upper()
    if text in MISSING:
        return None, 'no-call'
    letters = text.replace(' ', '').replace('/', '').replace('|', '')
    if any(ch == '-' or ch == '0' for ch in letters):
        return None, 'partial-call'
    if not letters or any(ch not in BASES for ch in letters):
        return None, 'not-a-base-call'
    if len(letters) == 1:
        if _chrom(chrom) in HEMIZYGOUS_OK:
            return (letters,), None
        return None, 'partial-call'
    if len(letters) == 2:
        return tuple(sorted(letters)), None
    return None, 'unexpected-length'


def is_palindromic(a, b):
    """True when the two alleles are complements (A/T or C/G): the strand cannot be read from a genotype."""
    return COMPLEMENT.get(a) == b


def check_alleles(alleles, ref, alt):
    """None when every allele belongs to the table's two alleles, else the reason."""
    if not set(alleles) <= {ref, alt}:
        return 'allele-not-in-table (strand, build or table problem)'
    return None


def parse_lines(lines, fmt):
    """Parse text lines of a 23andme, ancestry or myheritage file into {rsid: record}.

    A record is {'chrom', 'pos', 'calls': [raw genotype, ...]}; a repeated rsID keeps every call.
    """
    records = {}
    body = [ln for ln in lines if not ln.lstrip().startswith('#') and ln.strip()]
    if fmt == '23andme':
        rows = (ln.rstrip('\r\n').split('\t') for ln in body)
        parsed = ((r[0], r[1], r[2], r[3]) for r in rows if len(r) >= 4)
    elif fmt == 'ancestry':
        rd = csv.DictReader(io.StringIO('\n'.join(body)), delimiter='\t')
        parsed = ((r.get('rsid', ''), r.get('chromosome', ''), r.get('position', ''),
                   (r.get('allele1') or '').strip() + (r.get('allele2') or '').strip()) for r in rd)
    elif fmt == 'myheritage':
        rd = csv.DictReader(io.StringIO('\n'.join(body)))
        parsed = []
        for r in rd:
            r = {(k or '').lower(): v for k, v in r.items()}
            parsed.append((r.get('rsid', ''), r.get('chromosome', ''), r.get('position', ''), r.get('result', '')))
    else:
        raise ValueError('unknown format %r: stop and ask for the layout (rule R1)' % fmt)
    for rsid, chrom, pos, call in parsed:
        rsid = (rsid or '').strip()
        if not rsid.startswith('rs'):
            continue  # vendor ids such as i7001234 are not rsIDs (rule R6)
        try:
            pos = int(str(pos).strip())
        except ValueError:
            pos = 0
        rec = records.setdefault(rsid, {'chrom': _chrom(chrom), 'pos': pos, 'calls': []})
        rec['calls'].append((call or '').strip())
    return records


def detect_build(records):
    """'GRCh37', 'GRCh38', 'unknown_build' (no match or a tie) or None (no usable position)."""
    votes = {'GRCh37': 0, 'GRCh38': 0}
    checked = 0
    for rsid, (chrom, positions) in BUILD_PANEL.items():
        rec = records.get(rsid)
        if not rec or rec['pos'] <= 0:
            continue
        checked += 1
        if rec['chrom'] and rec['chrom'] != chrom:
            continue
        for build, pos in positions.items():
            if rec['pos'] == pos:
                votes[build] += 1
    if checked == 0:
        return None
    best = max(votes, key=votes.get)
    other = min(votes.values())
    if votes[best] == 0 or votes[best] == other:
        return 'unknown_build'
    return best


def snp_status(record, ref, alt, strand_confirmed=False):
    """Status of one panel SNP: {'status': 'called'|'indeterminate'|'not_tested', ...}.

    A homozygous call at an A/T or C/G SNP does not show its strand (rule R7), so it stays
    Indeterminate unless the caller states the strand was confirmed.
    """
    if record is None:
        return {'status': 'not_tested', 'reason': 'absent from the file'}
    calls = {normalise_call(c, record['chrom'])[0] for c in record['calls']}
    if len(record['calls']) > 1 and len(calls) > 1:
        return {'status': 'indeterminate', 'reason': 'conflicting rows for the same rsID'}
    alleles, reason = normalise_call(record['calls'][0], record['chrom'])
    if alleles is None:
        return {'status': 'indeterminate', 'reason': reason}
    mismatch = check_alleles(alleles, ref, alt)
    if mismatch:
        return {'status': 'indeterminate', 'reason': mismatch}
    homozygous = len(set(alleles)) == 1
    if is_palindromic(ref, alt) and homozygous and not strand_confirmed:
        return {'status': 'indeterminate', 'reason': 'palindromic SNP: strand cannot be read from the letters'}
    return {'status': 'called', 'alleles': alleles}


# Rules R9 and R10 are stated, not checked: a chip cannot see these alleles or phase.
GENE_LIMITS = (
    'CYP2D6: deletion, duplication and hybrid alleles are not assessable from SNP calls (R9)',
    'UGT1A1: the *28 TA repeat is not assessable from SNP calls (R9)',
    'CYP3A5: the *7 insertion is not assessable from SNP calls (R9)',
    'Any gene: phase of two heterozygous variants is not known from array data (R10)',
)
READ_BUT_LIMITED = 'panel SNPs read; structural alleles and phase not assessable; not a clear result'


def gene_status(gene_snps, records, panel, strand_confirmed=False):
    """Rule R11. panel maps rsid -> (ref, alt) for the gene's SNPs. Never returns normal for a gap."""
    if not gene_snps:
        return {'gene_status': INDETERMINATE, 'tested': '0 of 0',
                'reasons': {'snps': 'empty SNP list: nothing was read, so nothing can be called'}}
    results = {rsid: snp_status(records.get(rsid), *panel[rsid], strand_confirmed=strand_confirmed) for rsid in gene_snps}
    called = [r for r, v in results.items() if v['status'] == 'called']
    bad = {r: v['reason'] for r, v in results.items() if v['status'] != 'called'}
    if bad:
        return {'gene_status': INDETERMINATE, 'tested': '%d of %d' % (len(called), len(gene_snps)),
                'reasons': bad}
    return {'gene_status': READ_BUT_LIMITED, 'tested': '%d of %d' % (len(called), len(gene_snps)),
            'reasons': {}}


def data_quality_block(lines, fmt, gene_snps_by_gene=None, panel=None):
    """The block every output starts with (rule R13). Contains counts and reasons, never genotypes."""
    records = parse_lines(lines, fmt)
    build = detect_build(records)
    block = {'format': fmt, 'rows_read': len(records), 'build': build or 'not asserted',
             'all_genes_withheld': build == 'unknown_build', 'gene_limits': list(GENE_LIMITS),
             'genes': {}}
    for gene, snps in (gene_snps_by_gene or {}).items():
        if build == 'unknown_build':
            block['genes'][gene] = {'gene_status': INDETERMINATE, 'tested': 'withheld',
                                    'reasons': {'build': 'coordinates match neither GRCh37 nor GRCh38'}}
        else:
            block['genes'][gene] = gene_status(snps, records, panel)
    return block
