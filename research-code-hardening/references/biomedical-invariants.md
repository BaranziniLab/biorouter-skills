# Biomedical invariants

Part of `research-code-hardening`. Biomedical data carries rules that no numerical library knows. Code that ignores them runs, and returns a table that is shifted by one base, joined on the wrong gene, or corrected for the wrong number of tests. Write each rule that applies as a check, at the boundary (`input-validation-and-contracts.md`) and again on the outputs.

## Quantities with a fixed range or type

| Quantity | Rule to assert |
|---|---|
| p-value, probability, allele frequency, proportion | in [0, 1]; not `NaN` unless the method says it can be (a filtered test is reported missing, not 1) |
| Minor allele frequency | in [0, 0.5] |
| Rows of class probabilities | non-negative and summing to 1 within a derived tolerance |
| Read, UMI and event counts | integers and non-negative; a tool that requires raw counts must not receive normalised values |
| Genotype dosage | in [0, 2] for a diploid biallelic site; genotype codes from a stated set |
| Sizes, lengths, ages, concentrations | strictly positive, or non-negative with the zero case explained |
| Normalised expression (CPM, TPM, FPKM) | non-negative; TPM sums to the same total in every sample (10^6) |
| Fold change | state the base (log2 or natural) and the direction (treated over control); a fold change of exactly 0 or infinity names a zero count |
| Percent against fraction | one convention per column, stated in its name |

Integer counts often arrive as floats (`12.0`), which is fine, or as averaged or estimated values (`12.4`) from a quantification tool, which is not fine for a method that models counts. Check which, and round only where the method documents it.

## Coordinates

| Format | Origin | Interval |
|---|---|---|
| BED | 0-based | half-open, start included and end excluded |
| GTF and GFF | 1-based | closed, both ends included |
| VCF `POS` | 1-based | the position of the first base of `REF` |
| SAM `POS` | 1-based (the binary BAM stores 0-based) | closed |
| pysam and most array code | 0-based | half-open |

- A BED interval and the same region in a GTF differ: BED start equals GTF start minus 1, and the ends are equal. The length is `end - start` in BED and `end - start + 1` in GTF. An off-by-one here shifts every overlap at the boundary and passes any test that uses intervals far from each other.
- Test with intervals that touch (one ends where the next begins), a one-base interval and a zero-length one. In half-open coordinates two touching intervals do not overlap; in closed coordinates they share a base.
- A VCF insertion or deletion is anchored on the base before the change, so its `POS` is not the first changed base.
- A feature on the minus strand reads from its end: a sequence taken from a stranded feature must be reverse-complemented, and "upstream" flips.

## Genome build and names

- Pin the **build** of every coordinate file (GRCh37 or hg19, GRCh38 or hg38, or a non-human assembly), and refuse to combine files whose build is not stated or differs. Coordinates from two builds join without an error and agree by accident.
- Contig names come in styles (`chr1` and `1`, `chrM` and `MT`). Normalise by an explicit map, and fail on a name the map does not know. The mitochondrial sequence of hg19 differs from the one in GRCh37, so a name change is not enough.
- Sort order of contigs (lexicographic `chr1, chr10, chr2` against karyotype order) must match what the tool expects; indexed formats fail silently or slowly otherwise.

## Identifiers

- **Namespace.** Ensembl gene IDs (`ENSG...`), Entrez numbers and HGNC symbols are different spaces. Name the one each table uses and map explicitly. The mapping is often one to many or many to one, so count and report the genes that did not map and the ones that mapped twice.
- **Versions.** An Ensembl ID with a version suffix (`ENSG00000139618.15`) does not equal the same ID without it. Strip the suffix by a stated rule, then check that no two rows now collide.
- **Symbols change** and are reused. Prefer stable IDs as keys and symbols as labels. Spreadsheet software has turned symbols such as `SEPT2` and `MARCH1` into dates; read files as text and check.
- **Sample identifiers.** Every ID in the data matrix is in the sample sheet and the reverse, with no duplicates. Case, whitespace and leading zeros are the usual mismatches.
- **Orientation.** Genes by samples and samples by genes look alike until they are the same size.
- **Sex and other checks against the data.** A recorded sex that disagrees with the sex chromosomes, or a duplicate sample that is not recorded as one, indicates a swap.

## Multiple testing

- The correction uses the **number of tests performed**, not the number left after a look at the results. State it as `m` beside every adjusted p-value.
- A filter before correction is allowed only when it is independent of the test statistic under the null (the filter does not look at the p-value or the effect). Report how many tests it removed.
- `NaN` p-values count as tests that were attempted but not analysed. Say how they were handled; do not let a function silently drop them and shrink `m`.
- Genome-wide thresholds are conventions with a stated basis (about 5e-8 for common variants in a European-ancestry GWAS); use the one for the design, and say which.
- When several outcomes or models are tested per variant or gene, `m` multiplies across them unless the correction is stated per family.

## Tests to write

- A parametrised test over the range rules, with the boundary values (0, 1, just outside) and `NaN`.
- Coordinate tests with touching, single-base and zero-length intervals in each format you convert between, and a round trip (BED to GTF to BED) that returns the input.
- An identifier test that counts unmapped and doubly mapped IDs on a small invented table and asserts the counts.
- A multiple-testing test on invented p-values where the correct adjusted values are computed by hand: for `m = 4` and p-values 0.01, 0.02, 0.03, 0.5, the Benjamini and Hochberg adjusted values are 0.04, 0.04, 0.04 and 0.5.

## What to report

The rules checked, the conventions chosen (coordinate system, build, identifier namespace, `m`), the rows that failed each rule, and the choices a person must confirm because the data does not say.
