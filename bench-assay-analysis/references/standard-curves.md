# ELISA and other standard curves

Biorouter-written. `scripts/standard_curve.py` has `fit`, `linearity` and `recovery`.

## Fit and back-calculate

Fit the standards (4PL, 5PL, or linear with optional weights `1/y`, `1/y2`). Weight when the spread of the signal grows with the signal, as it does for most colorimetric and luminescent readouts; an unweighted fit then lets the high standards decide the curve and the low end back-calculates badly. State the weighting. Standards that are plainly wrong are removed with `--drop-standard CONC`, listed in the result, and the curve is refitted without them; do not remove a standard because it fails the recovery test and then report the range as if it had not.

Back-calculate each standard from its signal and compare with its nominal value: **recovery** is mean back-calculated over nominal, **CV** is the spread of the replicate back-calculated values.

## The quantifiable range

The range is the longest run of consecutive standards (at least 3) that pass: recovery 80 to 120 percent and replicate CV at most 20 percent. Those are conventions for research use and are printed with the result. An assay with a validation plan (accuracy and precision within 20 percent at the LLOQ and within 15 percent elsewhere, in the usual bioanalytical convention) uses its own limits, and the validation itself belongs to `regulatory-quality-systems`.

- **LLOQ** is the lowest standard in the run, **ULOQ** the highest. A signal on the curve below the LLOQ is "below LLOQ" and above the ULOQ "above ULOQ". Neither gets a number. A signal beyond the curve's own plateau has no inverse and is reported as such. A value reported from the flat part of a 4PL has an enormous interval and is not information.
- The limit of detection (distinguishing from blank) is a different quantity from the LLOQ. Do not report one as the other.
- A sample far above the ULOQ is diluted and rerun. Do not report "greater than" a number you have not measured as if it were a concentration.

## Unknowns and dilution

The unknowns file carries `signal` and `dilution` (write 1 if none). The script back-calculates the in-well concentration, checks it against the range, and multiplies by the dilution. Samples are never reported from outside the range, however neat the number.

## Dilution linearity (`linearity`)

Several dilutions of one sample, each corrected by its factor, should give the same concentration. The script uses only dilutions whose in-well value falls inside the range, requires at least 3, and gives the CV across them and each as a percent of the mean. A drift with dilution means a matrix effect, a hook effect or a non-parallel standard (the sample does not behave like the standard).

## Spike recovery (`recovery`)

`recovery = (spiked - unspiked) / added`, all in the same in-well concentration unit, with both wells inside the range. Report it per matrix, not as one number for all samples. Low recovery points to matrix interference or a standard diluent that does not match the sample.

## Traps

- Fitting a 4PL to standards and reading unknowns off the plateau.
- Averaging signals across plates with different curves instead of back-calculating each against its own plate's standards.
- Reporting a precision from wells on one plate as the precision of the assay.
- Using an extrapolated blank-subtracted value below the lowest standard.
- Reading concentration from the optical density of a saturated plate.

## References

The conventions here follow common research ELISA practice; the binding bioanalytical criteria are in ICH M10 and the FDA bioanalytical method validation guidance, which this skill does not implement.
