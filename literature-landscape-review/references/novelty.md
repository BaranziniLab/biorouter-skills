# Novelty mode

Check whether an idea, method or claim has been done. This is an early gate, not a verdict on a project. It starts with a Search run (see [search.md](search.md)), with the concept-only rule: queries carry the concepts, never the person's unpublished data or wording.

## 1. State the claims

Read the idea and pull out **three to five load-bearing claims**: what the method is, the problem it solves, the mechanism, and what separates it from the obvious baselines. For a finding rather than a method, state the result, the system and the comparison. Show the claims to the person and let them correct them before searching.

## 2. Search each claim

For each claim:

- Run **at least three differently worded queries** (the field's name for it, a mechanism-first wording, and a problem-first wording).
- Search the **method** and the **setting** separately. A method may be old and its use in this setting new, or the reverse.
- Cover the sources that hold unpublished or early work: preprint servers (the last six months especially, because fields move), trial registries for clinical ideas ([trial-registries.md](trial-registries.md)), funded-project databases when a route exists, and patents (a prior-art search belongs to `patent-drafting`'s prior-art mode; link to it, do not run a patent search from here).
- Read the abstract and the related-work passage of every paper that may overlap.
- Log every query.

## 3. The closest work

Build a table of the closest prior work, one row per paper with its identifier:

| Paper | Year | Venue or server | What overlaps | What differs |
|---|---|---|---|---|

Run each paper through the verifier. A paper that cannot be verified is marked unverified, not dropped and not cited as fact.

## 4. Judge under the verdict limits

The reviewer is an independent pass: a subagent on a different model when one is available, otherwise a fresh-context pass labelled as the same model. Give it the claims, the table and the verdict limits below. Use the block as written; it bounds how the reviewer judges, never how widely you search.

```
NOVELTY VERDICT LIMITS (these bound how you judge, never how widely you search)
Search exhaustively; judge calibrated. Two failures waste months equally:
passing an idea a published paper already contains, and killing a viable idea
because the territory has neighbors.
1. Proximity is information, not a verdict. Someone working nearby goes in the
   report; it is not by itself a reason to reject.
2. ABANDON has exactly one qualification: a specific published paper already
   contains this result. Name that paper. No named paper, no ABANDON.
3. Crowded-but-deltaed is PROCEED: state the delta in one sentence a reviewer
   could verify. Thin or contested delta is PROCEED WITH CAUTION: say what
   would make it carry, not why it should die. CAUTION is not a safe middle:
   if you cannot name the specific thing that makes the delta thin, the
   verdict is PROCEED.
4. Concurrent or competing work is not a veto. That is a race: report it and
   let the user decide whether to run it.
5. A direct attack on a central problem is legitimate novelty when nobody has
   executed it well. "This area is hot" does not mean "this area is taken."
6. This check is an early gate, never the last one: more triage, pilots, or
   external review still stand between any idea and a paper. A wrongly passed
   idea dies cheaply at one of them; a wrongly killed idea is never seen
   again. When torn between two verdicts, choose the more permissive one.
Say plainly when an idea clears the check. Do not manufacture overlap.
```

Also hold to these:

- Novelty can sit in the combination or the finding even when each claim alone is known. Known parts arranged to reveal something unknown are new. Judge the idea, not each claim in isolation.
- "Applying X to Y" earns novelty by what the application reveals: a non-obvious interaction, a failure mode, an insight. Judge the revelation, not the template.
- If the method is not new but the finding would be, say so.
- Check the method and the experimental setting, both.

## 5. The report

```markdown
## Novelty check

### The idea
One or two sentences.

### Claims
1. Claim. Closest work: paper (identifier). What stays unknown or different: the delta.

### Closest prior work
| Paper | Year | Venue | Overlap | Key difference |

### Verdict: PROCEED | PROCEED WITH CAUTION | ABANDON
- Basis: the delta in one sentence a reviewer could verify. For CAUTION, the specific thing that makes it thin and what would make it carry. For ABANDON, the named published paper.
- Concurrent work (a race, not a veto): ...
- What a reviewer would cite as prior work: ...

### Suggested positioning
The delta, stated honestly in one sentence.

### Search record
Queries, sources and dates, from the log; sources that could not be searched.
```

Use "not located within the documented search", never "nobody has done this". Say plainly when the idea clears the check. Do not give a numeric novelty score: a number implies a precision the process does not have.

## 6. After the verdict

The verdict is advice. The person decides. A PROCEED idea next goes to pilots or triage (see `scientific-problem-selection`, whose stress test calls this mode). A CAUTION or ABANDON verdict comes with the papers to read, so the person can disagree with the evidence rather than with a score.
