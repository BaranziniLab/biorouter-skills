# Report checklist

Tick each item or write why it does not apply.

**Question and model**

- [ ] One-sentence question; what the model is not for
- [ ] States with unit and kind; rules with constants and units
- [ ] Parameter table with status (measured here, from a source, assumed, estimated) and source
- [ ] Initial conditions and how they were set; observation model
- [ ] Conservation laws and non-negativity stated and checked

**Numerics**

- [ ] Solver and tolerances named; stiffness considered
- [ ] Tolerances tightened by a stated factor, change in reported quantities shown
- [ ] A second solver or a closed form agrees
- [ ] Conservation drift and minimum values reported; nothing clipped
- [ ] Events and interventions handled by segments or events

**Stochastic and agent-based**

- [ ] Method (exact, tau-leap, agent-based) and the step if any
- [ ] Master seed recorded; one stream per replicate
- [ ] Replicate count justified by precision; running estimate stable
- [ ] Early-extinction share against the branching-process value
- [ ] Threshold for a major outbreak stated; runs active at the end reported
- [ ] Comparison with the ODE; agent-based model written up with ODD

**Estimation**

- [ ] Problem definition (observables, noise model, conditions, parameters with scale and bounds)
- [ ] Number of starts and how many reached the best objective
- [ ] Residuals checked; held-out window or experiment scored
- [ ] No estimate sitting on a bound unreported; no change to bounds or priors after seeing results unlogged

**Identifiability**

- [ ] Structural status and method
- [ ] Profile intervals; open intervals reported as open
- [ ] Action for each non-identified parameter

**Sensitivity**

- [ ] Output named; ranges with reasons; log scale where needed
- [ ] Design size; doubling shows the ranking holds
- [ ] Indices with intervals; failed runs reported, not dropped

**Safety and data**

- [ ] Any outside model code inspected before running; preflight output kept
- [ ] No serialised file from anyone else loaded
- [ ] Human data classified before loading; only aggregates printed
- [ ] Budget stated before long runs; distinct seeds recorded

**Reporting**

- [ ] Software and exact versions; how to rerun
- [ ] Scenarios are conditional statements; no forecast without out-of-sample evaluation
- [ ] Limits stated; no clinical or policy recommendation
