# Provenance and credits: Computational Fluid Dynamics

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from Scientific Agent Skills by K-Dense Inc. (BSD-3-Clause, MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): `K-Dense-AI/scientific-agent-skills`, `skills/openpiv` | commit `c21d13b3cc28`, taken 2026-12-01 | BSD-3-Clause; Copyright (c) 2025 K-Dense Inc. (the skill's front matter names BSD-3-Clause and its author OpenPIV Team; the repository's LICENSE.md, under MIT, carries this copyright line) | K-Dense Inc.; people: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel, Aubrey M. Brueckner, OpenPIV Team | code, text: skills/openpiv at c21d13b: its SKILL.md, rewritten as this item's references/piv-comparison.md | `references/piv-comparison.md` |  |
| [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): `K-Dense-AI/scientific-agent-skills`, `skills/fluidsim` | commit `c21d13b3cc28`, taken 2026-12-01 | MIT (the skill's own licence is MIT and applies to the skill text only; the FluidSim library is published under CeCILL-2.1 and none of it is bundled); Copyright (c) 2025 K-Dense Inc. | K-Dense Inc.; people: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel, Aubrey M. Brueckner | text: skills/fluidsim at c21d13b: the required workflow of its SKILL.md, rewritten as this item's references/fluidsim.md | `references/fluidsim.md` |  |

How each source asks to be cited:

- [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.

Changes for Biorouter: Made by the Baranzini Lab (Wanjun Gu, UCSF). SKILL.md, verification-and-validation.md, mesh-and-wall-treatment.md, hemodynamics.md and the scripts are written for Biorouter. references/piv-comparison.md is rewritten from the K-Dense openpiv skill (call sequence kept, runner script and advanced-algorithms page left out, comparison with simulation added) and references/fluidsim.md from the K-Dense fluidsim skill (workflow only; its scripts, solver registry and installation notes left out).

## References

- Procedure for estimation and reporting of uncertainty due to discretization in CFD applications, by Ismail B. Celik, Urmila Ghia, Patrick J. Roache, Christopher J. Freitas, Hugh Coleman and Peter E. Raad: the three-grid GCI implemented in scripts/gci.py. Note: cited as the source of the method; no text taken. Cite: Ismail B. Celik, Urmila Ghia, Patrick J. Roache, Christopher J. Freitas, Hugh Coleman and Peter E. Raad. Procedure for estimation and reporting of uncertainty due to discretization in CFD applications. Journal of Fluids Engineering 130(7), 078001 (2008).
- ASME V&V 20-2009, by American Society of Mechanical Engineers: the validation-uncertainty framework summarised in references/verification-and-validation.md. Note: cited as the standard; no text taken. Cite: ASME V&V 20-2009. Standard for Verification and Validation in Computational Fluid Dynamics and Heat Transfer. American Society of Mechanical Engineers.
- ASME V&V 40-2018, by American Society of Mechanical Engineers: the risk-informed credibility framework named for medical-device models. Note: cited as the standard; no text taken. Cite: ASME V&V 40-2018. Assessing Credibility of Computational Modeling through Verification and Validation: Application to Medical Devices. American Society of Mechanical Engineers.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: wrote and adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT AND BSD-3-Clause.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
