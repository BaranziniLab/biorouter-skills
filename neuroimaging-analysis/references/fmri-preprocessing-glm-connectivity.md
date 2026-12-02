# fMRI: derivatives, confounds, GLMs and connectivity

Research use only. Numbers are orientation values: confirm each against the installed version's documentation and the cited paper before using it, and write down what you used.

## 1. Start from a maintained preprocessing derivative

Use fMRIPrep (Esteban et al., 2019) or another documented BIDS-Apps pipeline unless there is a stated reason not to. It does minimal preprocessing: head motion estimation, slice timing correction where timing metadata exist, susceptibility distortion correction, coregistration to the anatomical image, spatial normalisation, and optional surface and CIFTI output. It deliberately does not smooth or denoise the data. Smoothing, filtering and confound removal are your analysis choices, made downstream.

Rules for running it:

- Always pass `--notrack`, and run MRIQC with `--notrack --no-sub` (scope rule 4 in `SKILL.md`).
- Fix the version and record the container digest. Do not mix fMRIPrep versions inside one study; an upgrade changes motion estimates, masks and component columns. Re-run everyone or no one.
- Choose `--output-spaces` before the analysis. A template space (for example MNI152NLin2009cAsym at a stated resolution) for volume analyses, a surface space or `--cifti-output` for surface analyses. The space of a mask or atlas must match the space of the data, or you analyse the wrong voxels. Say which template the atlas is defined on.
- The FreeSurfer licence file is needed even when surface reconstruction is skipped. `--fs-no-reconall` removes surface and CIFTI outputs.
- Pre-fetch TemplateFlow templates where there is network access, and point the job at that folder.
- Keep the working directory outside the BIDS folder and outside the output folder. Delete it only after the reports are checked.
- If fieldmaps are missing, fieldmap-less correction exists but is weaker. State which correction each run got. Non-standard BIDS metadata (`IntendedFor`, `B0FieldIdentifier`, `SliceTiming`, `PhaseEncodingDirection`, `TotalReadoutTime`) cause most silent problems; the BIDS check belongs to `bids-neuroimaging`.
- ICA-AROMA outputs were removed from fMRIPrep in version 23.1. Pipelines that need them must compute them with other tools.
- Open the HTML report for each run and look at brain masks, tissue segmentation, registration overlays and the carpet plot. Exclusion rules written before outcomes are known belong in the plan.

## 2. The confounds table

fMRIPrep writes `*_desc-confounds_timeseries.tsv` and a JSON sidecar. The columns you will use:

| Columns | What they are |
|---|---|
| `trans_x`, `trans_y`, `trans_z`, `rot_x`, `rot_y`, `rot_z` | Six rigid-body motion parameters (translations in mm, rotations in radians). Derivative and squared versions carry suffixes such as `_derivative1`, `_power2` and `_derivative1_power2`. |
| `framewise_displacement`, `rmsd`, `dvars`, `std_dvars` | Frame-to-frame motion and signal change summaries. The first volume has no framewise displacement (it is `n/a`). |
| `csf`, `white_matter`, `global_signal` | Mean signal in those masks. |
| `a_comp_cor_00`, ..., `t_comp_cor_00`, ... | Anatomical and temporal CompCor components (Behzadi et al., 2007). Read the sidecar: it states which mask each component came from and whether it was retained. |
| `cosine00`, ... | Discrete cosine basis columns for high-pass filtering. If you use them, do not also add your own high-pass filter. |
| `non_steady_state_outlier00`, ... | Indicator columns for initial volumes that have not reached a steady state. |
| `motion_outlier00`, ... | Indicator columns for volumes over fMRIPrep's spike thresholds (set with `--fd-spike-threshold` and `--dvars-spike-threshold`). |

Framewise displacement follows Power et al. (2012): the sum of absolute frame-to-frame changes in the six parameters, with rotations converted to millimetres on a sphere of fixed radius (50 mm). Do not recompute it with a different radius and then compare to a published cutoff.

### Choosing a denoising strategy

There is no single best set. Evaluations of strategies in resting-state data (Ciric et al., 2017; Parkes et al., 2018) show trade-offs between removing motion effects, keeping degrees of freedom and keeping connectivity differences between people. Choose one named strategy before analysis and apply it to every group the same way.

