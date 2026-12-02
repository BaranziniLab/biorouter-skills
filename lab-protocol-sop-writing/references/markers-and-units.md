# Markers, units and calculations

## The two markers

- `[NEEDS INPUT: what is needed]` marks a required value or decision that the sources and the person have not given. The document cannot be used until someone supplies it. Examples: a centrifuge speed, an incubation time, a supplier, an acceptance limit, a waste route.
- `[ASSUMED: value, why]` marks a routine, low-consequence choice made to keep the draft readable, with the reason, so the person can see and change it. Examples: using "microcentrifuge tube" for an unstated tube type, writing steps in an order the source implies, "room temperature taken as the lab's usual range".

Rules:

1. Put the marker in the same cell or sentence as the value, never in a footnote.
2. A value that came from a source carries no marker but carries its location in the last column.
3. A safety-critical value is never `[ASSUMED]` (see `safety-lines.md`). If you are not sure whether a value is safety-critical, treat it as such.
4. Do not stack assumptions: a step that depends on an `[ASSUMED]` value for its own quantity is `[NEEDS INPUT]`.
5. Do not clear a marker because the draft looks tidier. Only the person, from a source or their own method, clears one, and the revision history says who and when.
6. End the hand-over with the list of open markers, riskiest first.

The linter counts both markers and reports each line that carries one.

## Units

- Write the unit after every number. Use SI or the lab's customary units and use one spelling throughout: `µL` (or `uL` if the lab uses it, not both), `mL`, `mg`, `g`, `mM`, `µM`, `°C`, `min`, `h`, `s`.
- Concentrations: say which kind. A percentage is `% (w/v)`, `% (v/v)` or `% (w/w)`; molar, mass per volume and fold dilutions are not interchangeable. "1:10" is stated as "1 part in 10 total" or "1 part plus 9 parts", whichever the source means, or `[NEEDS INPUT]`.
- Centrifugation is given as relative centrifugal force (`× g`) with the rotor named. Revolutions per minute alone depend on the rotor radius and are not portable; write the rpm only with the rotor, or `[NEEDS INPUT]`.
- Temperature is a number and a unit. "Room temperature" is written once, with the range the lab uses.
- Time is a number and a unit, with the tolerance the source gives. "Briefly", "a few minutes" and "overnight" become a number or `[NEEDS INPUT]`; "overnight" is written as a range in hours.
- Volumes and masses state the total they belong to ("to a final volume of 50 mL") and the order of addition when it matters.
- Do not convert units silently. If a conversion is needed, show it.

## Calculations

For every preparation calculation (a dilution, a stock, a master mix, a buffer):

1. State the formula in words, then with the numbers and units.
2. Give the source of each input (the stock label, the source's recipe, the person) and write `[NEEDS INPUT]` for any input that has none.
3. Carry the units through, and say how many significant figures the result is reported to.
4. Show the check: recompute the final concentration from the amounts you wrote.
5. Mark with `[CHECK BY SECOND PERSON]` any calculation that sets the amount of a hazardous material, a radioactive material, a drug or an infectious dose. The marker asks a second trained person to repeat it independently before use.

Worked pattern, with invented numbers:

```
Dilute stock to working solution
C1 x V1 = C2 x V2
C1 = 10 mM (label on the stock bottle; person)   C2 = 100 µM (source, step 3)   V2 = 50 mL (source, step 3)
V1 = (100 µM x 50 mL) / 10 000 µM = 0.5 mL
Check: 0.5 mL x 10 mM / 50 mL = 0.1 mM = 100 µM
```
