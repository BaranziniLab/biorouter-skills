# Enzyme kinetics

> **Source.** The data-preparation table, the inhibition-mechanism table and the gotchas are adapted from the ToolUniverse `tooluniverse-enzyme-kinetics` guide (Apache-2.0, Shanghua Gao and the ToolUniverse team), rewritten in Biorouter's words. `scripts/kinetics.py` is Biorouter's own. No upstream code ships here, and the guide's SABIO-RK and BRENDA lookups are not part of this skill.

Michaelis-Menten model: `v = Vmax [S] / (Km + [S])`. The script fits it by nonlinear regression, never by a double-reciprocal plot.

## Preparing the data

| Issue | What to do |
| --- | --- |
| Initial velocities | `v` must be the rate in the linear phase, under about 10 percent of substrate used. An endpoint or a plateaued rate gives the wrong Km and Vmax. The script cannot check this from a table, so it says so in every result. Check the progress curves. |
| Substrate range | Span about 0.2 to 5 times Km, with the points spread, not clustered. The script reports the range in units of Km and flags a Km outside the range or a range that covers too little of it. |
| Units | One substrate unit and one velocity unit. `--conc-unit` and `--time-unit` name them. |
| kcat | `kcat = Vmax / [E]total` needs the molar active enzyme concentration, in the same concentration unit as the velocities, and velocities per the stated time. Give `--enzyme-conc`; without it no kcat is printed. Never report a turnover number from velocities alone. |
| Points | At least 5 distinct substrate concentrations; 7 or more allow the substrate-inhibition check. |

## Substrate inhibition

If velocity rises and then falls at high substrate, one Km is wrong. With 7 or more concentrations the script fits `v = Vmax S / (Km + S (1 + S/Ksi))` as well and flags it when AICc is better by more than 2. Do not report a Michaelis-Menten Km in that case.

## Inhibition mechanism

Provide velocities at 0 and at least two inhibitor concentrations over a range of substrate. `kinetics.py inhibition` fits all four models globally and ranks them by AICc.

| Mechanism | Apparent Km | Apparent Vmax | Notes |
| --- | --- | --- | --- |
| Competitive | rises | unchanged | beaten by more substrate |
| Uncompetitive | falls | falls | binds the enzyme-substrate complex only |
| Non-competitive (pure) | unchanged | falls | same Ki for E and ES |
| Mixed | changes | falls | `alpha` is the ratio of the two Ki values; `alpha` large approaches competitive, small approaches uncompetitive, 1 is non-competitive |

The mixed model contains the other three, so it always fits at least as well; AICc penalises its extra parameter. Models within 2 AICc units are not distinguished, and the script lists them. Decide a mechanism from the pattern of shifts across several inhibitor levels and a second experiment, not from one number. Tight-binding inhibitors (enzyme concentration near Ki) need the Morrison equation, which is not implemented.

## Ki from an IC50

`kinetics.py ki` applies Cheng-Prusoff: competitive `Ki = IC50 / (1 + S/Km)`, uncompetitive `IC50 / (1 + Km/S)`, pure non-competitive `Ki = IC50`. It needs the substrate concentration and a Km measured in the same assay. It does not apply to tight binding or to a mechanism you have not established.

## Traps

- **Lineweaver-Burk for final numbers** over-weights the lowest-substrate points. Use it for a quick picture only.
- **Km outside the tested range** is not a Km. Widen the substrate range.
- **Allosteric or multi-substrate enzymes** need the Hill equation or the multi-substrate form. A single-substrate hyperbola on them gives numbers with no meaning.
- **Parameters are only as good as the initial-rate measurement.**

## Where this page differs from the ToolUniverse guide

The guide's `EnzymeKinetics_calculate` tool and its R-squared gate (0.98) are replaced by the script's AICc comparison and the range-in-Km check. The substrate-inhibition model comparison, the global four-model inhibition fit and the explicit unit and enzyme-concentration rules for kcat are additions. The guide printed a mechanism label from a single tool call with an inhibitor type supplied; here the type is estimated and ranked.

## References

Cheng Y, Prusoff WH. Relationship between the inhibition constant (K1) and the concentration of inhibitor which causes 50 per cent inhibition (I50) of an enzymatic reaction. Biochem Pharmacol 1973;22:3099-3108. Cited from memory of the literature, not re-read here.
