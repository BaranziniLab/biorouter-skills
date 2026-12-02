# Compartmental epidemic models

## The models

| Model | States | Use | Basic reproduction number |
| --- | --- | --- | --- |
| SIR | susceptible, infectious, removed | infection with no latent stage, lasting or fatal removal | R0 = beta / gamma |
| SEIR | adds exposed (infected, not yet infectious) | a latent period matters to timing | R0 = beta / gamma (the latent period delays the epidemic, it does not change R0) |
| SIS | susceptible, infectious | infection that does not confer immunity | R0 = beta / gamma, and an endemic level exists above 1 |
| Age or group structure | one set of states per group | contact patterns, vaccination or severity differ by group | spectral radius of the next-generation matrix |

In `scripts/_dyn.py`, `sir` and `seir` use the frequency-dependent form: new infections are `beta S I / N`, with N the total of the closed population. State the form you use; density-dependent forms (`beta S I`) differ when N changes.

Meaning of the rates, which is where most errors begin: `gamma` is the recovery rate, one over the mean infectious period. `sigma` is one over the mean latent period. `beta` is the transmission rate: contacts per unit time times the probability a contact transmits. An exponential waiting time puts the most probability at zero duration; if the real distribution is peaked (a latent period near three days with little spread), use several exposed or infectious compartments in series, which gives an Erlang-distributed stay.

## R0 by the next-generation matrix

R0 is the expected number of secondary cases from one typical case in a fully susceptible population. For a model with several infected compartments, split the rate of change of the infected states at the disease-free equilibrium into F (new infections arriving) and V (transitions between and out of infected states). Then K = F V^-1 is the next-generation matrix and R0 is its spectral radius (the largest absolute eigenvalue).

- Rows and columns are the infected compartments only (E and I for SEIR, not S or R).
- F holds the new-infection terms and is non-negative. V holds the rest, with positive diagonal entries (ways out of a compartment) and non-positive off-diagonal entries (the flow into a compartment, entered with a minus sign).
- `scripts/epidemic.py r0` takes F and V directly (`assets/examples/ngm-seir.json`) or a group form. In the group form, `contacts[i][j]` is the contacts per unit time of one person of group i with persons of group j, `susceptibility` and `infectiousness` scale each group's part, and the script builds `F[i][j] = u_i c_ij v_j N_i / N_j` and `V = diag(gamma)`. With one group that is `u c v / gamma`. Contact matrices from surveys are often reported as contacts per person per day; check whether yours is already symmetrised for group sizes before using it.
- R0 above 1 means a deterministic introduction grows; below 1 it dies out. The threshold does not say how large an epidemic will be, or how fast it grows.
- R0 describes a fully susceptible population. After spread, immunity or an intervention, the quantity that matters is the effective reproduction number, R0 times the susceptible share (and times any contact reduction).

Method sources: Diekmann, Heesterbeek and Metz (1990) for the matrix; van den Driessche and Watmough (2002) for the F and V construction used here.

## Final size

With no waning, no births and no intervention, a closed SIR or SEIR epidemic satisfies `ln(S0 / Sinf) = R0 (N - Sinf) / N` when everyone starts susceptible or infectious (no initial removed). `scripts/epidemic.py simulate` solves this independently and prints how far the integrated run is from it; a gap above about 1e-4 of N (after the epidemic is over) means a coding or tolerance problem. Two caveats the script flags: the run must have finished (infectious near zero) before final size means anything, and with an intervention or waning the relation no longer holds, so the check is skipped.

## Interventions

A contact reduction that applies between two times is a piecewise model: integrate each segment with the state carried over, so the solver never steps across the switch. `simulate` takes `intervention: {t_on, t_off, reduction}` where `reduction` multiplies beta in the window (0.4 means contacts fall to 40 percent). Report what was assumed about timing, compliance and what happens at lifting. A timed intervention is a scenario, not a prediction of what a population will do.

For other interventions: vaccination moves people from S to a protected compartment at a rate or a schedule; imperfect vaccine protection splits the susceptible pool by vaccination status; isolation moves cases out of the infectious pool at a rate. Write the new rules into the specification before changing code.

## Fitting and reporting epidemics

- Observed counts are rarely the states. Reported cases are a delayed, under-reported, day-of-week-affected function of new infections. Write the observation model and fit through it.
- Early-growth data identify the growth rate (beta - gamma in SIR, a function of beta, sigma and gamma in SEIR) far better than they identify beta and gamma separately. Expect a ridge, check it with `profile_likelihood.py` (the `sir_infected` model), and fix one parameter from outside knowledge or report the combination.
- State the population, the time unit, whether the time series is cases, admissions or deaths, and the ascertainment assumption.
- Do not turn a scenario run into a forecast. A forecast needs out-of-sample evaluation against held-out data, and the report says so.

## Stochastic behaviour near the start

With few infectious people, chance decides whether an introduction takes off. For an SIR or SEIR introduction by `I0` infectious people the extinction probability of the early branching process is `(1 / R0)^I0` for R0 above 1. A deterministic model started from `I0 = 1` always grows when R0 is above 1; a stochastic one dies out with probability 1 / R0. See `stochastic-and-agent-based.md`.
