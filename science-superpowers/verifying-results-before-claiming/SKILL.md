---
name: verifying-results-before-claiming
description: "Use when about to claim a result, effect, significance, or that an analysis reproduces, before reporting or writing it up - requires running the analysis fresh and reading the actual output first; evidence before claims always"
license: Apache-2.0 AND MIT
user-invocable: true
metadata:
  version: "1.1.1"
  origin: "adapted"
  upstream: "K-Dense-AI/science-superpowers/skills/verifying-results-before-claiming@0374bdf82c2372bdf1667e3c762146c3a29215f5"
  credit: "Adapted from science-superpowers by K-Dense, Inc. (MIT) and 2 more."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

<!-- Adapted for Biorouter from K-Dense-AI/science-superpowers (skills/verifying-results-before-claiming, commit 0374bdf82c23), MIT. Changes: dispatcher and subagent-orchestration skills dropped; references to them and Claude Code tool names replaced with Biorouter equivalents. See LICENSE-UPSTREAM. -->
<!-- 1.1.1: the provenance-label rule in the claim verdict follows ai4s-research/ai4s-skills (skills/paper-writer/references/06-experiment-provenance.md, commit 2519e8d11fd4), MIT, in Biorouter's words; see reporting-and-archiving-findings/results-record.md. -->
<!-- 1.1.0 additions: the claim verdict and the negative-result postmortem are adapted from wanshuiyin/Auto-claude-code-research-in-sleep (skills/result-to-claim, commit da5ccc2a6bdf), MIT; the own-every-number audit is original wording, with the idea from scunning1975/MixtapeTools (no licence, nothing copied). See LICENSE-UPSTREAM and PROVENANCE.md. -->

# Verifying Results Before Claiming

## Overview

Claiming a finding without fresh verification is dishonesty, not efficiency.

**Core principle:** Evidence before claims, always.

**Violating the letter of this rule is violating the spirit of this rule.**

## The Iron Law

```
NO CLAIMS WITHOUT FRESH REPRODUCED EVIDENCE
```

If you haven't run the analysis in this state and read its actual output, you cannot claim its result. "It was significant earlier" is not evidence now.

## The Gate Function

```
BEFORE claiming any result or expressing satisfaction:

1. IDENTIFY: What command/analysis proves this claim?
2. RUN: Execute it fresh and complete (from the immutable raw data, fixed seed)
3. READ: The actual output — the estimate, the interval, the p-value, the diagnostics
4. CHECK: Do the method's assumptions hold? Does it reproduce?
   For a CONFIRMATORY claim: does the pre-registration audit pass?
   (prereg.sh ships in the preregistering-analysis folder: run
    <Package root>/preregistering-analysis/prereg.sh audit, where Package root is the
    path Biorouter printed when it loaded this skill)
5. VERIFY: Does the output actually support the claim?
   - If NO: state the real result with evidence
   - If YES: state the claim WITH the evidence (number + interval)
6. ONLY THEN: make the claim

Skip any step = asserting, not verifying
```

## Own Every Number Before You Interpret

Before you read meaning into a figure or table, account for everything in it, not only the finding you came for. A habit of reading output for the one thing you expected is how a spike, a sign flip or a missing group goes unseen for months.

For each figure, table or results file, write one line per item and mark it **explained** or **flag**:

1. **Every feature that does not fit the story:** a spike at one time point, a coefficient that changes sign between specifications, an interval far wider than the others, a cell with a tiny n. Explain it from the data or the code, or flag it.
2. **Every absence that is convenient:** a subgroup not shown, a time window cut, a specification that appears in the plan but not in the output, a comparison that would be natural and is missing. Say why it is absent.
3. **Every number in the text:** which file, which key, and whether you re-read it from this run. A number you cannot point to is not yet yours to report.
4. **Strengths you did not use:** heterogeneity larger than the average effect, a falsification test that came out clean, a dose-response pattern. Say whether it belongs in the claim.

A **flag** is not a failure. It is an open question that must be answered, or reported as a limitation, before the claim is written. Do this audit before you interpret, not after. Interpretation that comes first decides which features you will explain away.

## Claim Verdict and Routing

After the fresh run, give each claim one verdict, written down with the number that earns it. Do not let the same agent that wrote the code judge a claim it has an interest in: for a result that matters, hand the claim and the paths to `requesting-red-team-review` and take its verdict as an input.

| Verdict | Means | Route |
|---|---|---|
| **supported** | The output shows what the claim says, at the precision the claim states, for the population it names | Record the claim with its number and interval; go to `requesting-red-team-review` if not yet done, then `reporting-and-archiving-findings` |
| **partly supported** | The output supports a narrower claim, or the claim holds in one setting only | Rewrite the claim to what holds; list the gap as a limitation or a follow-up analysis; re-verify the rewritten claim fresh |
| **not supported** | The output contradicts the claim or cannot distinguish it from no effect | Write the negative-result postmortem below; do not rework the analysis until it "works" |
| **cannot tell** | The evidence is missing, was not produced by this run, or the reviewer was unavailable | Say so. Do not default to supported. Produce the evidence, or report the claim as unverified |

A claim about the world is **supported** only on numbers labelled `measured` (see `reporting-and-archiving-findings/results-record.md`). Simulated or hand-written numbers can show how a method behaves, and a claim that says exactly that, "in this simulation", may rest on them. If you cannot tell which label a number has, treat it as `simulated`: a claim about the world then gets the verdict **cannot tell**.