- **Task GLM.** Six motion parameters plus their derivatives (twelve), or the 24-parameter expansion (six, their derivatives, and squares of both), plus non-steady-state indicators, plus a few aCompCor components, plus spike regressors for volumes over your motion cutoff. Task signal is usually strong, so heavier models cost power more than they gain.
- **Resting state or connectivity.** Motion expansion, white matter and CSF signals or aCompCor components from the combined mask, high-pass filtering, and censoring of high-motion volumes. Decide whether to include global signal regression. It improves removal of shared artefacts and also shifts correlations so that anticorrelations appear that were not there before, and it can change group differences (Murphy and Fox, 2017). Report results with and without it when the conclusion depends on it.
- **Motion and group differences.** If patients move more than controls, motion is a confound of group, even after regression. Report mean framewise displacement by group, test it, and consider matching or exclusion rules applied equally.

### Censoring and scrubbing

A volume is censored when framewise displacement is over a cutoff. Common cutoffs run from 0.2 mm (strict, common for connectivity) to 0.5 mm (lenient, common for task) and are conventions, not laws. Two things matter more than the exact value:

1. Pick the cutoff and the minimum amount of retained data per participant in advance, and apply them to all groups.
2. Do not filter over gaps. Removing volumes from a time series and then applying a temporal filter across the gap leaks artefact into neighbouring volumes. Use a tool that interpolates before filtering or that handles the sample mask for you, and read how the installed version of that tool orders censoring, filtering and confound regression.

`scripts/motion_report.py` counts censored volumes, the fraction kept and the longest clean stretch per run.

nilearn's `nilearn.interfaces.fmriprep.load_confounds` (and the shorter `load_confounds_strategy` with named strategies such as simple, scrubbing and compcor) reads these columns by strategy and returns both the confounds and a sample mask; pass the sample mask on to the model or masker rather than dropping rows by hand. Check the installed version's documentation for the argument names.

## 3. First-level (single participant) task GLM

The model: the BOLD series is a sum of task regressors (each event train convolved with a haemodynamic response function), nuisance regressors, drift terms and noise (Poline and Brett, 2012).

**Haemodynamic response.** The canonical double-gamma response (the SPM-style or Glover-style function) is the default for well-timed designs and has the most power. Add the temporal derivative when response latency may differ between regions or groups, and the dispersion derivative when width may too. Use a finite impulse response model when the shape itself is the question and there are enough trials per condition. Children, older adults and patients can deviate from the canonical shape. When derivatives are in the model, the contrast for the effect size weights the canonical column only, and an F-test over the set asks whether any response exists.

**High-pass filter.** Drift is removed with a cosine basis or a filter. In nilearn, `FirstLevelModel` defaults to a cosine drift model with a 0.01 Hz cutoff (a period of about 100 s); SPM historically used 128 s. The cutoff period must be longer than the period of your task's slowest effect, or the filter removes the task. For a block design with long blocks or a slow event-related design with trials of a condition 60 s or more apart, check the cutoff against the design before fitting, and lengthen it if needed.

**Autocorrelation.** Ordinary least squares on fMRI time series gives inflated statistics. Use prewhitening (AR(1) in nilearn and SPM, spectral estimates in FSL FILM, ARMA in AFNI). Short repetition times from multiband acquisitions have more complex autocorrelation, and a richer model has been shown to improve reliability (Olszowy et al., 2019).

**Design checks before fitting.** Plot the design matrix. Look for empty columns (a condition with no events, or events lost to censoring), high correlation between task regressors (which makes separate contrasts uninterpretable; check variance inflation factors, where values above about 5 deserve a look), and whether the high-pass filter overlaps the task frequencies. Orthogonalising regressors changes what each contrast means and is rarely appropriate (Mumford et al., 2015).

**Contrasts.** A t-contrast is one row of weights over the model columns; difference contrasts sum to zero; confound columns get no weight. An F-contrast is several rows tested together. Name every contrast in the plan.

**Smoothing.** Smoothing before the GLM trades spatial resolution for sensitivity and for the validity of parametric cluster methods. Common choices are two to three times the voxel size. Decoding and fine-grained pattern analyses usually skip it (see `decoding-and-rsa.md`). Report the kernel.

nilearn's `FirstLevelModel` takes the repetition time, the HRF model name, the drift and noise model, and smoothing; `fit` takes run images, events tables, confounds and sample masks; `compute_contrast` returns maps. `nilearn.glm.first_level.first_level_from_bids` builds one model per run from a BIDS dataset and its derivatives. Use the installed version's documentation for exact arguments.

## 4. Second-level (group) analysis

