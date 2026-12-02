<!-- Added in 1.1.0 (story and structure track). Adapted in part from yuan1z0825/nature-skills (Apache-2.0) and Orchestra Research AI-Research-SKILLs (MIT); see LICENSE-UPSTREAM. -->
# Argument skeleton

Build the skeleton from recorded evidence, before any section is drafted. The skeleton is a
set of links; a link with no evidence is written down as missing, never filled with prose.

## The chain

1. **Stakes:** who is harmed or blocked by the open problem, in one sentence a reviewer in the
   field accepts without a citation fight.
2. **Named limitations:** the specific limits of current practice, each tied to a cited source
   or marked as a hypothesis (see `introduction-argument.md`).
3. **Idea:** the one move this paper makes in response.
4. **Obstacles:** what made the idea hard to carry out or hard to believe.
5. **Components:** the parts of the study or method that overcome each obstacle.
6. **Contributions:** one to four statements, each falsifiable and each mapped to a result.

## Map every link to the evidence record

Keep a sidecar table, in a separate file, so each contribution and each obstacle names a
planned result ID (`R` IDs in `consistency_manifest.json`) and claim ID (`C` IDs). Do not add
columns to `claims.csv`: `scripts/audit_claims.py` requires its headers to match the schema
exactly and rejects any extra column.

| Link | Statement (author's words) | Result ID | Claim ID | Status |
|---|---|---|---|---|
| Contribution 1 | A fictional example: the risk score separates high and low readmission risk in the held-out clinic cohort | R004 | C012 | credited |
| Obstacle 2 | Calibration drifts across sites | none | none | orphan |

## Link tests and grades

Run these tests on the table before drafting. Grade each finding, and report the counts.

| Test | Failure | Grade |
|---|---|---|
| Every contribution maps to at least one result that exists or is planned with a named analysis | An uncredited contribution claim | **blocking** |
| Every obstacle is answered by a component and tested by a result | An orphan obstacle | **major** |
| Every component serves an obstacle | A component that answers nothing | minor |
| Each contribution is falsifiable: a reader could say what result would refute it | "We study X" or "extensive experiments" | major |
| Stakes and limitations are cited or marked as hypotheses | An unsupported stakes sentence | major |
| Title, abstract and contribution list say the same thing | Claim level differs between them | major |

A blocking finding stops drafting of the Introduction until the person either supplies the
result, narrows the contribution, or drops it. Never keep the contribution and soften the
verb to hide the gap.

## Confirmatory and clinical work

The prespecified primary outcome is contribution 1. Secondary and exploratory results fill
later contributions and are labelled. If the primary outcome was null, the skeleton says so and
the contribution is the estimate and its interval, not a rescued secondary finding.

## Next

`introduction-argument.md` turns the skeleton into Introduction prose.
`contribution-first-narrative.md` decides which contribution leads when the evidence is uneven.
