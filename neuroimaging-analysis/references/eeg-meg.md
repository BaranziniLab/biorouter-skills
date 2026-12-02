# EEG and MEG with MNE-Python

Research use only. MNE-Python is the usual toolkit and the one this file names; install it from its own release. Function names below are as in recent releases and can change, so check the installed version's documentation. Numbers are orientation values.

## 1. Units and data structures

- MNE stores data in SI units: volts for EEG, tesla for magnetometers, tesla per metre for gradiometers. A rejection threshold of `150e-6` means 150 microvolts, and a threshold of `150` means 150 volts, which rejects nothing. This is the most common silent error.
- `Raw` holds continuous data, `Epochs` holds cut segments, `Evoked` holds averages, and `info` holds channel names, types, sampling rate, filter settings and the list of bad channels.
- Read data from BIDS with MNE-BIDS where possible (dataset layout and validation: `bids-neuroimaging`). Set channel types and the electrode montage before processing. A wrong montage corrupts topographic maps, re-referencing and source models silently.

## 2. Preprocessing order

A sound order for EEG, with the reasons:

1. **Inspect** raw data and the power spectrum. Mark obviously broken channels (flat, noisy, or disconnected) in `info['bads']`. Automatic detection helps (the PREP pipeline, `pyprep`), and a visual check completes it.
2. **High-pass and low-pass filtering.** Use a zero-phase linear FIR filter with a documented transition band (Widmann et al., 2015). Filters distort ERP shape when the cutoff is too aggressive: a high-pass edge above about 0.1 Hz can create spurious effects in slow components, and the effect is large for long epochs and slow late components (Tanner et al., 2015). For ERPs, 0.1 Hz is a common choice, and lower for slow potentials. State the filter type and edges.
3. **Line noise.** A notch filter or a spectrum-fit method (`notch_filter`, or a spectrum interpolation method) at 50 or 60 Hz and harmonics. A notch filter rings in time; if the analysis uses frequencies near the line frequency, prefer a method that does not remove neighbouring bands.
4. **ICA for ocular and cardiac artefacts.** Independent component analysis separates blinks, eye movements and heartbeat from brain signal. ICA decomposes better on data with slow drift removed, so fit it on a copy high-pass filtered at about 1 Hz and then apply the resulting unmixing to the less aggressively filtered data (Winkler et al., 2015). Use `mne.preprocessing.ICA` with a fixed random state, choose the component count by a stated rule, and mark components using reference channels (electro-oculogram and electrocardiogram; `find_bads_eog`, `find_bads_ecg`) or a trained classifier (ICLabel, Pion-Tonachini et al., 2019, through `mne-icalabel`). Look at every excluded component's map and time course. ICA needs enough data for the number of components. Record which components were removed for each participant.
5. **Bad channel interpolation** after ICA, so that interpolated channels do not enter the decomposition. Interpolation needs the montage. Report how many channels per participant were interpolated and set a limit in advance.
6. **Re-referencing.** The reference changes the topography and the amplitude of every ERP. Choose it before analysis (mastoids, a linked reference or the average reference). The average reference assumes good, even scalp coverage; with few electrodes it is a poor estimate. Re-reference after bad channel handling.
7. **Epoching and baseline.** Cut epochs around events. A baseline from the pre-stimulus interval removes slow offsets; it is not a substitute for filtering and distorts the result when the baseline contains signal (for example anticipatory activity). Decide the baseline window in the plan.
8. **Epoch rejection** by amplitude or by an automated method. `autoreject` (Jas et al., 2017) sets thresholds per channel by cross-validation and repairs trials by interpolation. Report the proportion of rejected trials per participant and per condition, and check that rejection does not differ by condition or group.

For artefact subspace reconstruction and other online-style methods, treat them as alternatives you must justify and report, and validate on your data.

## 3. MEG specifics

- Use Maxwell filtering (signal-space separation, `mne.preprocessing.maxwell_filter`, with the temporal extension `st_duration` for tSSS) with the crosstalk and fine-calibration files for the scanner. Detect noisy channels first with `find_bad_channels_maxwell`.
- When subjects move, apply head-position correction and, if runs are combined, align to a common head position.
- MEG and EEG together need separate handling of channel types (gradiometers, magnetometers, EEG have different units and noise levels): compute noise covariance and whiten so channel types combine fairly.
- Empty-room recordings give a noise covariance that does not contain brain signal, and help with environmental noise.

## 4. Event-related potentials and fields

- Average within condition after rejection. Report the number of trials per condition and per participant. Averages differ in noise level with trial count, and a condition with fewer trials gives a noisier and sometimes biased amplitude measure (peak amplitudes are biased upward when trial counts are small). Use mean amplitude in a time window, not the peak, when the counts differ.
- Define windows and electrodes in advance from the literature or an independent localiser, and not from the grand average of the contrast you then test.
- Difference waves and mixed models on single trials are options when the design is unbalanced.

## 5. Time-frequency analysis

- Morlet wavelet analysis (`mne.time_frequency.tfr_morlet`, or the epochs method `compute_tfr` in recent releases) needs the number of cycles per frequency. Fewer cycles gives better time resolution and worse frequency resolution. A fixed ratio such as frequency divided by two is a common start; report it.
- Include a long enough period before the baseline window; wavelets at low frequencies lose data at the edges of the epoch.
- Baseline correction: decibel, log ratio and percent change behave differently. Take the mean of the baseline across trials first, then apply the chosen mode, and say which.
- Evoked versus induced power: power of the average includes only phase-locked activity; subtract the evoked response from each trial first (or compute power per trial and average) to see non-phase-locked activity.
- Inter-trial phase coherence (`return_itc`) measures phase consistency across trials and is sensitive to trial count.
- Aperiodic activity (the 1/f background) changes with age, drugs and state, and can look like changes in oscillation power. Consider a spectral parameterisation method that separates it.

