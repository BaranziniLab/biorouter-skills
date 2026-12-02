# Provenance and credits: General Time-Series Forecasting

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from Scientific Agent Skills by K-Dense Inc. (Apache-2.0, BSD-3-Clause).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): `K-Dense-AI/scientific-agent-skills`, `skills/timesfm-forecasting` | commit `c21d13b3cc28`, taken 2026-12-01 | Apache-2.0 (the skill's own front matter gives Apache-2.0; the downloaded TimesFM 3.0 weights it discusses are under a separate non-commercial licence and none are bundled); Copyright (c) 2025 K-Dense Inc. (the skill's front matter names Apache-2.0 and its author Clayton Young / Superior Byte Works, LLC; the repository's LICENSE.md, under MIT, carries this copyright line) | K-Dense Inc.; people: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel, Aubrey M. Brueckner, Clayton Young | code, text: skills/timesfm-forecasting at c21d13b: its SKILL.md and references on checkpoint choice, workflow, rolling-origin validation and the TimesFM 2.5 call pattern, rewritten as this item's references/foundation-models.md | `references/foundation-models.md` |  |
| [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): `K-Dense-AI/scientific-agent-skills`, `skills/aeon` | commit `c21d13b3cc28`, taken 2026-12-01 | BSD-3-Clause; Copyright (c) 2025 K-Dense Inc. (the skill's front matter names BSD-3-Clause license; the repository's LICENSE.md, under MIT, carries this copyright line) | K-Dense Inc.; people: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel, Aubrey M. Brueckner | text: skills/aeon at c21d13b: its SKILL.md overview, stability notes and forecasting reference, rewritten as this item's references/aeon.md | `references/aeon.md` |  |

How each source asks to be cited:

- [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.

Changes for Biorouter: Made by the Baranzini Lab (Wanjun Gu, UCSF). SKILL.md, the backtesting, interval, hierarchical, intermittent-demand and bounds references and the scripts are written for Biorouter. references/foundation-models.md and references/aeon.md are rewritten from the K-Dense timesfm-forecasting and aeon skills: reorganised, shortened, the TimesFM 3.0 loading code, hardware notes, helper CSV script and examples left out, and the aeon method catalogues left out. The scripts check_grid.py, backtest.py, tsmetrics.py, reconcile.py and intermittent.py contain no upstream code.

## References

- Another look at measures of forecast accuracy, by Rob J. Hyndman and Anne B. Koehler: MASE. Note: cited as the source of the method; no text taken. Cite: Rob J. Hyndman and Anne B. Koehler. Another look at measures of forecast accuracy. International Journal of Forecasting 22(4), 679-688 (2006).
- Optimal forecast reconciliation for hierarchical and grouped time series through trace minimization, by Shanika L. Wickramasuriya, George Athanasopoulos and Rob J. Hyndman: MinT reconciliation. Note: cited as the source of the method; no text taken. Cite: Shanika L. Wickramasuriya, George Athanasopoulos and Rob J. Hyndman. Optimal forecast reconciliation for hierarchical and grouped time series through trace minimization. Journal of the American Statistical Association 114(526), 804-819 (2019).
- Distribution-free predictive inference for regression, by Jing Lei, Max G'Sell, Alessandro Rinaldo, Ryan J. Tibshirani and Larry Wasserman: split conformal intervals. Note: cited as the source of the method; no text taken. Cite: Jing Lei, Max G'Sell, Alessandro Rinaldo, Ryan J. Tibshirani and Larry Wasserman. Distribution-free predictive inference for regression. Journal of the American Statistical Association 113(523), 1094-1111 (2018).
- Adaptive conformal inference under distribution shift, by Isaac Gibbs and Emmanuel Candes: adaptive conformal inference. Note: cited as the source of the method; no text taken. Cite: Isaac Gibbs and Emmanuel Candes. Adaptive conformal inference under distribution shift. Advances in Neural Information Processing Systems 34 (2021).
- On the categorization of demand patterns, by Aris A. Syntetos, John E. Boylan and John D. Croston: ADI and CV2 cut-offs. Note: cited as the source of the method; no text taken. Cite: Aris A. Syntetos, John E. Boylan and John D. Croston. On the categorization of demand patterns. Journal of the Operational Research Society 56(5), 495-503 (2005).
- Intermittent demand: Linking forecasting to inventory obsolescence, by Ruud H. Teunter, Aris A. Syntetos and M. Zied Babai: TSB method. Note: cited as the source of the method; no text taken. Cite: Ruud H. Teunter, Aris A. Syntetos and M. Zied Babai. Intermittent demand: linking forecasting to inventory obsolescence. European Journal of Operational Research 214(3), 606-615 (2011).

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: wrote and adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND BSD-3-Clause.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
