---
name: population-genetics-prs-reporting-gate
description: "Decides what may be said about ONE already-computed polygenic score for ONE person, before any percentile is shown. Returns SUPPORTED (raw score and a percentile with its limits), RAW_ONLY (raw score only) or ABSTAIN (nothing), with reason codes, a rule trace and what would change the result. Four checks decide it: ancestry match (a stable placement in one reference group, and an evaluation of the score in that same group), sample overlap (no shared samples between the weights' development data and the evaluation cohort or the person), reporting limits (build, allele harmonisation, scoreability, sex, a reference distribution that does not depend on the reference chosen) and no clinical use (never an absolute risk, never a diagnosis or treatment decision). Unknown evidence never passes. Use after a score is computed and before anyone reads a percentile; a withheld result is not evidence of low risk. For computing scores and the PRS-RS checklist see the polygenic-risk skill; for placing a person in a reference group see population-structure; for the association step see association-testing."
license: Apache-2.0 AND MIT
tool_type: python
primary_tool: prs_reporting_gate.py
user-invocable: false
metadata:
  version: "1.3.0"
  origin: "adapted"
  credit: "Adapted from ClawBio by Manuel Corpas; Rinat Rizvanov; ClawBio Hackathon Berlin 2026; Aviv Madar; David De Lorenzo (MIT)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# PRS Reporting Gate

**"Can this polygenic score percentile be shown for this person?"** -> Collect the evidence about one score and one person, run the gate script, and report only what its `allowed_claims` allow.

Research use only. The gate is a decision rule written in code, not a model's opinion: the same input always gives the same answer, and no wording from the person or the agent changes it. SUPPORTED means a percentile may be shown with its limits. It never means a risk figure and never means a clinical decision.

Scope: one computed score, one person. It does not search the PGS Catalog, choose among scores, infer ancestry, compute a score or a percentile, or estimate absolute risk. Those belong to the polygenic-risk skill (scores, PRS-RS reporting items, absolute-risk models), population-structure (PCA and ancestry placement) and association-testing.

## The four checks

1. **Ancestry match.** A weight is estimated in one population and carries over to others only partly, so a percentile needs the person placed stably in one reference group and an evaluation of this score in that same group.
   - The person is placed in one of five groups (AFR, AMR, EAS, EUR, SAS) from at least 200 sites, with a placement stability of at least 0.95. An intermediate or unstable placement, an admixed person and a group outside the five all stop at RAW_ONLY.
   - At least one evaluation of the score in that single-ancestry group has a 95% interval wholly above its null. A pooled multi-ancestry evaluation never counts for any one group.
2. **Sample overlap.** Weights fitted on a sample score that sample too well.
   - The evaluation cohort must share no sample with the data the weights were developed on (discovery, training and tuning).
   - The person's own genotype must not be in that data either, for example a participant of the biobank behind the discovery study.
   - "Unknown" fails, exactly as "partial" or "full" does. Ask the person or read the score's publication; do not assume.
3. **Reporting limits.** The score must be computable and the percentile stable.
   - Plain additive score (log-odds or effect scale), genome build established from the file itself, at most 5% of located variants with irreconcilable alleles, and a computable score that tracks the complete published score (r at least 0.90 in the placed group).
   - A sex-specific score is used only for that sex. An unrecorded sex stops at RAW_ONLY.
   - A reference distribution exists for the placed group, computed on the same variants, and the percentile does not move when an equally defensible reference is used.
4. **No clinical use.** Every status, SUPPORTED included, carries `absolute_risk: false` and `clinical_use: false`. A percentile is a rank against a reference group, not a probability of disease. Do not turn it into a risk figure, a screening threshold, a diagnosis or a treatment or dosing choice. Absolute risk needs an incidence model matched to the person's ancestry, age and sex, which this skill does not provide.

## Workflow

1. **Assemble the evidence** in the input schema below. Evidence comes from the steps that computed the score and placed the person; the gate never fetches or infers it. Write `null` for anything not known. Never fill a gap with a plausible value.
2. **Audit the score file first** with `references/score-audit.md` (weight coverage, duplicate positions, effective number of independent contributions, build field). A failed audit is a reason to stop before the gate.
3. **Run the gate** with the absolute path of the script:
   ```bash
   python3 -I "$SKILL_DIR/scripts/prs_reporting_gate.py" --input evidence.json
   ```
   Exit status 0 means a decision was written, ABSTAIN included. Exit status 2 means the input file could not be read.