A single positive result on one dataset does not support a general claim. Words such as "robust" and "generalises" need the settings that were actually run to match.

### Negative-result postmortem

A claim that is not supported is a result. Write it down in `docs/science-superpowers/findings/YYYY-MM-DD-<topic>.md` before the next attempt:

- What was tested, with the question and the registration (or "exploratory").
- What the fresh run showed: estimate, interval, the decision rule applied.
- Hypotheses for why: power, a measurement problem, a wrong population, a true null. Say which the data can distinguish.
- What not to try again: the specifications and rescue analyses already covered, so the next person does not repeat them or quietly tune toward significance.
- What would change your mind.

Then choose, with your human partner: a new pre-registered test on unused data, a different question, or stop. If a second round of "partly supported" arrives for the same claim, narrow the claim or change the question.

## Common Failures

| Claim | Requires | Not Sufficient |
|-------|----------|----------------|
| "The effect is significant" | Fresh run; read estimate, CI, and p | "It was significant before" |
| "There's no effect" | Effect size + interval showing precision | A non-significant p (could be underpowered) |
| "The result reproduces" | Re-run from raw data + fixed seed → same number | "It ran fine earlier" |
| "Assumptions are met" | The diagnostic output, read | "It's probably fine" |
| "The model is good" | Out-of-sample metric | In-sample fit / training accuracy |
| "Data cleaned correctly" | Validation counts (rows in/out, ranges) | "The script ran without error" |
| "Confirmatory finding" | `prereg.sh audit` passes AND re-run as registered | The prereg file was committed before the results (it may have been edited after) |
| "The subagent finished" | Inspect the committed artifacts/diff | The subagent said "done" |

## Red Flags - STOP

- Using "should", "probably", "seems to", "looks significant"
- Expressing satisfaction before verification ("Great, it worked!", "Perfect!", "Confirmed!")
- About to write up / report / commit a conclusion without a fresh run
- Reporting a p-value you computed before the latest code change
- Calling a result "reproducible" without having re-run it from raw
- Trusting a subagent's success report
- Calling a finding confirmatory without a passing `prereg.sh audit` — commit order alone is not a freeze
- Describing a non-significant result as "no effect" without checking power/interval
- **ANY wording implying a finding without having just produced the evidence**

## Rationalization Prevention

| Excuse | Reality |
|--------|---------|
| "It was significant last run" | Re-run it now. Code/data may have changed. |
| "I'm confident in the result" | Confidence is not evidence. |
| "The script ran without errors" | Running ≠ correct. Read the output. |
| "p < .05, so it's real" | p is not the probability the effect is real. Report effect + interval. |
| "p > .05, so no effect" | Could be underpowered. Absence of evidence ≠ evidence of absence. |
| "The subagent reported success" | Verify the artifacts independently. |
| "The prereg was committed before the results, so it's frozen" | Commit order misses post-freeze edits to the registration. Run `prereg.sh audit`; read the frozen-vs-current diff. A local freeze is also not an external registration: say "frozen locally", never "preregistered at a registry", unless the registry record exists. |
| "It reproduces, I'm sure" | Re-run from raw + seed and show the same number. |
| "Different words, so the rule doesn't apply" | Spirit over letter. |

## Key Patterns

**Significance / effect:**
```
✅ [Re-run the model] [Read: beta=0.23, 95% CI [0.08, 0.38], p=.002] "Exposure raises the outcome; CI excludes zero."
❌ "The effect looked significant."
```

**Reproducibility:**
```
✅ Fresh env → re-run from data/raw with seed → same estimate to reported precision → "Reproduces."
❌ "It ran earlier, so it reproduces."
```

**Null result:**
```
✅ [Read: beta=0.01, 95% CI [-0.12, 0.14]] "No detectable effect; the interval rules out effects larger than ~0.14."
❌ "p=0.3, so there's no effect."
```

**Model performance:**
```
✅ [Held-out test set, used once] [AUC=0.78] "Out-of-sample AUC 0.78."
❌ "Training accuracy is 0.97, the model is great."
```

**Confirmatory label:**
```
✅ [Run prereg.sh audit] [Read: RESULT: PASS] → apply the frozen decision rule to the fresh output
❌ "The pre-registration predates the results commit, so the finding is confirmatory."
```

**Subagent delegation:**
```
✅ Subagent reports done → inspect committed code + output artifact → confirm → report actual state
❌ Trust the report
```

## When To Apply

**ALWAYS before:**
- Any statement of a result, effect, or significance
- Any claim that an analysis reproduces or that assumptions hold
- Any expression of satisfaction about a finding
- Writing up, reporting, committing a conclusion, or requesting review
- Trusting a subagent's output

**Applies to:** exact phrases, paraphrases, synonyms, and any implication of a verified finding.

## The Bottom Line

Run it fresh. Read the output. Check it reproduces. THEN state the result — with the number and the interval.

This is non-negotiable.

## Related Skills

- **investigating-anomalous-results** — if verification reveals the result doesn't hold
- **causal-identification-gates**: before any causal wording in the claim; this skill checks that a number is real, not that an arrow is justified
- **requesting-red-team-review** — independent scrutiny after you've verified
