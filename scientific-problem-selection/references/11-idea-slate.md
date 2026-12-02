<!-- Written for Biorouter in version 1.1.0, adapting the structure of the idea-creator skill and its idea-candidates template (wanshuiyin, MIT) and the gap taxonomy of medical-research-gap-finder (AIPOCH, MIT), with ideas from the brainstorming lenses of Orchestra Research (MIT) and from andrehuang's research-companion (MIT). Rewritten for biomedical research and for Biorouter's tools; see LICENSE-UPSTREAM and PROVENANCE.md. Line budget: under 200 lines. -->

# Idea slate (slate mode)

Use this when the person has a direction but no idea yet, or has one idea and needs to see what else is on the table. The product is a short ranked slate of candidate ideas, each with its best case and its strongest objection, plus a log of what was dropped and why. It does not pick for the person.

Every rule in "Rules for Every Mode" in SKILL.md applies here: concept-only searches, the ledger stays in the conversation, gates start undetermined.

## Step 0: Fix the frame before generating anything

Ask for the constraints first, because an idea that ignores them wastes the slate.

- Data and samples within reach (what exists, what access is already approved).
- Methods and instruments the team has, and the ones it could borrow.
- Time, budget and collaborators.
- What is off the table: human-subjects, animal or biosafety work that is not already approved, data the person may not use for this purpose.

If the direction is broad ("immunology", "aging"), do not ask the person to narrow it. Do a short landscape pass (Step 1), derive two or three concrete frames from it, and generate across them. Ask a question only when a missing constraint would change which ideas are possible at all.

## Step 1: A bounded landscape pass

Run five to eight concept-only queries (see search privacy in SKILL.md). Record each query, the source searched and the date in the conversation. Read titles and abstracts of the most relevant papers, not every hit. Note what has been tried, what the discussion sections call open, and where two groups disagree.

## Step 2: Name the predictable questions first

Write down the three to five questions that any competent lab in this area would ask next. They are the modal ideas: easy to think of, probably being worked on already. Keep them visible, flagged as predictable. The slate should hold some of them as honest baselines, but the rest of the slate should not be made of them.

## Step 3: Five gap lenses

Use each lens at least once. A lens is a prompt for finding a question, not a category to fill.

| Lens | The prompt | A biomedical example |
|---|---|---|
| Transfer | What works in system A and has never been tried in system B? | A spatial method proven in tumour tissue, tried on a fibrotic organ |
| Contradiction | Which two published findings conflict, with the conflict unexplained? | Two cohorts disagree on a biomarker's direction of effect |
| Untested assumption | What does the field treat as settled with no direct test? | A mouse result assumed to hold in human tissue |
| Regime or population | Which stage, tissue, dose range, ancestry group or time window has nobody looked at? | A pathway studied only in adults, never in the developmental window |
| Missing question | What diagnostic or baseline question has nobody asked? | How large is the batch effect that every reported difference sits on? |

Tag each candidate with the gap type it fills: knowledge, evidence, consistency, population, stage or context, method resolution, validation, mechanism-to-translation, or implementation. A candidate with no gap type is a wish, not an idea.

### Reject pseudo-gaps

A statement that would fit almost any disease area is not a gap. "Add single-cell data", "add clinical validation", "do a larger cohort", "integrate more omics" and "study the dynamics" are upgrades. Keep one only when it is tied to a specific unresolved question that the landscape pass showed, and write the question, not the upgrade.

## Step 4: Generate 15 to 20 candidates before judging any

Write each candidate as a card:

- **One line**: what would be done, in plain language, before any claim.
- **Hypothesis**: what you expect to find, and why.
- **Smallest test**: the cheapest way to learn something real.
- **Contribution type**: empirical finding, new method, resource, diagnostic, or theory.
- **Risk**: low, medium or high, in a few words why.
- **Effort**: days, weeks or months.
- **Lens and gap type**.
- **Dedup key**: a short slug of the hypothesis.

Generate first and filter later. Merge only near-identical candidates (same hypothesis), mechanically. Never drop a candidate in this step because it seems weak.

Keep each idea simple at its core: one mechanism and few moving parts, so that a colleague could restate it after hearing it once. If the novelty appears only after a second module is added, it is packaging.

When the person can give their own candidates before you add yours, ask for them first and write them down unchanged. Your additions come second, so the slate is not anchored on what you would say.

## Step 5: Eliminate only on checkable facts

Drop a candidate only for a reason that can be checked and stated in one line:

- the data it needs are not reachable, or not licensed for this use;
- it needs an approval or review the team does not hold;
- it needs more compute, samples or months than the stated budget;
- its first step is a patient, animal or wet-lab step the team cannot start.

Write each drop to the killed-ideas log with its reason. Do not drop on "implementation looks hard", "someone may have done it" or "reviewers may not care". Those are annotations: write a short `effort note`, a `prior work` note (two or three concept-only searches, with links) and a one-line `so what` (why the result matters whichever way it comes out). The novelty verdict is made later, in selection mode.

## Step 6: Best case and strongest objection

For each surviving candidate write:

- the best case: what would make this the paper people cite;
- the strongest objection a careful reviewer would raise, and whether it is answered or stays as a named risk;
- the most likely way it fails.

An objection is answered or recorded as a named risk. It is never answered by adding a module. A bold idea with a named risk can outrank a hedged idea with none. If every top pick is low-risk, name the high-upside candidate that most deserves a pilot and what result would convince you.

## Step 7: A cheap pilot on public data

For the top two or three, design the smallest pilot that gives a real signal, on public or already-held data that is licensed for the use.

- Time-box it and let the person set the budget.
- Write the interpretation before running anything: what a positive, a negative and a null result would each teach. A diagnostic or a clean negative can be a contribution.
- After the run, classify a negative as core hypothesis refuted, informative negative, or underpowered pilot. Do not eliminate by sign alone.
- A pilot never extends to a wet-lab, animal or patient step. Those steps need the person and their institution's review, and the agent does not start them.

## Output

A ranked slate in the conversation:

| Candidate | One line | Closest prior work | Pilot result | Effort | Why not first |
|---|---|---|---|---|---|

Then three logs, kept in the conversation:

- **Killed ideas**: name, kill reason, date, where it came from.
- **Switch log**: date, from, to, reason, whenever the active idea changes.
- **Open risks**: the named risks carried by the survivors.

Offer to move the top two or three to selection mode (`10-idea-stress-test.md`). If the person wants to save the slate, ask where, and write it to the absolute path they name.
