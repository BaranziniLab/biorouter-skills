# Choosing and laying out the model

The structure should follow the natural history of the condition and the way the interventions act
on it. Draw it before coding: states or events, the arrows between them, and what each arrow
depends on (age, time in state, history, treatment).

## The main types

| Type | Use when | Limits |
| --- | --- | --- |
| Decision tree | Short horizon, events happen once, no recurrence, little time structure (a diagnostic strategy, an acute episode, a one-off procedure) | Cannot represent repeated events or long follow-up without growing very large |
| Markov cohort (state-transition) | Chronic or recurring conditions, a small number of health states, risks that depend on current state and age | The model forgets history unless states are added. Many states multiply fast. Uses one cohort, so it cannot hold individual variation |
| Partitioned survival | Oncology and similar settings where fitted survival curves for progression and death are the data | Does not model transitions explicitly. Needs care when curves cross or are extrapolated |
| Individual-level state-transition (microsimulation) | Risks depend on individual history, several interacting characteristics, or the cohort mix matters | Slower, needs many simulated individuals, and has its own sampling noise |
| Discrete-event simulation | Timing of events, competing events and limited resources matter (queues, capacity, scheduling) | Needs more data and more code. See `simulation-optimization` for the simulation side |
| Dynamic transmission | Infection spreads, so benefit to others depends on coverage (vaccines, screening for infectious disease) | A static cohort model will miss herd effects, so using one needs a stated reason |

Decision trees often sit in front of a Markov model: the tree handles the first events and each
branch ends in a state of the Markov model.

## Markov cohort models in practice

- **Cycle length.** Short enough that more than one event per cycle is rare, long enough to keep
  the model fast. A year is common for slow conditions, a month or a quarter for fast ones. The
  transition probabilities must be set for the chosen cycle (see `inputs.md`).
- **States.** Mutually exclusive and exhaustive, with an absorbing death state. Keep as few as the
  question allows.
- **Memory.** A Markov model has none. Add tunnel states (a state split by time since entry) when
  risk depends on time in state, or use time-dependent probabilities indexed by the cycle.
- **Age and time.** Background mortality from a current life table rises with age, so the matrix
  changes by cycle. Do not use one fixed mortality for a lifetime horizon.
- **Half-cycle correction.** Events fall on average mid-cycle, but the simple model counts
  everyone's state at the start of the cycle for the whole cycle. Averaging adjacent rows of the
  trace (the trapezoid rule) is the usual fix and matters when cycles are long. State whether it
  was used. Barendregt (2009) explains why the correction is better built into the calculation
  than argued about.
- **Discounting** is applied per cycle on the time at the start of the cycle, using the cycle's
  time in years.
- **Transition costs and one-off events.** Costs or QALY losses that happen on entering a state
  (a hospital admission, a procedure) belong on the transition, not spread across the time in
  state. Count them once.
- **Competing risks.** From a state with several exits, build probabilities from rates (see
  `inputs.md`), not by adding raw probabilities from separate studies.

## Microsimulation

- Simulate individuals one by one with their own characteristics and history. It lets later risk
  depend on earlier events and handles several interacting conditions.
- It has two kinds of uncertainty that must not be confused. First-order uncertainty is the random
  path of one individual. Second-order uncertainty is the uncertainty in the parameters. Run
  enough individuals that first-order noise is small, then draw parameters in an outer loop for the
  probabilistic analysis, or fit a simpler model to the results (a metamodel) when this is too slow.
- Use the same random numbers for each strategy for the same simulated individual where possible
  (common random numbers). It cuts the noise in the difference between strategies.
- Krijkamp and colleagues (2018) is a practical tutorial for building one in R.

## Discrete-event simulation

- Entities move through events at times drawn from distributions, and they may compete for
  limited resources. It is natural when waiting, capacity or scheduling is part of the question.
- Time to event is the unit of data, so survival-analysis inputs fit well.
- The ISPOR-SMDM report on discrete-event simulation (Karnon and colleagues, 2012) lists when to
  prefer it and what to document.

## Structural uncertainty

The same data can support different structures. Run alternative structures (an added state, a
different survival curve family, a different treatment effect over time) as scenarios and report
how much the result moves. Where two structures are equally plausible, say so and show both.

## Sources to cite

- Roberts M, et al. Conceptualizing a model: a report of the ISPOR-SMDM Modeling Good Research
  Practices Task Force-2. Value in Health 2012;15(6):804-811.
- Siebert U, et al. State-transition modeling: a report of the ISPOR-SMDM Modeling Good Research
  Practices Task Force-3. Value in Health 2012;15(6):812-820.
- Karnon J, et al. Modeling using discrete event simulation: a report of the ISPOR-SMDM Modeling
  Good Research Practices Task Force-4. Medical Decision Making 2012;32(5):701-711.
- Pitman R, et al. Dynamic transmission modeling: a report of the ISPOR-SMDM Modeling Good
  Research Practices Task Force-5. Value in Health 2012;15(6):828-834.
- Sonnenberg FA, Beck JR. Markov models in medical decision making: a practical guide. Medical
  Decision Making 1993;13(4):322-338.
- Barendregt JJ. The half-cycle correction: banish rather than explain it. Medical Decision Making
  2009;29(4):500-502.
- Krijkamp EM, et al. Microsimulation modeling for health decision sciences using R: a tutorial.
  Medical Decision Making 2018;38(3):400-422.
