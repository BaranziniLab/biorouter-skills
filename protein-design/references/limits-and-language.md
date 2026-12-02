# Thresholds, their sources, and the wording of the limits

Use the numbers below as the literature's conventions, not as laws. Quote the source when you
apply one. Where no threshold is given, report the value and compare it with your controls and
with reference proteins. The table is condensed from the binder gauntlet skill in the
Anthropic life-sciences repository (Apache-2.0); each source is cited there as listed here, and
the person should check a mark against the paper before quoting it as exact.

## Complex re-prediction (A1, A4)

| Quantity | Convention | Source |
|---|---|---|
| AlphaFold2 interface pAE, with a target template and initial guess | below 10 gave sharply higher experimental success; used as the pass mark in RFdiffusion's in silico success definition. The mark is calibrated for that setup only; for other predictors report the value beside the controls instead of applying 10 | Bennett and colleagues, Nature Communications 2023; Watson and colleagues (RFdiffusion), Nature 2023 |
| ipSAE (interface-restricted pTM from the PAE matrix) | higher is better; performance varies by target and is best combined with physics descriptors | Dunbrack, bioRxiv 2025; Overath and colleagues, bioRxiv 2025 |
| ipTM | a binder or non-binder indicator that does not correlate with affinity | Pacesa and colleagues (BindCraft), Nature 2025; Cotet and colleagues, bioRxiv 2025 |
| DockQ between two models of one complex | 0.80 or above high, 0.49 or above medium, 0.23 or above acceptable | Basu and Wallner, PLoS One 2016 |
| Binder RMSD, predicted complex against design | about 1 to 2 Angstrom is what solved de novo complexes achieve against their design models | Bennett 2023; Gainza and colleagues, Nature 2023; Pacesa 2025; Cao and colleagues, Nature 2022 |

## Monomer (A2, B6)

| Quantity | Convention | Source |
|---|---|---|
| Monomer pLDDT | above 80 | Watson 2023 |
| Monomer RMSD to design | below 1 Angstrom (RFdiffusion); bound against unbound binder RMSD below 3.5 Angstrom (BindCraft filter) | Watson 2023; Pacesa 2025 |
| Typical de novo miniprotein stability | melting temperature above 70 C, often above 90 C | Chevalier and colleagues 2017; Cao and colleagues 2020; Rocklin and colleagues 2017 |

## Interface physics (A11), for orientation

BindCraft's default filters: shape complementarity above 0.60, more than 3 interface hydrogen
bonds, fewer than 4 unsatisfied buried polar atoms at the interface, binder surface
hydrophobicity below 35 percent. Check the inequality against the tool's own default filter
file before quoting. Rosetta-type energy filtering discriminated worse than AlphaFold2 pAE in
Bennett 2023.

## What the filters buy, and what they do not

- Confidence-based filtering raised wet-lab success roughly an order of magnitude over
  physics-only filtering (Bennett 2023; Watson 2023).
- They are enrichers, not affinity predictors; in the Adaptyv EGFR competition no ranking
  metric correlated significantly with measured KD (Cotet and colleagues 2025).
- No published evidence known to the source guide shows that molecular dynamics improves hit
  rates beyond these filters; use it as a red-flag screen.

## Developability references

Antibody flag sets (Jain 2017; Raybould 2019, Therapeutic Antibody Profiler) are for orientation
only. Spatial aggregation propensity: Chennamsetty 2009; Lauer 2012. Aggregation and solubility
predictors: Aggrescan3D, CamSol, Protein-Sol, NetSolP, TANGO (check each licence and each
service's data terms before use). Liability ranking: Lu and colleagues, mAbs 2019; Sydow and
colleagues 2014: Asn-Gly is by far the most labile deamidation motif, Asp-Gly the most labile
isomerisation motif. Immunogenicity consensus: Jawa and colleagues, Frontiers in Immunology 2020.
Size and clearance: proteins well below albumin size are filtered by the kidney; half-life is
set by format.

## Wording of the limits (use verbatim or close to it)

On binding evidence:

- "Every number in the binding sections is a structure predictor's opinion. The predictors used
  in design and here were trained on the same public structure database, so their agreement is
  correlated evidence, not independent replication."
- "The controls show the pipeline is not trivially fooled, that it separates a known binder
  from scrambled and decoy sequences, not that these designs bind."
- "Published calibration says confidence filters of this kind raise wet-lab hit rates and do
  not predict affinity or rank binders by strength."
- "A design confidently predicted in a pose other than the designed one has failed this check
  even if its confidence is high."
- If a consensus rule was used to select designs: "Because this rule was used for selection,
  it is part of the objective for the final set and no longer an independent check."

On developability:

- "There is no validated computational developability gauntlet for de novo miniproteins;
  antibody flag sets are calibrated on antibodies and do not transfer. Values are shown against
  reference proteins for orientation, not as pass or fail."
- "Solubility, expression, aggregation, stability and protease resistance are measured
  properties; the descriptors here flag risks and cannot clear them."
- "Pharmacokinetics is determined mainly by size and format at this scale, not by sequence; no
  pharmacokinetics is predicted here beyond the format note."
- "Immunogenicity risk has a computable part and parts that are not computable; the decisive
  assessments are in vitro and clinical."

On scope:

- "In silico results are not binding. Nothing here shows that any design folds, expresses,
  binds or is safe. The not-checked list is everything this work does not cover; absence from
  the flag lists is not evidence of absence."
- "This is research planning and not a screening verdict. Sequences and orders are screened by
  the synthesis provider and the institution's biosafety process, and the result is theirs."