- Fixed effects across runs within a participant. Random or mixed effects across participants, because the inference is about a population. A fixed-effects group test treats between-participant variance as zero and gives results that apply only to the people scanned.
- A simple summary-statistics approach (one contrast image per participant, then a one-sample or two-sample test, or a general linear model with covariates) is valid and close to optimal when the first-level variances are similar (Mumford and Nichols, 2009). Use a mixed-effects model (FSL FLAME, or SPM with variance components) when first-level variance differs a lot across people.
- Covariates: age, sex, mean framewise displacement, site and scanner. Centre continuous covariates. Say what each coefficient means.
- Multi-site data need site in the model or a harmonisation step; see `inference-and-reporting.md`.
- Group inference is then thresholded with one of the methods in `inference-and-reporting.md`. nilearn's `SecondLevelModel` fits the group model, `threshold_stats_img` applies parametric thresholds, and `non_parametric_inference` runs permutation tests, including TFCE.

## 5. Region-of-interest analysis

- Define the region from an atlas or an independent dataset, not from the same contrast you then test. Selecting voxels by an effect and testing the same effect in them is circular and inflates results (Kriegeskorte et al., 2009).
- Extract the mean (or the first principal component) of the contrast image in the region, then test across participants.
- Report the atlas, its version and the template space.

## 6. Functional connectivity

**Preparation.** Use the denoising strategy from section 2, band-pass or high-pass filter as planned (a band of about 0.01 to 0.1 Hz is conventional for resting state), and standardise within the masker. Use enough retained data per person: connectivity reliability rises with the amount of data (Noble et al., 2019), and short scans give unstable individual estimates.

**Nodes.** Parcellate with a published atlas matched to the question, for example Schaefer et al. (2018) cortical parcellations at several resolutions, or Glasser et al. (2016). Atlas choice changes graph results, so state it and check one alternative. nilearn's `NiftiLabelsMasker` (hard labels) and `NiftiMapsMasker` (probabilistic maps) extract region time series; `ConnectivityMeasure` computes the matrix with kinds including correlation, partial correlation, covariance, precision and tangent space. Atlas downloads need network access, so fetch them beforehand.

**Edges.**
- Pearson correlation is the common default. Apply the Fisher z transform (the inverse hyperbolic tangent) before any group statistics.
- Partial correlation or a regularised precision matrix removes shared influence from other regions and is closer to direct connection (Smith et al., 2011).
- Tangent-space parametrisation compares covariance matrices in a geometry that suits group differences (Varoquaux et al., 2010).

**Seed-based and network analyses.** Seed-to-voxel maps are correlation maps; test them across participants like any contrast map. Independent component analysis yields spatial networks and subject-specific time courses.

**Task-based connectivity.** Psychophysiological interaction models test whether coupling between a seed and the rest of the brain changes with a task variable. Use the generalised form (gPPI, McLaren et al., 2012) for designs with more than two conditions. The deconvolution step needs a good haemodynamic model and a seed with real signal.

**Effective connectivity.** Dynamic causal modelling needs a small set of regions chosen by hypothesis, a model space fixed before fitting, and Bayesian model comparison; Zeidman et al. (2019) give a guide for group studies. Granger causality on fMRI is fragile: haemodynamic delay varies between regions and sampling is slow, so apparent direction can come from vascular differences. Treat any directional claim from fMRI time series as a hypothesis.

**Graph measures.** Thresholding a connectivity matrix into a graph changes the measures, so use a range of densities or a weighted analysis rather than one arbitrary cutoff, and compare with null networks that preserve degree (Rubinov and Sporns, 2010). Proportional thresholding has its own problems when groups differ in overall connectivity (van den Heuvel et al., 2017).

**Identifiability.** Connectivity matrices can identify the person they came from (Finn et al., 2015). Treat them as personal data.

**Group comparisons.** Edge-wise tests need family-wise or false discovery control across all edges (`signflip_maxt.py` demonstrates a sign-flip scheme for tables of edge values; for two-sample designs use a permutation method that permutes group labels, with covariates handled by a method such as Freedman-Lane, Winkler et al., 2014). Network-based statistic and similar cluster methods control at the level of connected sets of edges and cannot localise single edges.

## 7. Common failures

1. Analysing in the wrong space (data in one template, atlas in another).
2. Filtering over censored gaps.
3. Adding a high-pass filter on top of fMRIPrep's cosine columns.
4. Different motion rules for patients and controls, or no check that motion differs by group.
5. Comparing groups when scanner or site differs by group.
6. Thresholding a statistic map at an uncorrected level and reporting it as a result.
7. Selecting regions by one contrast and testing the same contrast there.
8. Mixing fMRIPrep versions inside one study.
9. Reporting that "the pipeline was fMRIPrep" with no version, space, flags or confound choices.

