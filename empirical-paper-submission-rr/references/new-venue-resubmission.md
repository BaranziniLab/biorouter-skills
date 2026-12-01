# Resubmission to a new venue

Adapted from the `resubmit-pipeline` skill in Auto-claude-code-research-in-sleep (ARIS, by
wanshuiyin; MIT; see `LICENSE-UPSTREAM`), with its tool orchestration, reviewer-model settings and
command names removed and its steps written for a person or an agent working by hand.

Use this when a paper that is already polished was rejected or withdrawn and must move to a
different venue under tight time, with these hard limits: no new experiments, no bibliography
changes, no changes to the paper's framework or claims, and never overwriting the earlier
submission. If a prior reviewer's concern can be met only by new experiments, new proofs or a new
framework, stop and tell the authors; this procedure does not apply, and the paper needs the
ordinary route of analysis, then writing, then this screen.

## Inputs

1. The polished paper as it went to the first venue, with its source and compiled PDF.
2. The target venue's template, style files and rules sheet.
3. The earlier reviewers' reports, one file each. Without them there is nothing to absorb; ask for
   them.

## Phase 0: physical isolation

The new submission lives in a new folder beside the old one. Create it with a command that fails if
the folder already exists, so a second run can never overwrite a submission. Copy the sources in
(sections, macros, figures); do not symlink and do not include files from the old folder by
relative path, because a symlink breaks a zip export and a shared include lets a change in one
submission alter the other. Write a fresh main file for the new template, copying only the title,
authors, abstract and section includes from the old one. Keep one bibliography file path that the
new main file names directly.

## Phase 0.5: health check and anonymity

Before any edit:

- compile on the new template and count pages against the new limit; if compilation fails, fix the
  build first;
- if the venue is blind, run `scripts/anonymity_scan.py` with the authors' names, affiliations,
  lab, project and grant terms; the five layers are surface identifiers, self-citation phrasing,
  acknowledgement and funding blocks, references to the earlier venue or its reviews, and
  internal links and codenames. The last two layers matter as much as the first three: a line such
  as "as the reviewers of venue X asked" identifies both the lab and the earlier rejection;
- list leftover revision markers and colour edits from the camera-ready cycle and decide whether
  the new venue wants them.

Write the counts, scan results and marker list to a baseline note.

## Phase 1: audit without editing

Record, as detect-only notes: theorems or derivations the earlier reviewers attacked and whether
the restatements agree with the main statement; every number in the text against the results
files; every citation sentence whose citation does not support it, with the fix written as a
softened sentence, not a bibliography edit.

Then break each earlier report into atomic concerns in a table of stable ids (W1, W2, ...): source,
severity (critical, major, minor), type (assumption, novelty, scope, rigor, experiment coverage,
framing), whether it can be fixed in text, and the recommended fix. Example rows:

| id | severity | type | text-fixable | fix |
| --- | --- | --- | --- | --- |
| W1 | major | scope | yes | Narrow the theorem's title to the regime the proof covers; add the qualifier to the abstract |
| W2 | critical | experiment coverage | no | State in the limitations that this comparison is left for future work |

## Phase 2: targeted text edits under an allowed-edits list

Write the list before editing: which files may change (section text, the main file), which may not
(bibliography files, style files, the old submissions, the template), and which operations are
forbidden (adding a citation or a bibliography entry, adding a theorem or lemma, adding a number,
percentage or metric not already in the paper). Every edit cites a concern id or an audit finding;
an edit with no id is rejected.

Work in at most two rounds. After each round, take a snapshot of the folder, diff it against the
previous snapshot, check the diff against the allowed-edits list, re-check any changed derivation
and re-check any changed number. Multi-round drift is the main risk here: one softening in round
one and another in round two can add up to a change of framing. A third round happens only if the
authors approve it.

Stop when all three hold: no new critical or major text-fixable concern remains, the paper meets the
page limit, and none of the audits reports a blocking finding.

## Phase 3: adversarial read

Have a reader who did not edit the paper try to make the strongest argument for rejection. Treat the
result as a report of residual risk, not as instructions. Split it into points fixable in text under
the limits (queue for one extra round if the authors have budget) and points that are not (write
them as an escalation note: what cannot be fixed under your limits, so you can decide before
submission whether to relax a limit or pick another venue).

## Phase 4: final build and report

- Compile on the new template, check the page count, the bibliography and figure overflow.
- Re-run the number check so no edit introduced an unsupported claim.
- Diff the new main file and sections against the old ones for the authors to skim.
- Write one report: source folder, target venue, files used, every artifact above, the hash of
  every input read, every decision the authors made at a checkpoint, and every limit that was
  overridden with its reason. A report that omits an open obligation is wrong.
- Only then upload.

## If the paper is over the page limit

Cut in this order and stop when it fits, each step staying within the allowed-edits list: compress
the conclusion's future work; tighten hedging in the abstract and introduction; move marginal
figures to the supplement; move extended proofs and remarks to the supplement, leaving the
statements and a line of intuition in the text; replace related-work prose by a comparison table.
Never remove experiments, theorems or citations. If it still does not fit, report that the limits
cannot be met at this venue.

## Verdicts

Close with one of: ready (all gates passed), ready with open concerns (listed), blocked (name the
cause: folder exists, build fails, anonymity scan hit, review reports missing, page shrink
exhausted, or a concern outside the limits), or not a resubmission (no prior reviews; use the
ordinary route).
