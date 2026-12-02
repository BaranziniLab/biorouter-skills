# Sources and what they are used for

> **What this is.** The sources this skill adapts or points to, and what was and was not checked
> when it was written.
> **Status:** Current as of 2026-12-01.
> **Audience:** the agent and anyone maintaining the skill.

## Adapted

- **Clinical trial protocol skill** from the `anthropics/life-sciences` repository, folder
  `clinical-trial-protocol-skill`, Apache-2.0, read at commit b39023a4 on 2026-12-01. This skill
  keeps its overall approach: collect the intervention first, research similar trials, draft the
  template's sections in order in stages, and keep the stages' results in files so that the work
  can stop and resume. It follows the section order of the NIH and FDA template that skill
  carries. The wording is new. The upstream skill's calculator, its scripts and its fixed
  question prompts were not taken.
- **The NIH and FDA clinical trial protocol template** for phase 2 and 3 trials under an IND or
  IDE, a work of the National Institutes of Health and the Food and Drug Administration. This
  skill describes its structure and does not reproduce it.

## Ideas only

- The `mims-harvard/ToolUniverse` clinical trial protocol skill, read at commit 23168a55 as
  data. Its split between a feasibility review and a drafting step shaped the intake step here.
  No text or code from it was used, and none will be until an independent reviewer has read the
  named files.

## What was not checked

The regulations, guidance and registry rules named in the references are named only, to orient
the agent. The author did not re-read their text on the build date, and this skill states none
of their numbers, windows or thresholds. Open the primary text and say so when you rely on a
detail. The SPIRIT 2025 statement (Chan et al., BMJ 2025;389:e081477) is the checklist the
protocol sections correspond to for randomised trials; the checklist is not reproduced.
