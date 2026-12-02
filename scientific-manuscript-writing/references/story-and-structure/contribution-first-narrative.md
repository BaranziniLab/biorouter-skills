<!-- Added in 1.1.0 (story and structure track). Written fresh from ideas in Adkid-Zephyr/anti-defensive-writing-Skill (MIT) and Orchestra Research AI-Research-SKILLs (MIT); see LICENSE-UPSTREAM. -->
# Contribution-first narrative

A paper sells one thing that was not clear or available before, and everything else supports
it. This file helps the person find that thing in the verified evidence and organise the
Results as an argument. It never decides the story first and then looks for support.

## Steps

1. **Pick the contribution the verified evidence supports.** List the results with their claim
   IDs and strength (precisely estimated, suggestive, null). The headline is the strongest
   verified result that matters to the reader, stated in one sentence the person can defend
   line by line. If it cannot be stated in one sentence, the paper does not yet have a headline.
2. **Name the comparison frame.** Say what the result is compared with: a prespecified
   baseline, standard practice, a prior estimate. If the frame was chosen after seeing the
   data, label it post hoc in the text and the legend. Never present a post hoc frame as the
   planned one.
3. **Results as argument, not chronology.** Order Results by the logic of the claim (setup,
   validation, primary result, comparison, mechanism or diagnostic, stress test), not by the
   order the analyses were run. Each subsection opens with the question it answers.
4. **Place each result by its function** (core, necessary support, qualification, robustness,
   provenance detail). Evidence completeness lives across the main text, Methods, source data and
   supplement; the main text keeps what establishes, advances or materially bounds the claim.
5. **Check the story against the skeleton.** Every sentence of the story maps to a claim ID.

## The unfavourable-results ladder

When a result does not support the story, work down this ladder in order. Each rung keeps the
result visible to a reader who needs it.

1. **Must it be discussed at all?** If it bears on the central claim, the answer is yes.
2. **Narrow the claim** to what the evidence supports (a subgroup, a condition, a design).
3. **State the trade-off** honestly (better calibration, worse discrimination).
4. **Relocate, never delete.** A robustness or sensitivity result that does not change the
   conclusion may move to the supplement with a pointer in the main text. A result that changes
   direction, size, scope or credibility stays in the main text.
5. **Change the headline** if the evidence no longer supports it, rather than defending it.

**Always in the main text, whatever the rung:** harms and adverse events, prespecified primary
and key secondary outcomes (including null ones), protocol deviations that affect
interpretation, and limitations that qualify the main conclusion. This ladder never authorises
withholding a weakness a careful reader would need.

## Calibration in both directions

- **Overclaiming:** "demonstrates", "proves", "robust", "novel" without the design, size or
  search to support them; causal verbs for associations; "no effect" for a non-significant test.
- **Underclaiming:** burying a well-supported primary result in hedges, apologising for a
  design choice that was sound, or reducing a precise estimate to "might possibly suggest".
  Match the verb to the evidence, and let a strong result read as strong.

Use the claim-strength ladder: "is associated with" for observational estimates, "predicts"
for out-of-sample prediction, "causes" or "reduces" only where the design licenses it.

## Do not

- Write an experiment diary ("we first tried X, then Y failed").
- Choose a contest the paper can win only after seeing the data, without labelling it.
- Remove an unfavourable comparison from a table while keeping the favourable ones.
- Rank prior work by leaving out the cases where it wins.

Confirmatory and clinical work: the prespecified primary outcome leads and is never reframed.