## References

- Behzadi, Y., Restom, K., Liau, J. and Liu, T. T. (2007). A component based noise correction method (CompCor) for BOLD and perfusion based fMRI. NeuroImage 37, 90-101.
- Botvinik-Nezer, R., et al. (2020). Variability in the analysis of a single neuroimaging dataset by many teams. Nature 582, 84-88.
- Ciric, R., et al. (2017). Benchmarking of participant-level confound regression strategies for the control of motion artifact in studies of functional connectivity. NeuroImage 154, 174-187.
- Esteban, O., et al. (2019). fMRIPrep: a robust preprocessing pipeline for functional MRI. Nature Methods 16, 111-116.
- Finn, E. S., et al. (2015). Functional connectome fingerprinting: identifying individuals using patterns of brain connectivity. Nature Neuroscience 18, 1664-1671.
- Glasser, M. F., et al. (2016). A multi-modal parcellation of human cerebral cortex. Nature 536, 171-178.
- Kriegeskorte, N., Simmons, W. K., Bellgowan, P. S. F. and Baker, C. I. (2009). Circular analysis in systems neuroscience: the dangers of double dipping. Nature Neuroscience 12, 535-540.
- McLaren, D. G., Ries, M. L., Xu, G. and Johnson, S. C. (2012). A generalized form of context-dependent psychophysiological interactions (gPPI). NeuroImage 61, 1277-1286.
- Mumford, J. A. and Nichols, T. E. (2009). Simple group fMRI modeling and inference. NeuroImage 47, 1469-1475.
- Mumford, J. A., Poline, J.-B. and Poldrack, R. A. (2015). Orthogonalization of regressors in fMRI models. PLoS ONE 10, e0126255.
- Murphy, K. and Fox, M. D. (2017). Towards a consensus regarding global signal regression for resting state functional connectivity MRI. NeuroImage 154, 169-173.
- Noble, S., Scheinost, D. and Constable, R. T. (2019). A decade of test-retest reliability of functional connectivity: a systematic review and meta-analysis. NeuroImage 203, 116157.
- Olszowy, W., Aston, J., Rua, C. and Williams, G. B. (2019). Accurate autocorrelation modeling substantially improves fMRI reliability. Nature Communications 10, 1220.
- Parkes, L., Fulcher, B., Yucel, M. and Fornito, A. (2018). An evaluation of the efficacy, reliability, and sensitivity of motion correction strategies for resting-state functional MRI. NeuroImage 171, 415-436.
- Poline, J.-B. and Brett, M. (2012). The general linear model and fMRI: does love last forever? NeuroImage 62, 871-880.
- Power, J. D., Barnes, K. A., Snyder, A. Z., Schlaggar, B. L. and Petersen, S. E. (2012). Spurious but systematic correlations in functional connectivity MRI networks arise from subject motion. NeuroImage 59, 2142-2154.
- Rubinov, M. and Sporns, O. (2010). Complex network measures of brain connectivity: uses and interpretations. NeuroImage 52, 1059-1069.
- Schaefer, A., et al. (2018). Local-global parcellation of the human cerebral cortex from intrinsic functional connectivity MRI. Cerebral Cortex 28, 3095-3114.
- Smith, S. M., et al. (2011). Network modelling methods for FMRI. NeuroImage 54, 875-891.
- van den Heuvel, M. P., et al. (2017). Proportional thresholding in resting-state fMRI functional connectivity networks and consequences for patient-control connectome studies: issues and recommendations. NeuroImage 152, 437-449.
- Varoquaux, G., Baronnet, F., Kleinschmidt, A., Fillard, P. and Thirion, B. (2010). Detection of brain functional-connectivity difference in post-stroke patients using group-level covariance modeling. MICCAI 2010, 200-208.
- Winkler, A. M., Ridgway, G. R., Webster, M. A., Smith, S. M. and Nichols, T. E. (2014). Permutation inference for the general linear model. NeuroImage 92, 381-397.
- Zeidman, P., et al. (2019). A guide to group effective connectivity analysis, part 1: first level analysis with DCM for fMRI. NeuroImage 200, 174-190. Part 2: second level analysis with PEB. NeuroImage 200, 12-25.
