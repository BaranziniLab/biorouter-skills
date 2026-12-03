# Pre-submission audit of your own manuscript

Use this when the person is the author and wants the paper checked before it goes to a journal, a
preprint server or a co-author round. It is the author-side mode of manuscript-peer-review. The
referee-side mode (reviewing someone else's submission) has its own gate in SKILL.md and does not
share anything with this page.

Written for Biorouter. No text from an outside project is copied here; the ideas it draws on are
listed in the skill's provenance record.

## Gate: what may leave the machine

The manuscript is the person's own, but it is rarely theirs alone.

1. Ask who else holds rights in it: co-authors, a funder embargo, a clinical partner, a data provider
   with terms on unpublished results. Their material stays confidential until they agree otherwise.
2. Work locally. Do not paste manuscript passages, tables or unpublished numbers into a public search
   engine, a citation service, a grammar tool or a hosted model the person has not approved for this
   paper. Say which model and service the session itself is running on and let the person decide.
3. Literature searches use keyword groups (a disease, a method, a gene symbol, a year range), never a
   sentence copied from the draft.
4. If the person pastes in a referee report, an editor letter or a decision, treat it as confidential
   to the journal process and apply the same rule.

If the person does not approve a hosted model for the text, stop after this page's checks that need no
text, and tell them which checks were skipped.

## Scope and output

Ask for the target venue and article type, the study type, and the stage (first submission, resubmission,
preprint). Produce one board: a table of findings, each with an ID (`A1`, `A2`), a location, a severity,
the evidence, and the fix. Do not rewrite the paper unless asked; the audit names problems and, where
cheap, a replacement sentence.

## One severity scale

| Severity | Meaning |
|---|---|
| BLOCKING | A reader or editor would reject or distrust the paper on this alone: a claim with no support in any result, a number that disagrees with its own table, a missing approval or consent statement, undisclosed data or code that the journal requires. |
| MAJOR | The conclusion is weaker than written, or a reviewer will almost certainly ask for new work: no control for the headline effect, no validation on independent data, an analysis that does not match the design. |
| MINOR | Clarity, labelling, formatting or small reporting gaps that do not change what the paper can claim. |

Readiness verdict from the counts, never from a feeling: any BLOCKING means not ready; no BLOCKING and
more than three MAJOR means ready only after another revision round; no BLOCKING and at most three MAJOR
means ready once each MAJOR has a stated fix or an honest limitation. The counts come from the board.
Count them by reading the board, or with a script the person runs; never estimate a total.

If the person also ran the optional kill argument (`kill-argument.md`), a verdict of "blocks" there withholds a
favourable signal here whatever the board counts say, because it names a point the manuscript does not answer.
The kill argument and its verdict are labelled simulated; they add no BLOCKING count of their own.

## Weight the checks by study type

Spend the effort where reviewers of this kind of paper look first.

| Study type | Look hardest at |
|---|---|
| Clinical trial or prospective clinical study | Registration and prespecified outcome, allocation and masking, attrition, harms, the primary analysis population |
| Observational or epidemiological | Confounding, selection, exposure and outcome definitions, missing data, whether causal words are earned |
| Wet-lab or animal study | Replicates and what a replicate is, controls, blinding, antibody and reagent validation, whether the figure shows every data point |
| Computational method or tool | Baselines and their tuning, leakage between training and test data, ablation of the claimed component, runtime and failure cases, code release |
| Resource, dataset or database | Provenance, licence, versioning, coverage and known gaps, access route, a use case that someone else could repeat |
| Qualitative | Sampling logic, coding procedure, reflexivity, how quotes were chosen, saturation claims |
| Review or meta-analysis | Search strategy, inclusion rules, risk of bias per study, handling of heterogeneity, registration |

Pick the one or two rows that fit. A paper can sit in two rows (a clinical prediction model is both
clinical and computational).

## Structural checks

Work through these on the whole text before the finer checks.

1. **Every aim has a home.** List the aims or questions in the introduction. For each, find the Methods
   section that sets it up, the Results section that tests it and the sentence in the Discussion that
   answers it. An aim with no result is a finding; so is a result that answers no stated aim.
2. **The headline effect is isolated.** Find the main claim of the abstract. Is there a control,
   comparison arm or ablation that separates the claimed cause from its alternatives? If the effect is
   attributed to a component, a drug, an exposure or a feature and nothing isolates it, record it as
   MAJOR with the label "attribution unverified".
3. **Numbers agree.** The same quantity must read the same in the abstract, text, tables, figure
   legends and supplement. Check sample sizes, denominators, percentages and intervals. Report mismatches
   by location; do not recompute silently.
4. **Claims match evidence.** Use claim-evidence-integrity for the full claim-to-source pass. Here, only
   flag the words that outrun the design (causal verbs on associations, "validated" on a single split,
   "generalizes" from one site).
5. **Limitations are specific.** A limitation that names the actual threat to the main claim is worth
   more than a paragraph of generic caveats.
6. **Data, code and ethics statements exist and are true.** Accession numbers resolve, code is where
   the paper says, approvals match the work described.

## Nearest-work comparison

Reviewers know the closest prior papers. Find them first.

- Build three to six keyword groups from the paper's topic, method and population. Search with those,
  not with text from the draft.
- Use literature-landscape-review for the search and the table when it is installed; otherwise run the search yourself and keep the same table. For each nearest paper record what it
  did, what this paper adds, and the sentence in the introduction that says so.
- Anything the paper claims as first, novel or the only must survive this table. If a close paper
  exists and is not cited, that is a MAJOR finding.

## Dispatch, do not duplicate

This audit does not redo work other skills own. Route, then fold the results into the board.

| Question | Skill |
|---|---|
| Sentence clarity, structure and flow | scientific-prose-review |
| AI-sounding prose | anti-ai-writing |
| Claim, number and citation support | claim-evidence-integrity |
| Figure legibility and consistency | figure-qa |
| Journal fit, scope and what the venue expects | research-evaluation-venues |
| LaTeX build and submission files | latex-manuscript-workbench |
| Code and data reproduce the reported numbers | replication-package-audit |
| Drafting or restructuring the text | scientific-manuscript-writing |

If a named skill is not installed, say so and do that check by reading, with the same board format.

## Methods-paper self-review

For a paper whose main product is a method, answer each of these with pass, needs revision, or needs
new experiment, and give the evidence for the answer.

1. Is the problem defined well enough that someone else could say whether a result solves it?
2. Are the baselines current, run by the authors with equal tuning effort, and reported with variance?
3. Does the evaluation avoid leakage, and is the split described?
4. Does an ablation show the claimed component matters?
5. Are failure cases and costs (time, memory, labels needed) reported?
6. Can the result be repeated from what is released?

"Needs new experiment" goes on the board as MAJOR. Do not write a number into the paper that no run
produced.

## Advisory wording checks

These four patterns are about how limits are written. They are advisory: they never remove a real
limitation, and the paper must still say what is true.

| Pattern | What to look for | Usual fix |
|---|---|---|
| Negative overreach | A local failure written as a verdict on the whole approach ("the method does not work") | Say where and under what conditions it failed |
| Local result read as universal | One dataset, site or cohort written as a general fact | Name the setting in the sentence |
| Process narration in Results | "We first tried A, then B, then C" in the results text | Keep the final analysis; move the history to Methods or the supplement if it matters |
| Late self-negation | A new doubt introduced in the last paragraph that the paper never developed | Move the point to the limitations section with its consequence, or remove it if it is not a real limit |

## Close the audit

End with the board, the readiness verdict and its counts, the checks skipped and why, and the list of
files and services that saw manuscript text. Keep the board; responding-to-reviews.md reuses its IDs
when reviewers later raise the same points.
