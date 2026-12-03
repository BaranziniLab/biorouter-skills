# Statistics hand-off

> **What this is.** What the draft passes to `clinical-biostatistics`, what it takes back, and
> how section 9 is written.
> **Status:** Current.
> **Audience:** the agent.

Section 9 of the protocol is statistical. This skill writes the structure and takes the
content from the person's biostatistician or from `clinical-biostatistics`. It never computes a
sample size, an event count, an effect size, a power or an interim boundary itself.

## What to send

Hand over, as a short plain-text brief with no product name unless the person approves it:

- the primary endpoint, its type (binary, continuous, time to event, count) and timing;
- the design: parallel or crossover, number of arms, allocation ratio, superiority,
  non-inferiority or equivalence, blinding;
- the assumptions the person states, each with its source: the control arm's expected value or
  rate, the effect to detect, the variability, the dropout expectation, the event rate for time to
  event endpoints, the alpha and the power;
- the planned analyses the person already has in mind, interim looks and subgroups.

If an assumption is missing, do not fill it. Ask the person where it comes from. A value copied
from a registry record is a finding to cite, not a justification by itself; say so.

## What to take back

Take the calculation's output as returned: the method, every input and the resulting number,
with its name and date. Put them in section 9.2 exactly. If the output carries caveats, such as a
non-inferiority margin that still needs a clinical justification, write them into the draft as
`[TBD: biostatistician]` items.

For non-inferiority and equivalence designs, the margin is a clinical and regulatory decision.
Do not choose one. Write `[TBD: margin and its justification]`.

## Sections to leave to the biostatistician

- 9.1 hypotheses, if the person has not stated them in words.
- 9.2 sample size, including the allowance for dropout.
- 9.3 analysis populations, unless the person gives their definitions.
- 9.4 the detailed analysis plan, multiplicity control, interim analyses and stopping boundaries,
  handling of missing data, sensitivity analyses and subgroups.

Say that the protocol's statistical section must be reviewed and signed off by a qualified
biostatistician before submission. Offer to open `clinical-biostatistics` for the analysis plan
and the trial reporting items, and return with the output.

## Consistency checks

After the biostatistician's input, check that the sample size in the synopsis, section 4 and
section 9.2 is one number, that the primary analysis is the one named in section 3, that the
analysis populations match the definitions in section 9.3, and that every secondary endpoint has
an analysis or an explicit "descriptive only".
