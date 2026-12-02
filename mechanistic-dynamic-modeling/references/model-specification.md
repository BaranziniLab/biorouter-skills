# Model specification

Write the model down before running it. A model nobody can read back cannot be checked, and most failures in this field are specification failures that a simulation then dresses up as results.

## The specification, in order

1. **The question.** One sentence a result could answer: "How fast does the infected pool grow in the first two weeks, and how does that change if contacts fall by 40 percent?" A model without a question grows until it cannot be tested.
2. **State variables.** Each state has a meaning, a unit and a kind (amount, concentration, count, proportion). Write whether a count is of people, cells or molecules. Mixing amounts and concentrations is the commonest silent error: a rate written for concentration applied to an amount, or the reverse, in a model with a compartment volume.
3. **Rules.** Each flow between states, with its rate law and the unit of its constant. Mass action, saturating (Michaelis-Menten, Hill), delayed, switching on a time or a threshold. Name which rules are mechanism, which are phenomenology (a smooth cap added to keep numbers sane), and which are convenience.
4. **Parameters.** For each: symbol, unit, value or range, and status. Status is one of: measured in this work, taken from a source (name it), assumed (say why that value), estimated here. A parameter table with a status column is the most useful single thing in a report.
5. **Initial conditions.** Every state at time zero, and how it was set. An epidemic seeded with one infectious person behaves differently from one seeded with 100, and a deterministic model started with a fraction of a person is making a claim.
6. **Boundary and forcing.** What enters and leaves the system, and what is imposed from outside (an input schedule, a contact reduction, a drug washout). Boundary species in SBML are held fixed by the model; say so.
7. **Time.** The unit, the span, and why that span.
8. **Observation.** What is measured and how it relates to the states: the whole state, a sum, a scaled sum (a reporter signal), a delayed or under-reported count. The observation model matters as much as the dynamics, and it is where structural identifiability is most often lost (a scale factor times an unknown initial amount cannot be separated).

## Checks to write down while specifying

- **Dimensional consistency.** Every term of every equation has the unit of the left side divided by time. A check by hand is cheap and catches most errors. For a larger model use a units library (see `physical-science-computing`).
- **Conservation.** List what should be constant: the total population in a closed epidemic, the sum of a chemical species weighted by stoichiometry, a mass. In a model with a compartment volume the conserved quantity is the amount, not the sum of concentrations; the concentration sum is only conserved at constant volume. For an open system, an invariant must come from the actual stoichiometry and boundary, not from habit.
- **Non-negativity.** Which states cannot go negative, and whether the rules keep them so. A flow out of a state that does not vanish as the state goes to zero can drive it negative.
- **Equilibria and limits.** What the model does at zero, at saturation and at long times. Compare with something you know: a closed form, a published value, a limiting case. A hand-solvable special case (one compartment, first order) is the best test of the code that will run the full model.
- **Identifiability.** Look ahead: if two parameters appear only as a product in what is observed, say so now and plan to fix one or report the product. See `identifiability.md`.

## Choosing the kind of model

| The system | Reach for |
| --- | --- |
| Large numbers, well mixed, smooth behaviour | ODEs |
| Small numbers (tens or fewer of an entity), noise matters, extinction or switching | A stochastic simulation of the same reactions (Gillespie), then compare with the ODE |
| Heterogeneous individuals, networks, space, rules about who meets whom | An agent-based model, described with the ODD protocol (overview, design concepts, details) so another person can rebuild it |
| Spatial gradients | PDEs, outside this skill; `computational-fluid-dynamics` and `physical-science-computing` cover neighbours |
| Likelihood out of reach but the simulator runs | Simulation-based inference (`simulation-based-inference.md`) |

Start with the simplest model that can answer the question, check it, and add structure only where a check or a data pattern demands it. Record each addition and the reason.

## Parameter sources

A literature value carries its own context: the population, the assay, the definition (is a "latent period" the time to infectiousness or to symptoms?), and whether it is a rate or a mean duration. Convert carefully: for an exponential waiting time with mean duration D the rate is 1 / D, and a gamma-distributed duration needs several compartments, not one. A rate of 0.1 per day and a probability of 0.1 per day are different quantities and give different results over a time step.

Use `assets/model-spec-template.md` as the page to fill.
