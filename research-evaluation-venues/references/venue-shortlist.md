# Building a tiered venue shortlist

> Adapted for Biorouter from the journal-selection skill of regisely/superpapers (MIT, Copyright (c) 2025 Regis A. Ely), at commit 805a9a7. Rewritten in Biorouter's words and extended for biomedical work. The licence text and the changes are in `LICENSE-UPSTREAM` at the skill root.

A shortlist is a plan with fallbacks, not a single guess. It is also built from sources that change every year, so nothing in this skill holds a journal list. Every fact about a venue is read from its own page in the current session and dated.

## Steps

1. **Name the field and the contribution level** from the abstract and from how ambitious the author wants to be. The field decides which rankings apply. Ask what the work adds (a new method, a resource, a confirmation, a negative result, a clinical finding), because article types differ between venues.
2. **Collect candidates** from where the closest related papers were published (the reference list of the paper itself is the best start), then from the field's society journals and from megajournals with a soundness-only review. Do not start from a prestige list.
3. **Open each candidate's official page** and confirm it is active, accepting submissions, and still covers the topic. Drop any journal whose scope, publisher or status changed. Record the URL and the date read.
4. **Rank with sources that fit the person's context.** Use more than one source and name it in the table:
   - Journal Citation Reports and SCImago (SJR) for most fields.
   - RePEc for economics, the ABS Academic Journal Guide for business and management, the Australian Research Council's ERA list for broad use, and Qualis/Capes for authors under the Brazilian evaluation system.
   - Field-specific lists where the field has them.
   Metrics are context. `journal-metrics-and-legitimacy.md` says what each one measures and what it cannot tell you.
5. **Check legitimacy** of every journal the person does not already know (`journal-metrics-and-legitimacy.md`).
6. **Check the policies that can block the submission** before ranking: preprint and embargo rules, data and code availability, reporting guidelines (CONSORT, STROBE, ARRIVE, PRISMA), ethics and registration statements, AI-use disclosure, funder public-access rules (`public-access-compliance.md`), and conference-proceedings overlap.
7. **Present five to eight options in one table** and mix the tiers: one or two ambitious, three or four realistic, one or two safe. Add a regional or national journal when the audience is regional. The fit column holds a reason in a sentence, not "interesting".
8. **State the fallback order.** The person should know which venue comes next if the first declines, what must change between them (format, length, a reporting checklist, anonymisation), and what can be reused. Venues that charge a fee or require exclusive consideration are marked as such.

## Table to fill

| Venue | Article type | Ranking and source | Review model | Typical time to first decision | Fees and open-access route | Policy blockers | Fit, in a sentence | Tier | Checked on |
|---|---|---|---|---|---|---|---|---|---|

Leave a cell blank, marked "not found", when the venue does not publish it. Never fill it from memory.

## Mistakes to avoid

- Keeping a static list of journals in a skill or a note: it goes stale.
- Offering only the top few journals without arguing fit.
- Leaving out regional or national journals when the work has regional relevance.
- Submitting to a journal not checked for activity and legitimacy.
- Copying rankings from memory. Rankings update quarterly or yearly.
- Reading a high impact factor as quality in a field with low citation rates. A first-quartile journal in a narrow field can have a lower factor than a second-quartile journal in a broad one.
- Naming one venue with no fallback.

## Before handing the shortlist over

- Every candidate was opened on its official page in this session and dated.
- Rankings come from a named source read today.
- The tiers are mixed and the fallback order is stated.
- No candidate failed the legitimacy check.
- Fees, review times and policy blockers are noted or marked not found.
- The person decides. A shortlist is advice, and the venue is the author's choice.
