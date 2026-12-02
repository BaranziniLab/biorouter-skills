# Causal graphs in code

A causal graph turns the assumptions into something that can be checked: which variables to adjust
for, which not to, and what the data should look like if the graph is right. Draw the graph from
subject knowledge before looking at estimates, and keep it small.

## Rules

1. **Never include every known variable.** A node earns its place by being on a path between exposure
   and outcome, or by being an unmeasured cause of two nodes. A graph with every column in the data is
   not a graph of the question; it only invites adjusting for mediators and colliders.
2. **Write the missing arrows deliberately.** The absence of an arrow is the strong claim. For each
   pair without an arrow, the person should be able to say why no direct effect is plausible.
3. **Include the unmeasured causes you suspect.** Mark them unobserved. An adjustment set that is
   valid only because a known confounder was left out of the picture is not valid.
4. **Mind time.** Put variables in the order they occur; a variable measured after exposure cannot be a
   confounder of it.
5. **Ask the person to confirm the graph** (see `assumptions.md`) before using it to choose
   adjustment variables. The code finds what the graph implies; it cannot say the graph is right.

## R with dagitty

```r
library(dagitty)
g <- dagitty('dag {
  Exposure [exposure]
  Outcome  [outcome]
  Severity [latent]
  Age -> Exposure
  Age -> Outcome
  Severity -> Exposure
  Severity -> Outcome
  Exposure -> Outcome
}')
adjustmentSets(g, type = "minimal")             # sets that block the backdoor paths
isAdjustmentSet(g, c("Age"))                    # FALSE when a latent confounder remains open
impliedConditionalIndependencies(g)             # testable consequences of the missing arrows
paths(g, directed = FALSE)$paths                # every path, to read before trusting a set
```

Read the result with care: with `Severity` latent there is no valid adjustment set from measured
variables, and that is the finding to report. A set that exists only after deleting a suspected
latent confounder is a sign the graph was edited to get an answer.

## Python with DoWhy

```python
from dowhy import CausalModel

model = CausalModel(
    data=df, treatment="exposure", outcome="outcome",
    graph="digraph { age -> exposure; age -> outcome; exposure -> outcome; }",
)
estimand = model.identify_effect(proceed_when_unidentifiable=False)
print(estimand)   # the backdoor set it found, and any instrument or front-door options
```

Keep `proceed_when_unidentifiable=False`. When it stops, the graph does not identify the effect, which
is an answer. DoWhy's refutation functions (random common cause, placebo treatment, data subset) are
checks that could fail; read them as in `assumptions.md`, and never as proof. The package versions and
their options change, so confirm them against the installed version before relying on this snippet.

## Checking the graph against the data

Every missing arrow implies a conditional independence. Test a few that matter (partial correlations
or conditional-independence tests) and look at the ones that fail: each one is an arrow the graph is
missing or a measurement problem. A graph that passes its testable implications is still not shown
correct, because arrows into unmeasured variables stay untested.

## The common structures, as the code sees them

| Structure | Pattern | In the adjustment set? |
|---|---|---|
| Confounder | X <- Z -> Y | yes |
| Mediator | X -> M -> Y | no, unless estimating a direct effect |
| Collider | X -> C <- Y | no (adjusting opens a path) |
| Descendant of a collider | X -> C <- Y, C -> D | no |
| Instrument | Z -> X -> Y, no other route from Z | not adjusted; used as the instrument |
| Proxy of a confounder | Z -> P, Z -> X, Z -> Y | partial adjustment only; say it is partial |

The graph does not tell you which estimator to run; for that, see `econometrics-toolkit`, and for
how far an unmeasured arrow could move the answer, `robustness-and-sensitivity-analysis`.
