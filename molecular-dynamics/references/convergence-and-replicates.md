# Convergence and replicates

Written for Biorouter. The statistics are standard (block averaging after Flyvbjerg and Petersen,
1989, and the automatic-window integrated autocorrelation time of Sokal); they are described here
in plain terms and implemented in `scripts/convergence_check.py`.

## Why frames are not samples

Frames written every few picoseconds from a process that forgets its state over nanoseconds are
strongly correlated. The error of a mean computed as if every frame were independent is too small,
often by a factor of ten or more. What counts is the **number of independent samples**.

- **Integrated autocorrelation time** tau (in frames): about how many frames make one independent
  sample. The effective number of samples is the frame count divided by tau.
- **Block averaging**: cut the series into blocks, average each block, and take the spread of the
  block means. As blocks grow past the correlation time the standard error rises and levels off.
  A curve that has not levelled off says the series is too short to estimate its own error.

## Replicates

One trajectory cannot show that a conclusion does not depend on its starting velocities.

1. **At least three** independent runs, each with its own random seed for the velocities; start from
   different equilibrated frames where the question allows.
2. Run the same protocol in each, and discard the same equilibration period.
3. Compare **replicate means** with their own errors. If the spread between replicates is large
   against the error inside each, the runs are not sampling the same distribution or are too short.
4. Report the uncertainty as the standard error across replicates (spread divided by the square root
   of the number of replicates) and say how many replicates that is. With three, it is a rough
   figure and should be called one.
5. Many short replicates from different starts explore more than one long run when the barrier
   crossing is rare, but neither shows that a rare transition was sampled enough to give a rate or a
   population. Say what was and was not observed.

## What to check, in order

1. **Drift**: first half against second half of each run, and the energy, density and box volume
   after equilibration. A trend means equilibration is not finished.
2. **Autocorrelation and effective samples** for each observable you intend to report. Fewer than
   about 20 effective samples is too few to quote a mean.
3. **Block-averaged error** reaches a plateau.
4. **Replicate agreement.**
5. **Observable-specific traps**: an RMSD plateau is not sampling; a contact seen in 3 of 3
   replicates is evidence, one seen in 1 of 3 is not; a ligand that leaves the pocket in one
   replicate is a result, not noise to delete; a free-energy surface needs all of the above.

## Using the script

```bash
python3 scripts/convergence_check.py --demo          # invented data, shows the report
python3 scripts/convergence_check.py --selftest      # checks the estimators on invented series
python3 scripts/convergence_check.py rep1.dat rep2.dat rep3.dat --skip 500 --dt 10
```

Input is plain text, one frame per row; the last column is analysed unless `--column` is given
(`#` and `@` comment lines are skipped, so GROMACS `.xvg` files work). `--skip` drops equilibration
frames, `--dt` is the time between rows in picoseconds, used only for printing the correlation time
in time units. The script writes nothing and needs numpy only. Its estimates are only as good as the
series is long: a series shorter than tens of correlation times cannot be assessed by any method.

## What to write in a report

State frames and time analysed per replicate, the frames discarded, tau and effective samples for
each reported observable, how the error was computed, the number of replicates, and the
between-replicate spread. A reader should be able to tell how much of the conclusion rests on
sampling you have shown, and how much on sampling you assumed.
