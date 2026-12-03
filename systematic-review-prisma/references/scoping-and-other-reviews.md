# Scoping reviews, rapid reviews and umbrella reviews

> Original wording. The scoping-review stages draw on wentorai's scoping-review-guide (MIT; see
> `LICENSE-UPSTREAM`). The frameworks named here are published methods; read the primary papers
> before you cite them: Arksey and O'Malley (2005), Levac, Colquhoun and O'Brien (2010), Peters
> and colleagues for the JBI manual (2020), Tricco and colleagues for PRISMA-ScR (2018), Shea and
> colleagues for AMSTAR 2 (2017).

## Which review is this

| Question | Review type |
| --- | --- |
| "What does the literature on X look like, and where are the gaps?" | Scoping review |
| "Does X work, and by how much?" | Systematic review, with a meta-analysis if studies can be pooled |
| "What do existing reviews on X conclude?" | Umbrella review (a review of reviews) |
| "What is the best answer we can give in weeks?" | Rapid review, labelled as one |
| "Give me background on X" | Narrative review; use `references/literature-review.md` and label it narrative |

A scoping review maps. It does not estimate an effect, so it does not pool and does not grade
certainty. Do not describe one as systematic evidence of benefit.

## Scoping review

**Question in PCC form.** Population, Concept, Context. Write them down; they define the search and
the charting form. Example shape: "Among [population], what is known about [concept] in [context]?"

**Stages.** The classic five, with the later refinements:

1. State the question (PCC) and the purpose of the map.
2. Find studies: several databases, grey literature, reference lists. Log every string and count.
3. Select studies. The eligibility criteria may be refined once as familiarity grows, and each
   change is dated and logged. Pilot the criteria on a sample before the full screen, and have
   two reviewers screen, at least for the pilot and for a check sample (AI-assisted screening
   follows `references/ai-assisted-screening.md`).
4. Chart the data on a form piloted on several studies.
5. Collate and report: counts by year, place, design and population; themes; gaps. Optionally
   consult stakeholders (the sixth stage in the refinements) and say whether you did.

Register the protocol (OSF is the usual home; PROSPERO does not take scoping reviews in general).
Report with PRISMA-ScR (see `references/prisma-2020-manuscript-map.md` for where its items go).

**Appraisal is optional**, and when skipped the report says so and does not draw conclusions about
the strength of any finding.

**Charting form fields** to start from: report identifier, year, country, design, population and
sample, concept or intervention as described, outcome as measured, setting, funding, key findings
in the authors' words, stated limitations. Add only what the question needs.

## Rapid review

A rapid review trims named steps to save time. Pick the cuts in advance and list them in the
methods: for example one reviewer screens and a second checks a sample, one database set, a date
limit, English only. Say what each cut risks. Label the result "rapid review" in the title and
abstract. A rapid review is not called systematic. For a time-boxed brief on a clinical or
biological topic, use `references/rapid-evidence-brief.md`.

## Umbrella review

Include systematic reviews, not primary studies. Assess each review's quality with AMSTAR 2 (its
sixteen domains and its rule that a critical flaw lowers the whole rating come from the
publication; do not paraphrase the instrument from memory). Then handle overlap: many reviews cite
the same trials, so counting reviews counts those trials again. Build a matrix of reviews by
primary study, report the corrected covered area, and either choose one review per question by a
rule fixed in advance or present the overlap openly. Do not pool results across reviews.

## Reviews of qualitative studies

Use `references/qualitative-evidence-synthesis.md`.

## Evidence maps

A map is the scoping review's usual product: a table or figure of how much evidence exists for
each combination of intervention and outcome (or concept and context). Build figures from the
charting table with `references/evidence-map-figures.md`.

## What the PRISMA flow looks like here

A scoping review reports the same flow counts (identified, de-duplicated, screened, sought,
assessed, included) with one change: a count of "studies included" and a count of "reports
included" are both shown. Check the arithmetic with `scripts/prisma_flow_check.py`.
