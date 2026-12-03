# PRISMA 2020: where each item goes in the manuscript

> This map is Biorouter's own wording. It numbers the items of the PRISMA 2020 statement and says
> where to put the answer and which part of this skill produces it. It does not reproduce the
> checklist. The checklist and the explanation and elaboration paper are the authority and are
> licensed CC BY 4.0: Page MJ, McKenzie JE, Bossuyt PM, et al. The PRISMA 2020 statement: an
> updated guideline for reporting systematic reviews. BMJ 2021;372:n71.
> doi:10.1136/bmj.n71. Download the current checklist from https://www.prisma-statement.org and
> fill it in. Extensions have their own checklists: PRISMA-ScR for scoping reviews (Tricco and
> colleagues, 2018), PRISMA-DTA for diagnostic accuracy, PRISMA-S for the search. The sibling
> reporting guide for AI use is in `references/ai-use-reporting.md`.

Item numbers below are the statement's. Sub-letters (for example 13a to 13f) split one item; take
the checklist's wording for them.

| Item | Part of the paper | What to write | Made by |
| --- | --- | --- | --- |
| 1 | Title | Name the design ("systematic review", "meta-analysis", or both) | You |
| 2 | Abstract | The structured abstract checklist (separate from this one) | You |
| 3 | Introduction | Why the review is needed, against what is known | You |
| 4 | Introduction | The question in PICO or PCC form | Protocol |
| 5 | Methods | Eligibility criteria and how studies were grouped for each synthesis | Protocol |
| 6 | Methods | Every source searched, with the date each was last searched | Search log |
| 7 | Methods, supplement | The full strings for every source, as run | Search log |
| 8 | Methods | Who screened, how many people per record, any automation, and how conflicts were resolved | Screening files; `references/ai-assisted-screening.md` |
| 9 | Methods | How data were collected, from whom, whether extraction was checked, any contact with authors, any automation | Extraction table |
| 10 | Methods | Outcomes sought and every other variable extracted, with decision rules | Protocol |
| 11 | Methods | The bias tool, who applied it, any automation | Appraisal files |
| 12 | Methods | The effect measure for each outcome | Protocol; `references/continuous-outcomes.md` |
| 13 | Methods | How studies were selected and prepared for synthesis, how results were tabulated, the model, heterogeneity, subgroup and sensitivity methods, software | Synthesis plan |
| 14 | Methods | How bias from missing results was assessed | Synthesis plan |
| 15 | Methods | How certainty was assessed | Certainty table |
| 16 | Results | The flow of records, with reasons for full-text exclusions; list near-misses | `scripts/prisma_flow_check.py` |
| 17 | Results | A table of each study's characteristics | Extraction table |
| 18 | Results | Bias judgments for each study | Appraisal files |
| 19 | Results | Each study's results, with effect and precision | Extraction table |
| 20 | Results | Each synthesis: results, heterogeneity, sensitivity | Analysis output |
| 21 | Results | Assessment of missing results for each synthesis | Analysis output |
| 22 | Results | Certainty for each outcome | Certainty table |
| 23 | Discussion | Findings in context, limitations of the evidence and of the review, implications | You |
| 24 | Methods | Registration and protocol; changes from them | Registry record; deviation log |
| 25 | Declarations | Funding and support, and the funder's role | You |
| 26 | Declarations | Competing interests of the review authors | You |
| 27 | Declarations | Where the data, code and templates are available | You |

## Using the map

1. Fill the official checklist as you write, not at the end. Give a page or line for each item.
2. Run `scripts/prisma_flow_check.py` on the counts before you draw the figure, and make the
   figure from those counts.
3. Any item that does not apply gets "not applicable" and a reason, never a blank.
4. Item 8, 9 and 11 are where automation is declared. Name the tool, its version, what it did and
   how a person checked it.
5. Where the review is a scoping review use PRISMA-ScR, not this map. Where it is a diagnostic
   accuracy review add PRISMA-DTA's items.

## Using the checklist's text

If you want the checklist's own wording in a manuscript or an appendix, copy it from the official
source and cite the paper above as the source with the licence (CC BY 4.0,
https://creativecommons.org/licenses/by/4.0/). Do not retype it from this skill, and say if you
changed it.
