# Provenance and credits: Cancer Genomics

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `clinical-databases/somatic-signatures` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: clinical-databases/somatic-signatures at d91ed3d, as this item's somatic-signatures/SKILL.md, somatic-signatures/examples/mutsig_fitting.R, somatic-signatures/examples/sigprofiler_analysis.py and 1 more file | `somatic-signatures/SKILL.md`, `somatic-signatures/examples/mutsig_fitting.R`, `somatic-signatures/examples/sigprofiler_analysis.py`, `somatic-signatures/usage-guide.md` |  |
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `clinical-databases/tumor-mutational-burden` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: clinical-databases/tumor-mutational-burden at d91ed3d, as this item's tumor-mutational-burden/SKILL.md, tumor-mutational-burden/examples/tmb_calculation.py and tumor-mutational-burden/usage-guide.md | `tumor-mutational-burden/SKILL.md`, `tumor-mutational-burden/examples/tmb_calculation.py`, `tumor-mutational-burden/usage-guide.md` |  |
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `clinical-databases/msi-detection` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: clinical-databases/msi-detection at d91ed3d, as this item's msi-detection/SKILL.md, msi-detection/examples/msi_detection.sh and msi-detection/usage-guide.md | `msi-detection/SKILL.md`, `msi-detection/examples/msi_detection.sh`, `msi-detection/usage-guide.md` |  |

Changes for Biorouter: Written for Biorouter: gene-fusion-detection, driver-gene-detection and clonal-architecture, each with its example script and tests. somatic-signatures, tumor-mutational-burden and msi-detection came from the former clinical-databases bundle unchanged except for the front matter name and the paths they refer to. msi-detection/examples/msi_detection.sh writes only into its own new output folder and validates its sample id and thread count (examples/test_msi_validation.sh, written for Biorouter by the Baranzini Lab, Apache-2.0, holds those checks), and somatic-signatures/examples/mutsig_fitting.R builds its 96 context names for 96 rows.

Maintained in this repository: the copy is not resynced from its source.

## Written for Biorouter

### somatic-signatures (`cancer-genomics-somatic-signatures`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:clinical-databases/somatic-signatures`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### tumor-mutational-burden (`cancer-genomics-tumor-mutational-burden`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:clinical-databases/tumor-mutational-burden`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### msi-detection (`cancer-genomics-msi-detection`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:clinical-databases/msi-detection`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

Files written for Biorouter in this component:

- `msi-detection/examples/test_msi_validation.sh`: shell tests, written for Biorouter on 2026-12-01, that hold the output folder, sample id and thread checks of msi_detection.sh to exit 2 before any tool runs, on invented values. In-house, Apache-2.0.

### gene-fusion-detection (`cancer-genomics-gene-fusion-detection`)

Made by the Baranzini Lab (Wanjun Gu, UCSF).

Original work of the Baranzini Lab.

Licence: Apache-2.0. Status: active. Note: written for Biorouter from the tools' own published methods and documentation; no text is copied from them.

References: STAR-Fusion, by Brian J. Haas and co-authors. Cite: Haas BJ et al. Accuracy assessment of fusion transcript detection via read-mapping and de novo fusion transcript assembly-based methods. Genome Biology 20, 213 (2019); Arriba, by Sebastian Uhrig and co-authors. Cite: Uhrig S et al. Accurate and efficient detection of gene fusions from RNA sequencing data. Genome Research 31, 448 (2021).

### driver-gene-detection (`cancer-genomics-driver-gene-detection`)

Made by the Baranzini Lab (Wanjun Gu, UCSF).

Original work of the Baranzini Lab.

Licence: Apache-2.0. Status: active. Note: written for Biorouter from the tools' own published methods and documentation; no text is copied from them.

References: dNdScv, by Iñigo Martincorena and co-authors. Cite: Martincorena I et al. Universal patterns of selection in cancer and somatic tissues. Cell 171, 1029 (2017); OncodriveFML, by Loris Mularoni and co-authors. Cite: Mularoni L et al. OncodriveFML: a general framework to identify coding and non-coding regions with cancer driver mutations. Genome Biology 17, 128 (2016); MutSigCV, by Michael S. Lawrence and co-authors. Cite: Lawrence MS et al. Mutational heterogeneity in cancer and the search for new cancer-associated genes. Nature 499, 214 (2013).

### clonal-architecture (`cancer-genomics-clonal-architecture`)

Made by the Baranzini Lab (Wanjun Gu, UCSF).

Original work of the Baranzini Lab.

Licence: Apache-2.0. Status: active. Note: written for Biorouter from the tools' own published methods and documentation; no text is copied from them.

References: PyClone-VI, by Sierra Gillis and Andrew Roth. Cite: Gillis S, Roth A. PyClone-VI: scalable inference of clonal population structures using whole genome data. BMC Bioinformatics 21, 571 (2020); MOBSTER, by Giulio Caravagna and co-authors. Cite: Caravagna G et al. Subclonal reconstruction of tumors by using machine learning and population genetics. Nature Genetics 52, 898 (2020); Neutral tail in the VAF distribution, by Marc J. Williams and co-authors. Cite: Williams MJ et al. Identification of neutral tumor evolution across cancer types. Nature Genetics 48, 238 (2016).

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: wrote the fusion, driver gene and clonal architecture guides and packaged the bundle for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
