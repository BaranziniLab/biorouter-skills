# Provenance and credits: Bench Assay Analysis

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from ToolUniverse by ToolUniverse team (Shanghua Gao and colleagues; lead Marinka Zitnik) (Apache-2.0).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [ToolUniverse](https://github.com/mims-harvard/ToolUniverse): `mims-harvard/ToolUniverse`, `skills/tooluniverse-dose-response, skills/tooluniverse-drug-synergy, skills/tooluniverse-enzyme-kinetics` | version 1.5.11, taken 2026-12-01 | Apache-2.0; no copyright line: the licence file's appendix reads "Copyright \[2025\] \[ToolUniverse team\]", a template line that names no holder; the repository has no NOTICE file; people: Shanghua Gao is the commit author of 41b0f04 (2026-06-03) on all three guides and of 14c4186 (2026-10-06) on the dose-response and enzyme-kinetics guides | ToolUniverse team (Shanghua Gao and colleagues; lead Marinka Zitnik); people: Shanghua Gao | text: the three guides' SKILL.md files at 23168a5 (dose-response, drug-synergy, enzyme-kinetics), rewritten as this item's references/dose-response.md, references/synergy.md and references/enzyme-kinetics.md: the data-preparation tables, the parameter and mechanism tables and the quality traps; their scripts (fit_dose_response.py, synergy_reference.py, fit_michaelis_menten.py) and test files were read for comparison and no code was taken | `references/dose-response.md`, `references/synergy.md`, `references/enzyme-kinetics.md` |  |

How each source asks to be cited:

- [ToolUniverse](https://github.com/mims-harvard/ToolUniverse): Shanghua Gao, Richard Zhu, Pengwei Sui, Zhenglun Kong, Sufian Aldogom, Yepeng Huang, Ayush Noori, Reza Shamji, Krishna Parvataneni, Theodoros Tsiligkaridis and Marinka Zitnik. Democratizing AI scientists using ToolUniverse. arXiv:2509.23426 (2025).

Changes for Biorouter: SKILL.md, every script under scripts/, the test file, the example data and every reference page except the three adapted ones are new Biorouter text. The three adapted pages (references/dose-response.md, references/synergy.md, references/enzyme-kinetics.md) keep the guides' data-preparation tables, parameter and mechanism tables and traps in new wording and add the profile-likelihood interval, 5PL, fixed plateaus, absolute levels, the parallel-curve comparison, the experiment summary, the noise-based synergy reading, the global inhibition-mechanism comparison and the explicit kcat rules. The guides' ToolUniverse tool calls, database lookups, r-squared gates and thresholds were not kept. The fitters are written for Biorouter: they stop on a bad cell instead of skipping it, report a potency only inside the tested range and take every constant from the command line.

## Ideas

- [Biomni](https://github.com/snap-stanford/biomni), a repository by Biomni Team, Stanford SNAP (Apache-2.0): the map of bench assays worth covering and the failure modes the skill refuses (inventing a concentration or a loading amount, claiming success after a failed fit, labelling a velocity unit as a rate constant, reading a path or URL the model chose); no code or wording taken. Ideas only, no text or code taken: read at the pinned commit as data (biochemistry, immunology, microbiology, pathology and bioengineering tools); the skill's scripts and text are written from the methods literature and share no code with it. Version read: 77488682d7f687486742a19f5177a1ea37cfb698. Cite: Kexin Huang, Serena Zhang, Hanchen Wang, Yuanhao Qu, Yingzhou Lu, Yusuf Roohani and others. Biomni: A General-Purpose Biomedical AI Agent. bioRxiv (2025).

## References

- Guidelines for accurate EC50/IC50 estimation, by J. L. Sebaugh: concentration-response estimation practice. Cite: Sebaugh JL. Pharmaceutical Statistics 2011;10:128-134.
- Dose-response analysis using R, by C. Ritz and colleagues: the drc package, used as the R equivalent. Cite: Ritz C, Baty F, Streibig JC, Gerhard D. PLoS ONE 2015;10:e0146021.
- The five-parameter logistic, by P. G. Gottschalk and J. R. Dunn: the 5PL form and its relation to the 4PL. Cite: Gottschalk PG, Dunn JR. Analytical Biochemistry 2005;343:54-65.
- A simple statistical parameter for use in evaluation and validation of high throughput screening assays, by J.-H. Zhang, T. D. Y. Chung and K. R. Oldenburg: the Z-prime factor. Cite: Zhang JH, Chung TD, Oldenburg KR. Journal of Biomolecular Screening 1999;4:67-73.
- A new mathematical model for relative quantification in real-time RT-PCR, by M. W. Pfaffl: the efficiency-corrected ratio. Cite: Pfaffl MW. Nucleic Acids Research 2001;29:e45.
- Analysis of relative gene expression data using real-time quantitative PCR and the 2^-ddCT method, by K. J. Livak and T. D. Schmittgen: the 2^-ddCq method. Cite: Livak KJ, Schmittgen TD. Methods 2001;25:402-408.
- Accurate normalization of real-time quantitative RT-PCR data by geometric averaging of multiple internal control genes, by J. Vandesompele and colleagues: geNorm. Cite: Vandesompele J et al. Genome Biology 2002;3:research0034.
- The MIQE guidelines and MIQE 2.0, by S. A. Bustin and colleagues: the reporting checklist of the qPCR page. Cite: Bustin SA et al. Clinical Chemistry 2009;55:611-622; and the MIQE 2.0 revision, Clinical Chemistry 2025.
- Modeling of the bacterial growth curve, by M. H. Zwietering and colleagues: the modified Gompertz model. Cite: Zwietering MH, Jongenburger I, Rombouts FM, van 't Riet K. Applied and Environmental Microbiology 1990;56:1875-1881.
- Relationship between the inhibition constant (K1) and the concentration of inhibitor which causes 50 per cent inhibition (I50) of an enzymatic reaction, by Y. Cheng and W. H. Prusoff: the IC50 to Ki conversion. Cite: Cheng Y, Prusoff WH. Biochemical Pharmacology 1973;22:3099-3108.
- Theoretical basis, experimental design, and computerized simulation of synergism and antagonism in drug combination studies, by T.-C. Chou: the combination index. Cite: Chou TC. Pharmacological Reviews 2006;58:621-681.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
