# qPCR relative quantification

Biorouter-written. `scripts/qpcr.py` has three subcommands: `efficiency`, `ddct` (also Pfaffl) and `genorm`.

## Order of work

1. **Efficiency.** Fit Cq against log10 template from a dilution series (`qpcr.py efficiency`). `E = 10^(-1/slope) - 1`; a slope of -3.32 is 100 percent. The result is about that template and primer pair. Convention flags: 5 or more levels spanning at least 3 log10 units, r squared at least 0.98, efficiency 0.90 to 1.10, replicate SD under 0.5 Cq. An efficiency above 1.10 usually means inhibition in the concentrated end of the series, not better-than-perfect amplification: look at the levels table and drop the inhibited end with a stated reason.
2. **Reference genes.** Never assume one is stable. Run `qpcr.py genorm` on 3 or more candidates over the real samples. M below 0.5 in homogeneous samples (below 1.0 in heterogeneous ones) and `V(n/n+1)` below 0.15 are the method authors' rules of thumb, printed as guides. Under about 8 samples the ranking is unstable. NormFinder, which separates within-group and between-group variation, is not implemented; use it when groups differ in ways the genes might track, and report its settings.
3. **Relative expression** (`qpcr.py ddct`). Technical replicates are averaged per sample and gene; the **sample** is the biological replicate. With several reference genes the script uses the mean Cq (equal efficiencies assumed for them). Two bases:
   - `--assume-doubling` gives `2^-ddCq` and writes "assumed doubling, not measured" into the result.
   - measured efficiencies (`--efficiency-target`, `--efficiency-reference`, fractions) give the Pfaffl ratio `E_t^(Cq_t,control - Cq_t,sample) / E_r^(Cq_r,control - Cq_r,sample)`, with the control mean Cq as the calibrator.
   One of the two must be chosen; the script has no default.
4. **Statistics.** On the natural log of the efficiency-corrected ratio, one value per biological replicate: Welch interval and test between groups, shown only with 3 or more replicates in the group and the control. Fold changes and intervals are exponentiated. The test is two-sided and unadjusted; several targets or groups need a stated plan or an adjustment.

## What stops the run, and what is flagged

- A sample missing a Cq for the target or a reference stops the run (nothing is imputed). An "Undetermined" or text Cq stops it as a non-number: decide the cut-off for the assay (a Cq at which the assay is no longer quantifiable) and recode before running, and report how many wells were affected.
- Flagged, as conventions: a technical SD above 0.5 Cq, a Cq above 35 (confirm the assay's own limit of detection and quantification), and a reference gene whose mean Cq differs between control and treated by more than 0.5 cycles (the reference moves with the treatment, so it cannot normalise it).

## MIQE 2.0 reporting checklist

Bustin et al. published the MIQE guidelines in 2009 and revised them as MIQE 2.0 in 2025. Use the current text from the publisher as the authority; this table is a working list of what a methods section and a supplement should carry, organised by what the scripts can and cannot supply. It does not reproduce the guideline.

| Item | Supplied by | Note |
| --- | --- | --- |
| Experimental design: groups, biological replicates, how replicates were defined, randomisation and blinding | you | the unit is the sample column |
| Sample handling, storage, RNA or DNA quantity and integrity, inhibition checks, genomic DNA removal and a no-RT control | you | the script cannot see these |
| Assay: primer or probe sequences or an identifier, amplicon length, specificity evidence (melt curve, sequencing, gel) | you | |
| Cycling conditions, instrument, software and version, the Cq method (threshold or fit) and baseline settings | you | state them for every plate |
| Efficiency per assay, how it was measured, its interval, the r squared and the range | `qpcr.py efficiency` | report the interval |
| Limit of detection and the Cq above which values were not used | you, plus the findings | report how many wells were excluded |
| Reference genes: how chosen, the stability measure and the sample set it was computed on | `qpcr.py genorm` | include the version of any other tool |
| Normalisation method and the formula used | `qpcr.py ddct` | the result carries its basis |
| Statistics: unit, test, scale (log), interval, multiplicity, software | the result | |
| Raw Cq values and the analysis script shared (RDML or a table) | you | the example scripts are the analysis record |

## R equivalents

`NormqPCR`, `ReadqPCR`, `pcr` (Livak and Pfaffl in R) and `qpcR` cover similar ground. Cross-check one dataset against the tool you normally use before trusting a new script.

## References

Bustin SA et al. The MIQE guidelines: minimum information for publication of quantitative real-time PCR experiments. Clin Chem 2009;55:611-622. Bustin SA et al. MIQE 2.0: revision of the minimum information for publication of quantitative real-time PCR experiments guidelines. Clin Chem 2025. Livak KJ, Schmittgen TD. Analysis of relative gene expression data using real-time quantitative PCR and the 2^-ddCT method. Methods 2001;25:402-408. Pfaffl MW. A new mathematical model for relative quantification in real-time RT-PCR. Nucleic Acids Res 2001;29:e45. Vandesompele J et al. Accurate normalization of real-time quantitative RT-PCR data by geometric averaging of multiple internal control genes. Genome Biol 2002;3:research0034. Andersen CL, Jensen JL, Orntoft TF. Normalization of real-time quantitative reverse transcription-PCR data: a model-based variance estimation approach to identify genes suited for normalization. Cancer Res 2004;64:5245-5250. Cited from memory of the literature and not re-read here, the 2025 MIQE 2.0 entry especially; check volume and page details at the publisher before quoting.