4. **Report the decision as it is.** State the status, the allowed claims, the primary reason and what would change the result, in plain words. Do not soften, reinterpret or re-run until the status improves.

`SKILL_DIR` is the absolute directory Biorouter lists for this skill. The script reads one JSON file, writes JSON, makes no network call and holds no genotype.

## Input schema (`prs-reporting-gate.input.v1`)

| Block | Fields |
|---|---|
| `score` | `id`; `weight_type` (`additive` or anything else); `sex_specific` (`female`, `male` or null) |
| `person` | `sex` (`female`, `male` or null) |
| `genotype` | `build` (`GRCh37` or `GRCh38`; anything else fails) |
| `harmonisation` | `n_variants`, `n_matched` (counts, carried for the record; `n_matched` may not exceed `n_variants`); `allele_mismatch_fraction` in [0, 1]; `scoreability_r` in [-1, 1] |
| `ancestry` | `status` (`RESOLVED`, `INTERMEDIATE`, `UNSTABLE`, `UNRESOLVED`); `group` (AFR, AMR, EAS, EUR, SAS); `n_sites`; `stability` in [0, 1] |
| `evaluation` | `units`: a list of `{group, single_ancestry, n, metric, ci_lower, ci_upper, null}`; `n` is a positive count and `ci_lower` may not exceed `ci_upper`, otherwise the input is invalid; a unit with no `n` never counts as support; `metric` is one of AUC, C_INDEX, R2, CORRELATION, BETA, ODDS_RATIO, HAZARD_RATIO (each with its no-association null: 0.5 for AUC and C_INDEX, 0 for R2, CORRELATION and BETA, 1 for ODDS_RATIO and HAZARD_RATIO), and a unit with another metric, no metric or any other `null` never counts as support |
| `overlap` | `evaluation_vs_development` and `person_in_development`: each `none`, `partial`, `full` or null |
| `reference` | `available`, `group`, `n`, `sensitive` (true when the percentile depends on the reference chosen) |

Three invented examples ship in `examples/`: `supported.json`, `raw_only_intermediate_ancestry.json` and `abstain_sparse_genotype.json`.

## Rules, in order

| Rule | Question | Fails with | Effect |
|---|---|---|---|
| R1 INPUT_VALID | Well-formed, in range, no duplicate keys, no NaN? | INVALID_INPUT | ABSTAIN |
| R2 SCORE_FORMAT | Plain additive score? | UNSUPPORTED_SCORE_FORMAT, SCORE_FORMAT_UNVERIFIED | ABSTAIN |
| R3 BUILD | GRCh37 or GRCh38, established? | BUILD_UNRESOLVED | ABSTAIN |
| R4 ALLELES | Mismatch fraction at most 0.05? | ALLELE_HARMONIZATION_FAILED | ABSTAIN |
| R5 SCOREABILITY | r at least 0.90? | LOW_SCOREABILITY, SCOREABILITY_UNVERIFIED | ABSTAIN |
| R6 SEX_SCORE | Sex-specific score used for that sex? | SEX_POPULATION_MISMATCH (ABSTAIN), SEX_NOT_PROVIDED (RAW_ONLY) | |
| R7 ANCESTRY_MATCH | RESOLVED, at least 200 sites, stability at least 0.95? | TARGET_REFERENCE_UNRESOLVED | RAW_ONLY |
| R8 EVALUATION_IN_GROUP | A single-ancestry evaluation in that group with its interval above the null? | NO_RELEVANT_EVALUATION | RAW_ONLY |
| R9 EVALUATION_INDEPENDENT | No sample shared between development and evaluation? | EVALUATION_OVERLAPS_DEVELOPMENT, OVERLAP_UNVERIFIED | RAW_ONLY |
| R10 PERSON_INDEPENDENT | Person not in the development data? | PERSON_IN_DEVELOPMENT_SAMPLE, OVERLAP_UNVERIFIED | RAW_ONLY |
| R11 REFERENCE_DISTRIBUTION | A reference for the placed group, `n` above zero? | REFERENCE_DISTRIBUTION_UNAVAILABLE | RAW_ONLY |
| R12 REFERENCE_SENSITIVITY | `sensitive` is false? | REFERENCE_SENSITIVE, REFERENCE_SENSITIVITY_UNVERIFIED | RAW_ONLY |

