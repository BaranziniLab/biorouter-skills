# Provenance and credits: Mechanistic Dynamic Modeling

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from Scientific Agent Skills by K-Dense Inc. (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): `K-Dense-AI/scientific-agent-skills`, `skills/tellurium` | commit `c21d13b3cc28`, taken 2026-12-01 | MIT; Copyright (c) 2025 K-Dense Inc. | K-Dense Inc.; people: Timothy Kassis | code, text: skills/tellurium at c21d13b: its helper script and its two reference assets, as this item's scripts/kinetic_experiment.py, assets/first-order.ant and assets/experiment.json; its SKILL.md and references/experiments.md, rewritten in new wording as references/tellurium-experiments.md | `scripts/kinetic_experiment.py`, `assets/first-order.ant`, `assets/experiment.json`, `references/tellurium-experiments.md` |  |

How each source asks to be cited:

- [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.

Changes for Biorouter: SKILL.md, every other reference page, the model and report templates, and every script except kinetic_experiment.py are written for Biorouter. references/tellurium-experiments.md is the upstream's SKILL.md and references/experiments.md rewritten in new wording, and says which statements are the upstream's own report. scripts/kinetic_experiment.py gained a pinned-dependency header, a gate (refuse_unsafe_source) that refuses a model over 5 MB, an Antimony import statement, and SBML with a DOCTYPE, an entity or an external model definition, and two UTF-8 file writes. assets/first-order.ant and assets/experiment.json are kept as published. Of 237 lines of code and assets taken, 235 are kept unchanged and 2 changed; 29 lines were added to the script. The upstream's test claims were not re-run: the Tellurium stack was not installed here.

## Ideas

- [sciagent](https://github.com/smestern/sciagent), a repository by smestern, with smestern (no licence file; none at the commit read; MIT appears only as package metadata, with no grant text or copyright line, so it is treated as ideas only): the idea of a skill for mechanistic simulators with simulation-based inference, and the guardrails such a skill needs (calibration and posterior predictive checks, a distinct seed per restart, no interpolation over missing data, no model choice by training objective); written in new wording and order, no text or code taken. Ideas only, no text or code taken: 0 shared six-word runs between the item's files (24535 words) and docs/domains/computational-neuro/operations.md at ece5fdf (733 words read), measured on 2026-12-01. Version read: ece5fdfc9c62601883e21dc6e29939d38052e00f. Cite: smestern. sciagent (version 0.9.0, 2026).
- [MathModelAgent](https://github.com/jihe520/MathModelAgent), a repository by jihe520, with Sanjin (custom non-commercial notice; docs/md/License.md at the commit read allows personal use only and forbids commercial use and closed-source distribution; there is no licence file at the root, so it is treated as ideas only): the idea of a checklist for dynamical models: state meaning and units, conserved quantities, stiff solvers, step convergence, and separate fitting and validation periods; written in new wording, no text or code taken. Ideas only, no text or code taken: 0 shared six-word runs between the item's files (24535 words) and skills/\_references/math_modeling_norms.md at 03f4eb3 (1659 words read), measured on 2026-12-01. Version read: 03f4eb388b3862b7bde55b508dceaf3d6b39d5ac. Cite: jihe520. MathModelAgent.

## References

- [Brian2](https://github.com/brian-team/brian2) (CeCILL-2.1; as recorded in the 2026-11-27 triage, not read again at a commit): a neural simulator named in the skill's safety rules; ideas only, none of its code or documentation is in this folder.
- [sbi](https://github.com/sbi-dev/sbi) (Apache-2.0; as recorded in the 2026-11-27 triage, not read again at a commit): the toolkit for neural simulation-based inference that the skill names as a tool the person installs; nothing from its documentation was copied. Cite: Alvaro Tejero-Cantero, Jan Boelts, Michael Deistler, Jan-Matthis Lueckmann, Conor Durkan, Pedro J. Goncalves, David S. Greenberg and Jakob H. Macke. sbi: A toolkit for simulation-based inference. Journal of Open Source Software 5(52):2505 (2020).
- The frontier of simulation-based inference: the framing of simulation-based inference. Cite: Kyle Cranmer, Johann Brehmer and Gilles Louppe. The frontier of simulation-based inference. Proceedings of the National Academy of Sciences 117(48):30055-30062 (2020).
- Simulation-based calibration: the calibration check for a posterior. Cite: Sean Talts, Michael Betancourt, Daniel Simpson, Aki Vehtari and Andrew Gelman. Validating Bayesian inference algorithms with simulation-based calibration. arXiv:1804.06788 (2018).
- Exact stochastic simulation: the stochastic simulation algorithm in scripts/stochastic.py. Cite: Daniel T. Gillespie. Exact stochastic simulation of coupled chemical reactions. Journal of Physical Chemistry 81(25):2340-2361 (1977).
- Next-generation matrix: R0 as the spectral radius of the next-generation matrix. Cite: Odo Diekmann, J. A. P. Heesterbeek and J. A. J. Metz. On the definition and the computation of the basic reproduction ratio R0 in models for infectious diseases in heterogeneous populations. Journal of Mathematical Biology 28:365-382 (1990).
- Reproduction numbers: the F and V construction used in scripts/epidemic.py. Cite: P. van den Driessche and James Watmough. Reproduction numbers and sub-threshold endemic equilibria for compartmental models of disease transmission. Mathematical Biosciences 180:29-48 (2002).
- Profile likelihood identifiability: the profile likelihood method in scripts/profile_likelihood.py. Cite: Andreas Raue, Clemens Kreutz, Thomas Maiwald, Julie Bachmann, Marcel Schilling, Ursula Klingmuller and Jens Timmer. Structural and practical identifiability analysis of partially observed dynamical models by exploiting the profile likelihood. Bioinformatics 25(15):1923-1929 (2009).
- Sobol index estimators: the first-order estimator in scripts/sensitivity.py. Cite: Andrea Saltelli, Paola Annoni, Ivano Azzini, Francesca Campolongo, Marco Ratto and Stefano Tarantola. Variance based sensitivity analysis of model output. Design and estimator for the total sensitivity index. Computer Physics Communications 181(2):259-270 (2010).
- Morris screening: the elementary-effects screening in scripts/sensitivity.py. Cite: Max D. Morris. Factorial sampling plans for preliminary computational experiments. Technometrics 33(2):161-174 (1991).

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: wrote it and adapted its Tellurium part for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
