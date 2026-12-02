# The rubric-only form

Use this when there is no evaluator you can run, and you need a structured comparison of three to five designs, prompts, abstracts, protocols or implementation options. It is lighter than the full search and weaker: nothing here is held out, so its verdicts are provisional.

## Steps

1. **Define the task.** The objective, the non-negotiable constraints, the evidence or tests that exist, the number of candidates, and what counts as a failed one. Write them before generating candidates.
2. **Write the rubric.** Three to seven named criteria with weights that sum to one. Say how each is judged and what evidence it needs. Add anchors if you have them (see calibrated scoring in `gates-and-review.md`). Fix the rubric before you see the candidates.
3. **Generate materially different candidates.** Different in mechanism, not wording (forced diversity in `search-loop.md`). For each: the core idea, assumptions, expected upside and failure mode.
4. **Score with evidence.** Each score cites the evidence or test behind it. Say where a score is a judgement.
5. **Prune** with a short reason each.
6. **Refine the strongest once**, taking the best elements of the others, and say what you took. One refinement, not a loop.
7. **Keep the comparison.** Return the rejected alternatives in compact form so the choice can be reopened.

## Limits

A score you assigned yourself is provisional. If the result will be used for a decision that matters, or if you are about to call a candidate best, send it for review by a different model family or the person (the acceptance rule). State what would change the recommendation. If any candidate can later be tested against a real evaluator, switch to the full search for that part.

## Return

The objective, the rubric, the candidate table with scores and evidence, the pruned candidates and reasons, the refined winner, the checks still needed and who has reviewed it.
