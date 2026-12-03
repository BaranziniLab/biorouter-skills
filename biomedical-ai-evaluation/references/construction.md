# Stage 3: construction and labels

Items and labels decide what the final number means. This stage covers who writes them, how they
are checked, where the labels came from, and what data may be used at all.

## 3.1 Where the items come from

Work down this list and use the first source you may use and the people who own it are comfortable
with.

1. **Real cases you are allowed to keep.** Check retention and consent first. If the source
   cannot be stored, store identifiers only and fetch at run time, or rewrite each case into an
   invented one with the same shape and difficulty and have the owner read every rewrite.
2. **Cases from errors people complained about** (a chart review, a safety report).
3. **Hand-written by the clinician or scientist who owns the question.** Ask for five to ten off the
   top of their head. They skew toward what is salient, so treat them as a seed.
4. **Synthesized from the seeds.** The lowest fidelity: first get three to five real examples and a
   sentence on what makes a case hard, then vary those. Never synthesize from the system prompt alone.

Aim for fifteen to a hundred items for a first pass; fewer than fifteen and one flaky item moves
the score, and more than a hundred is more than a person will read. Show the owner all of them (or
a stratified sample plus programmatic checks for a big set) and wait for a yes.

## 3.2 Expert annotation

- **Write the guideline before labelling:** the definition of each label, two worked examples each,
  and the rule for ties and for "cannot tell".
- **Pilot first.** Two or more raters label the same 20 to 30 items; read every disagreement with
  them; revise the guideline; repeat until the disagreements are about the items, not the rules.
- **Measure agreement with a chance-corrected statistic** (Cohen's kappa for two raters on nominal
  labels, Krippendorff's alpha for more raters or missing labels; `eval_stats.py kappa` computes the
  first). Report it with the number of items and raters. Low agreement is a finding about the task,
  not a defect to hide.
- **Adjudicate.** A named third reader, or a consensus meeting, settles each disagreement. Keep both
  the raw labels and the adjudicated label in the data; never overwrite.
- **Keep disputed items.** If experts truly disagree, record the set of acceptable labels or flag
  the item, and score it on that basis (see `judges.md`). Dropping every hard item makes the
  benchmark easy.
- **Raters are not the subject's helpers.** A rater who also tunes the model under test sees the
  answers; separate the roles or say so.

## 3.3 Label provenance

Every label carries one of these tags, and the report counts them:

- **gold**: assigned by qualified humans under the guideline with measured agreement;
- **silver**: a model or rule proposed it and a person verified a sample (give the sample size and
  the error found);
- **derived**: computed from structured fields (a diagnosis code, a lab value, a registry entry).
  Say how reliable the source is for the question; billing codes are not clinical truth.

A label produced by a model under comparison, including the incumbent in a migration, rewards
imitation of that model. Do not use it as gold; verify a sample with people or use a rubric or a
pairwise judge.

## 3.4 Source licensing and credentialed data

- Record the licence and the terms of every source of items. A licence that forbids redistribution
  means you may publish ids and a fetch script but not the text.
- **Credentialed data (for example MIMIC from PhysioNet) cannot be redistributed** and has terms
  about where it may be processed. Check the current data use agreement before any text reaches an
  outside model, and ask the data steward about hosted-model use. When the terms are unclear, keep
  the work in a private-tier model and say so in the report.
- Never bundle upstream datasets in this skill or in a release of your benchmark unless the licence
  allows it. Pin each public dataset by version or hash, fetch it at run time, and keep the fetch
  script.
- A published benchmark paper's text and tables are theirs. Cite them; write your own items.
- Non-commercial or share-alike licences travel with copies: record them in the data card.

## 3.5 De-identification before anything leaves a private chat

If a case came from a patient record, remove identifiers before the case is copied, shared with a
rater who is not on the study, sent to a model that is not private, or stored outside the secure
environment. Use the `phi-deidentification` skill for structured data and `clinical-text-deidentification` for free text, and have a person review a sample of the output. De-identified is
a claim to test, not a label to apply: free text leaks through dates, rare conditions, names in
quotes and place names. When in doubt keep the case private.

## 3.6 Freeze

Write the final set, the guideline, the rubric and the scorer into a versioned folder, record their
hashes, and do not change them once the first paid run starts. A grader or case change after seeing
results makes the earlier scores incomparable; start a new version instead.
