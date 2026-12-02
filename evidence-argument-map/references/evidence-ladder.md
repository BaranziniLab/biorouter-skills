# Evidence ladder and the two tests

Use the strongest evidence that is practical for the question. A higher rung can still be stale,
off topic or too broad for the claim next to it.

1. **Direct current observation**: a reproduced result, command output, an inspected artifact or a
   measurement made for this question.
2. **Authoritative primary source**: the original study, a registered dataset, a regulation, the
   official documentation or the first-party repository.
3. **Independent corroboration**: competent sources that rest on different underlying evidence. Two
   papers that analyse the same cohort are one source of evidence, not two.
4. **Explicit inference**: a conclusion whose premises and assumptions are written in the map.
5. **Weak proxy**: a related measure, benchmark, case report or anecdote that does not test the
   exact claim.
6. **Unsupported assertion**: confidence, repetition or polished language with nothing behind it.

Name the rung in the edge note when it matters ("rung 5, a surrogate end point").

## Source-region test

Before you write an evidence node, answer each question from the source itself.

- Which exact sentence, table, figure, page, section or line range does the node rely on?
- Does that region entail the node's text, or only discuss the same subject?
- Are its date, version, population and conditions right for the claim?
- Is it independent, or copied from another source already in the map?
- What context would reverse or narrow the reading?

If you cannot locate the region, write an `unknown` node instead of an evidence node. If you only
saw an abstract, say so in the excerpt and the edge note, and do not let it carry a
decision-changing step alone.

## Edge test

| Relation | Use it when | Common counterfeit |
| --- | --- | --- |
| `supports` | the source gives more reason to accept the target | topical similarity |
| `contradicts` | both cannot hold under the same scope and conditions | different dates, doses or populations |
| `qualifies` | the source narrows the scope, strength or applicability | hiding inconvenient evidence |
| `missing` | a specific absent fact blocks the target or could reverse it | a generic "more research is needed" |

A difference in scope is a `qualifies` edge, not a `contradicts` edge, until you have shown that
the two statements cannot both be true in one setting.
