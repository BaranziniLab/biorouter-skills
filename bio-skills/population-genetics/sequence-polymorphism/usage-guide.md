# Sequence polymorphism: usage guide

Written for Biorouter. Research use only.

## A worked run on an invented alignment

```bash
python3 -I "$SKILL_DIR/scripts/polymorphism_basics.py" --input "$SKILL_DIR/examples/invented_alignment.fas"
```

The invented alignment has eight sequences of 20 sites. The panel reports S = 4, six haplotypes, Hd about 0.93, pi about 0.082 per site, Watterson's theta about 0.077 per site and Tajima's D about 0.28. A value that small, from eight sequences, says nothing about selection or demography: the D has a wide null range at this sample size, and no simulation was run. Run `python3 -I "$SKILL_DIR/scripts/self_test.py"` to see the formulas checked against a hand-worked example, a brute-force version and the refusal cases; it prints PASS.

## Questions to settle before a run

| Question | Why |
|---|---|
| Is the file truly aligned and untrimmed? | unequal lengths are refused; trimming changes every statistic |
| Which sequences are ingroup, outgroup and which population? | never inferred from order |
| Is any interval coding, in frame, and which genetic code? | codon methods need it |
| How are gaps and ambiguity handled? | complete deletion and pairwise deletion give different pi and S |
| How many sequences and sites? | quadratic methods (LD, recombination, Fs simulation) need a limit |
| Are the sequences from people? | keep names and paths out of shared reports |

## Reading the panel

- `sites_used` and `sites_excluded` tell you how much of the alignment the numbers describe.
- `Tajima_D` is null with a note when it is undefined (fewer than four sequences, or no segregating site). Do not replace it with zero.
- `Eta` exceeds `S` when a column has more than two alleles.
- Nothing here is a P-value. For one, use a tool that simulates a stated null (DnaSP 6 or a coalescent simulator) and report its settings, including whether recombination was allowed.

## Differences you will meet when comparing tools

- Fu and Li tests depend on a segregating-sites versus mutations setting; two tools can differ for that reason alone.
- Some tools print two forms of F*; name the form.
- Windows with no segregating site: some programs print 0 for Tajima's D, which is undefined.
- A folded site-frequency spectrum excludes multiallelic sites in some tools and bins them in others.
- A per-base diversity from a variant file is not per base unless the callable length is supplied.