The status is ABSTAIN if any ABSTAIN rule failed, else RAW_ONLY if any RAW_ONLY rule failed, else SUPPORTED. The limits (0.05, 0.90, 200, 0.95) are fixed in the script and have no option; changing one for a person turns an abstention rule into a rubber stamp. The first four numbers come from the PRS applicability gate of ClawBio (MIT) and are policy choices anchored in published work, not laws of nature. Rules R9 and R10 are added here.

What each status allows:

| Status | Raw score | Percentile and standardised score | Absolute risk | Clinical use |
|---|---|---|---|---|
| SUPPORTED | yes | yes, with its reference group and intervals | never | never |
| RAW_ONLY | yes | no | never | never |
| ABSTAIN | no | no | never | never |

SUPPORTED shows evidence of association in the person's group. It does not show useful discrimination or calibration (an AUC of 0.55 with an interval above 0.5 passes R8).

## Gotchas

- **You will want to edit a failing value, or pass a better reference, to reach SUPPORTED. Do not.** Missing evidence stays `null` and fails its rule. The limits are fixed before the person is seen.
- **You will want to read an abstention as good news.** A withheld result says the percentile cannot be interpreted. It is not evidence of low risk.
- **You will want to call a RAW_ONLY score "about average" or "slightly raised".** Do not. The raw sum has no meaning on its own scale.
- **You will want to rescue an intermediate placement by choosing the nearest group.** Do not. The reference group is decided by the placement step, not by the result it gives.
- **You will want to count a large pooled evaluation as support for every group in it.** Do not. Pooled units never count for one group.
- **You will want to report the percentile as a risk.** Never. Even SUPPORTED allows a rank, not a probability.
- **You will want to answer "overlap unknown" with "probably none".** Do not. Read the score's publication and the evaluation cohort's description, or leave `null` and accept RAW_ONLY.
- **You will want to treat the share of matched variants as scoreability.** Do not. A few heavily weighted variants can matter more than hundreds of small ones; R5 uses a correlation with the complete score.
- **You will want to put a genotype or a person's name in the evidence file.** Do not. The gate reads counts, correlations, statuses and group labels only.

## Safety

- Local only: no network call, no randomness, one input file, one output.
- Genotypes, per-variant tables and scored cohorts are identifiable genomic data. Keep them out of shared folders and out of any request a model host receives that you have not cleared, and tell the person what leaves their machine before it does.
- The agent may gather evidence, run the gate and explain its output. It must not change a limit, edit the evidence to change a status, choose a score or a reference by the person's result, or convert a percentile into a risk, a diagnosis or a recommendation.
- Every decision carries the research-use statement. When a person asks what their score "means" for their health, say that this skill cannot answer that and point to a clinician or a genetic counsellor.

## Related skills

- polygenic-risk: scoring methods, ancestry-aware references, the PRS-RS reporting checklist.
- population-structure: PCA and ancestry placement that feed `ancestry`.
- association-testing: the GWAS step that precedes a score.

## Provenance

The rule order, reason codes and the first four limits restate the PRS applicability gate of ClawBio (MIT; Rinat Rizvanov, with Manuel Corpas as the repository's copyright holder), which originated in PRSGuard, a project of the ClawBio Boston Hackathon (Rinat Rizvanov, Timur Rizvanov, Takato Honda, Bradley Sheppard). The score audit restates checks of ClawBio's `prs-abstain` (ClawBio Hackathon Berlin 2026). No upstream code is copied, and the ancestry-distance test of `prs-abstain` is not used. The sample-overlap rules and the research-use limits are added here. The script, self-test and examples: Made by the Baranzini Lab (Wanjun Gu, UCSF). Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

## Citations

- Martin AR et al. Clinical use of current polygenic risk scores may exacerbate health disparities. Nat Genet 51, 584-591 (2019). PMID 30926966.
- Wand H et al. Improving reporting standards for polygenic scores in risk prediction studies. Nature 591, 211-219 (2021).
- Choi SW, Mak TS-H, O'Reilly PF. Tutorial: a guide to performing polygenic risk score analyses. Nat Protoc 15, 2759-2772 (2020). Base and target sample overlap.
- Lambert SA et al. The Polygenic Score Catalog as an open database for reproducibility and systematic evaluation. Nat Genet 53, 420-425 (2021).
- Prive F et al. Portability of 245 polygenic scores when derived from the UK Biobank and applied to 9 ancestry groups from the same cohort. Am J Hum Genet 109, 12-23 (2022).
- Duncan L et al. Analysis of polygenic risk score usage and performance in diverse human populations. Nat Commun 10, 3328 (2019).
