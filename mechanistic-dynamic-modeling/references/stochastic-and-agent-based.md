# Stochastic and agent-based models

## When ODEs are not enough

An ODE model describes the mean of many independent events. It misses what matters when numbers are small: whether an introduction dies out, the timing spread of a peak, the chance that a rare species is lost, switching between states in a gene circuit, the variance of an outcome. Run a stochastic version of the same rules, compare its ensemble with the ODE, and report where they differ.

## Gillespie's stochastic simulation algorithm (SSA)

The exact method for well-mixed reaction systems (Gillespie, 1977). With total event rate `a0`, draw the waiting time from an exponential with rate `a0`, pick the event with probability proportional to its rate, apply it, repeat. In `scripts/stochastic.py` the events are infection, progression and recovery. It is exact and slow: the cost grows with the number of events, which grows with the population. The script refuses `ssa` above N = 20,000; use tau-leaping there.

## Tau-leaping

Take a fixed step `tau` and apply many events at once. The script uses the binomial form: each compartment's exits in a step are `Binomial(count, 1 - exp(-rate * tau))`, so no count can go negative. The error is controlled by `tau`: the rule is that rates must not change much within a step, so `tau` must be below one over the fastest rate (the script enforces this). The convergence check is the same as for an ODE step: halve `tau`, rerun with the same master seed, and see whether the quantity you report moves. Poisson leaping can drive counts below zero; clipping them is a hidden change to the model.

## Agent-based models

Each individual is a record with state and, if needed, location, links and attributes. Use one when who meets whom matters: contact networks, spatial structure, individual histories, behaviour that depends on state. The cost is more assumptions to state and many more ways to be wrong.

`stochastic.py --method abm` is a deliberately small template: well-mixed random contacts, a per-contact transmission probability `beta / contacts_per_time`, binomial progression. With uniform random mixing it must agree with the SSA; that agreement is its test. Move to structure (a network, households, age groups) only after the unstructured version reproduces the ODE and the SSA, so a disagreement later has a known source.

Write an agent-based model up with the ODD protocol (Overview, Design concepts, Details; Grimm and colleagues), so another person can rebuild it. Include the update order (synchronous or asynchronous) and the time step, because both change results.

## Seeds, streams and replicates

- Record one master seed. Spawn one independent stream per replicate from it (`numpy.random.SeedSequence(master).spawn(n)`), so a replicate can be rerun alone and results do not depend on how many replicates ran before.
- Never reuse one seed across replicates or restarts: identical restarts look like confirmation.
- A change that is only compared fairly between scenarios uses common random numbers: the same stream for the same replicate in each scenario. Say when you did.
- Report the library, version and generator (`default_rng` uses PCG64).

How many replicates? Enough that the quantity reported is stable to the precision stated. For a proportion, the standard error is `sqrt(p (1 - p) / n)`, so a share near one half known to within 0.05 (one standard error) needs about 100, and to within 0.02 about 625. For a mean, the standard error is the standard deviation over `sqrt(n)`. Plot a running estimate against the number of replicates; if it is still moving, the number is too small. `stochastic.py` reports a finding for fewer than 100 replicates and gives Wilson intervals on shares.

## What to report from an ensemble

- The share of runs that die out early and the share that take off, with an interval. Compare with the branching-process value `(1 / R0)^I0` as a check.
- Among major outbreaks, the distribution (mean, 5th and 95th percentiles) of final size and peak, not the mean alone. Keep the threshold that defines a major outbreak in the report and show that the conclusion does not depend on it.
- The ODE solution for the same parameters, so the reader sees what the deterministic model misses.
- Runs still active at the end of the horizon, which a short horizon turns into a truncated result.
- Time to extinction or to threshold as a distribution.

## Checks that catch most errors

1. Closed-form limits: a pure death process has an exponential waiting time; a birth-death process has a known stationary distribution; the mean of many SSA runs of a linear system equals its ODE.
2. Population conservation in a closed model, every step.
3. Rerun with the same master seed and get the same numbers.
4. Rerun with a different master seed and see the spread.
5. Change the method (SSA, tau-leap, agent-based) and see agreement within the intervals.

## Cost and limits

Agent-based runs with a million agents, hundreds of replicates and several scenarios are large. State the count of runs, memory and wall time before launching, and keep long runs in Biorouter's visible, cancellable background work. Raw trajectories for every replicate are rarely needed; store summaries and a handful of example trajectories.
