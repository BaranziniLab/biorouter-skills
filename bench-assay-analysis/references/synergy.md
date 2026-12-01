# Two-drug synergy reference models

> **Source.** The choice of model by the data you have, the scale conversion and the gotchas are adapted from the ToolUniverse `tooluniverse-drug-synergy` guide (Apache-2.0, Shanghua Gao and the ToolUniverse team), rewritten in Biorouter's words. `scripts/synergy.py` is Biorouter's own; none of the upstream code ships here.

"Synergy" means more than a null model of additivity predicts, and the models define additivity differently. The first decision is which model, set by the data you measured. State it before looking at the result.

## Which model

| You measured | Model | What `synergy.py` gives |
| --- | --- | --- |
| A, B and A+B at one dose pair | Bliss independence: `E = Ea + Eb - Ea*Eb` | excess = observed minus expected |
| Several dose pairs | Highest single agent (HSA): `E = max(Ea, Eb)` | excess over the better agent |
| Single-agent dose-response curves plus combinations | Loewe additivity | expected effect that satisfies `da/Da(E) + db/Db(E) = 1`, and the interaction index at the observed effect |
| The classical Chou-Talalay design | Combination index | the interaction index with `--emax 1` fixes both curves' maximum at 1 |
| A full dose by dose matrix | ZIP | not implemented; use SynergyFinder and report its settings |

The three implemented references use the **fitted single-agent curves**, not the single wells at the pair, so a noisy single well does not move the expectation. Bliss assumes independent action, Loewe assumes the two drugs are the same drug at different potency; they disagree for some combinations. That is expected. Pre-specify one, report another as a check, and do not choose the model that gives synergy.

## The scale

`--scale` is required. `fraction` is inhibition from 0 to 1. `inhibition-percent` divides by 100. `viability-percent` becomes `1 - viability/100`. An effect far outside 0 to 1 stops the run: the most common error is reading percent viability as a fraction.

## Reading the output

- `excess_bliss`, `excess_hsa`, `excess_loewe`: observed minus expected, on the 0 to 1 scale. There is no universal cutoff. The ToolUniverse guide's plus or minus 10 points is a rule of thumb; this script instead compares the Bliss excess with the **noise** at that pair: replicate wells at the pair (2 or more), or `--assay-sd` from historical replicates. With neither, no pair is called, and the result says so.
- `interaction_index`: below 1 is more effective than Loewe additivity, 1 is additive, above 1 is less. It is unstable when the observed effect is near a fitted plateau, and the script marks those pairs.
- Replicates at one dose pair in one plate share a plate effect. They estimate pipetting noise, not repeatability between experiments. For a claim, repeat the matrix on separate days and summarise the excess across experiments (`experimental-unit.md`).

## Traps

- **Ceiling.** When the expected effect is above 0.95 there is no room to show an excess. The script marks it.
- **Needs real curves.** Each agent needs at least 4 single-agent dose levels (three parameters are fitted). A curve with a parameter at a bound is flagged.
- **Extrapolated single doses.** A combination whose single-agent dose lies outside that agent's tested single range gets a finding.
- **Synergy is not efficacy.** Report the absolute combination effect as well. A synergistic pair can still be weak.
- **Dose and ratio dependence.** Synergy can hold at one ratio and not another. For a matrix, describe the region, not one number.
- **In vitro synergy does not carry over to a person.** PK, toxicity and schedule decide that.

## Assumption written into every result

Effect is normalised to the untreated control, so it is 0 at zero dose, and each single agent follows a Hill curve `Emax * z / (1 + z)`. If your readout has a floor above 0, normalise first.

## Where this page differs from the ToolUniverse guide

The guide's Loewe, ZIP and Combination Index come from a ToolUniverse tool the guide calls; here Loewe and the index are computed from the fitted curves in the script, and ZIP is left to SynergyFinder. The guide's plus or minus 0.10 call is replaced by a noise-based reading.

## References

Bliss CI. The toxicity of poisons applied jointly. Ann Appl Biol 1939;26:585-615. Loewe S. The problem of synergism and antagonism of combined drugs. Arzneimittelforschung 1953;3:285-290. Chou TC. Theoretical basis, experimental design, and computerized simulation of synergism and antagonism in drug combination studies. Pharmacol Rev 2006;58:621-681. Yadav B et al. Searching for drug synergy in complex dose-response landscapes using an interaction potency model. Comput Struct Biotechnol J 2015;13:504-513 (ZIP). Cited from memory of the literature, not re-read here; check before quoting.