## 6. Source estimation

Source estimation is an inverse problem: many source configurations explain the same sensor data, so every answer depends on assumptions.

1. **Anatomy.** A participant's own T1 image processed with FreeSurfer gives the cortical surface and the boundary element model. Without a participant MRI, a template (`fsaverage`) with scaling works at lower accuracy. The MRI is identifying (face), so defacing and handling go through `biomedical-imaging-pathology`; see also the privacy section of `inference-and-reporting.md`. MEG and EEG digitised head shapes are identifying too.
2. **Coregistration** of sensors to the head, with the fiducials and head shape points. Check the fit visually and quantify the residual distance.
3. **Forward model.** Source space, boundary element model (a single compartment for MEG, three for EEG), and `make_forward_solution`.
4. **Noise covariance** from baseline or empty-room data. Use enough samples for the number of channels, and regularise.
5. **Inverse operator.** Minimum-norm methods (dSPM, sLORETA, eLORETA, MNE) give distributed estimates. The regularisation parameter is lambda squared, the inverse of the assumed signal-to-noise ratio squared, with documented common values for average and single-trial data. Orientation constraints (`loose`) and depth weighting (`depth`) change localisation.
6. **Beamformers** (LCMV for time-domain and DICS for frequency-domain) work well for focal sources and fail for strongly correlated sources.
7. **Interpretation.** Spatial resolution is limited and leaks between neighbouring sources. Comparing a task with a baseline on estimates from the same inverse operator is safer than claiming exact locations. Do not call a difference between two cortical labels a difference in "where" unless a resolution analysis supports it.

## 7. Statistics on sensors, times and sources

- A whole-epoch test across channels and time points has many tests. Use a cluster-based permutation test (Maris and Oostenveld, 2007): form clusters from adjacent samples whose statistic exceeds a threshold, and compare the cluster mass with a null built by permutation. In MNE: `permutation_cluster_1samp_test`, `permutation_cluster_test`, and the spatio-temporal versions, with an adjacency matrix for channels or sources. Threshold-free cluster enhancement is available through a dictionary threshold.
- **What a cluster test does not say.** A significant cluster shows that the data differ somewhere in the tested space. It does not show the onset, offset or exact location of the effect (Sassenhagen and Draschkow, 2019). Do not report the first and last points of a cluster as the latency of an effect.
- Use a sign-flip permutation for one-sample designs and a label permutation for two-sample designs, with at least 1,000 permutations; more are needed for small p-values. `scripts/signflip_maxt.py` shows the maximum-statistic version for tables of values.
- The first level can be the participant average and the second level across participants. Mixed models on single trials can respect the nested structure of trials within people.
- Decoding approaches and temporal generalisation are in `decoding-and-rsa.md`.

## 8. Reporting

Sampling rate and any resampling, hardware, reference and montage, filter type and edges, line noise method, bad channel rule and counts, ICA method and number of components and excluded components, interpolation, epoch limits and baseline, rejection rule and rates by condition, trial counts, time-frequency parameters, source model details (MRI or template, boundary element model, inverse method, regularisation, orientation constraint, noise covariance), statistics and software versions.

## 9. Common failures

1. A rejection threshold written in the wrong unit.
2. Peak ERP amplitudes compared between conditions with different trial counts.
3. A high-pass edge that distorts slow components, with no check.
4. ICA fitted on strongly drifting data, or components removed without checking them.
5. Average reference on a handful of electrodes.
6. Time windows or electrodes picked from the contrast being tested.
7. Cluster boundaries reported as effect latency.
8. Source localisation reported as exact positions, with a template head and no resolution check.
9. Different artefact rejection rates between groups, not reported.

## References

- Jas, M., Engemann, D. A., Bekhti, Y., Raimondo, F. and Gramfort, A. (2017). Autoreject: automated artifact rejection for MEG and EEG data. NeuroImage 159, 417-429.
- Maris, E. and Oostenveld, R. (2007). Nonparametric statistical testing of EEG- and MEG-data. Journal of Neuroscience Methods 164, 177-190.
- Pion-Tonachini, L., Kreutz-Delgado, K. and Makeig, S. (2019). ICLabel: an automated electroencephalographic independent component classifier, dataset, and website. NeuroImage 198, 181-197.
- Sassenhagen, J. and Draschkow, D. (2019). Cluster-based permutation tests of MEG/EEG data do not establish significance of effect latency or location. Psychophysiology 56, e13335.
- Tanner, D., Morgan-Short, K. and Luck, S. J. (2015). How inappropriate high-pass filters can produce artifactual effects and incorrect conclusions in ERP studies of language and cognition. Psychophysiology 52, 997-1009.
- Widmann, A., Schroger, E. and Maess, B. (2015). Digital filter design for electrophysiological data: a practical approach. Journal of Neuroscience Methods 250, 34-46.
- Winkler, I., Debener, S., Muller, K.-R. and Tangermann, M. (2015). On the influence of high-pass filtering on ICA-based artifact reduction in EEG-ERP. 37th Annual International Conference of the IEEE Engineering in Medicine and Biology Society, 4101-4105.
