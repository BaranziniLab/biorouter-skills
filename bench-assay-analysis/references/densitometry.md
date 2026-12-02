# Western blot densitometry

Biorouter-written. `scripts/densitometry.py` does not read images. Quantify bands in your image software (a local background for each band, the same box size, no saturated pixels) and export the numbers.

## Linear range first

Intensity is proportional to protein only over a range that depends on the antibody, the detection method and the exposure. A load series of one lysate (`load`, `intensity`) shows where it holds. `densitometry.py linear-range` finds the widest run of at least 4 consecutive load levels whose line has r squared at least 0.98 and where every level is within 15 percent of the line (conventions, printed). Levels flagged saturated are left out. The result gives the intensity range to use as `--target-range` or `--normalizer-range`. Do this separately for the target and for the normaliser, since they saturate at different loads. Re-do it when the antibody lot, the exposure or the imager changes.

A linear range under 4-fold is a warning: most lanes will fall outside it. Lower the load or the exposure.

## Normalisation

- **Total protein** (a stain on the membrane or a stain-free gel) is the better normaliser for most work; it is measured across the whole lane and does not depend on one housekeeping protein. A single housekeeping band can change with treatment, is often saturated at the load that makes the target visible, and varies in linear range.
- `densitometry.py normalize` takes `sample`, `group`, `target`, `normalizer` (and optional `blot`, `saturated`). It excludes any lane with a saturated band, or whose target or normaliser lies outside the stated range, and lists each exclusion with its reason. Ratios are `target / normaliser`, divided by the mean ratio of the control lanes **on the same blot**, then summarised on the log scale per biological replicate.
- It flags a normaliser whose group mean differs from the control by more than 20 percent (a convention): then it is not a valid loading control for that treatment.
- Without both ranges the result carries a finding that linearity was not verified.

## Unit and layout

Lanes on one blot share a membrane, a transfer and an exposure. They are not independent replicates of a biological question. Run the biological replicates (different animals, cultures or days) on separate blots, or include the blot as a factor in a mixed model (`experimental-unit.md`). A ratio to the control on the same blot is one way to remove a blot effect; it does not remove the need for independent replicates. If the same biological sample runs on two blots, give both rows the same `sample` and the script averages them on the log scale.

## Traps

- Saturated bands: the loss of linearity compresses the large values, making a real 3-fold look like 2-fold. Never quantify a band the imager flags saturated, and never correct for it.
- A background box that includes a smear from the neighbouring lane.
- Quantifying a band that does not run at the expected size.
- Reporting a fold change with no interval from one blot.
- Stripping and reprobing without checking the normaliser's signal is the same.
