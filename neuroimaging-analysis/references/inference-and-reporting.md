# Multiple comparisons, power, reporting and privacy of derivatives

Research use only. Applies to every modality in this skill. Numbers are orientation values; confirm them against the cited papers and the installed software.

## 1. Choose the error rate before the analysis

| Goal | Control | Typical tools |
|---|---|---|
| No false positive anywhere in the map (strict, good for localisation claims) | Family-wise error rate (FWE) | Max-statistic permutation, random field theory, Bonferroni |
| Accept a stated share of false positives among the findings (exploration, many true effects expected) | False discovery rate (FDR; Benjamini and Hochberg, 1995; Genovese et al., 2002 for imaging) | Benjamini-Hochberg, `height_control='fdr'` in nilearn |
| A spatially extended effect is expected | Cluster-level inference | Permutation clusters, or parametric clusters with a strict cluster-forming threshold |
| An extended effect with no arbitrary cluster-forming threshold | Threshold-free cluster enhancement (TFCE; Smith and Nichols, 2009) | FSL `randomise`, nilearn `non_parametric_inference(tfce=True)`, MNE cluster tests with a threshold dictionary |

An uncorrected threshold such as p below 0.001 is not a correction. Report an uncorrected map only as exploratory, labelled as such, with the number of tests.

## 2. Cluster inference

- With parametric cluster-extent inference, the cluster-forming threshold matters. Eklund et al. (2016) found much higher than nominal false positive rates with a cluster-forming threshold of p = 0.01 in several software packages, and a threshold of p = 0.001 much closer to nominal. Use a stricter threshold (p = 0.001 or lower), or prefer permutation inference (Nichols and Holmes, 2002; Winkler et al., 2014), which does not rely on a model for the smoothness of the data.
- A significant cluster says that some part of it is not noise; it does not say that every voxel in it is active, nor where its edges are. Do not describe the cluster's extent as the extent of the effect.
- Permutation tests: 5,000 permutations is a common minimum for p near 0.05, and more for stable small p-values. Use a design-appropriate permutation scheme (sign flipping for one-sample tests; label permutation for two-sample tests; the Freedman-Lane method for nuisance covariates).
- In EEG and MEG, the cluster procedure cannot localise onset or location (`eeg-meg.md`).

## 3. Peak and FDR cautions

- FDR in voxel-wise maps controls the share of false voxels, not the share of false regions, and with spatially smooth data it is not equivalent to cluster inference.
- Topographically organised effects, small structures and subcortical findings can fall below a cluster extent threshold. Use a small-volume mask chosen in advance and described, not after seeing the map.

## 4. Circularity and flexibility

- Do not select voxels, regions, channels or time windows by an effect and then test that effect in the same data (Kriegeskorte et al., 2009). Use independent data, an a priori mask, an independent localiser, or cross-validation.
- The analysis choices (smoothing, confounds, censoring, atlas, model) each change results. A multiverse analysis, which reports the conclusion across a set of reasonable choices, shows how sensitive a finding is (Botvinik-Nezer et al., 2020 describe the problem on one dataset).
- Write the plan before analysis, and record departures from it.

## 5. Power and reliability

- Brain-wide association studies of behaviour and cognition with typical sample sizes of tens to a few hundred people give inflated and unreplicable effects, and reliable estimates of small effects need thousands of participants (Marek et al., 2022). Task fMRI activations in individuals show only modest test-retest reliability (Elliott et al., 2020). Plan the sample and the amount of data per person for the effect you want to estimate, not for a result you hope to get.
- Within-person designs with more data per person suit questions about individuals; many people with little data suit population averages.
- Use estimates with intervals, and report effect sizes, not only the presence of a result. Treat a lone voxel-wise peak with scepticism.
- Multi-site studies need a site model or a harmonisation method fitted without the outcome (Fortin et al., 2018 for thickness; 2017 for diffusion).

## 6. Reporting checklist

- Participants: number, inclusion and exclusion rules, numbers excluded at each stage and why, age, sex, relevant clinical variables, and group matching.
- Acquisition: scanner, field strength, coil, sequences and parameters, sites and any changes during the study.
- Preprocessing: pipeline and version, the command or settings, container digest, spaces, smoothing, filtering, censoring rule and the amount of data retained, confound set, and quality control rules.
- Models: software and version, design, haemodynamic model, contrasts, covariates, autocorrelation model, random or fixed effects.
- Inference: the error rate controlled, the method, the thresholds, the number of permutations, and the region of the search (whole brain or mask).
- Atlases and templates: names, versions and spaces.
- Data and code: where the derivatives and the analysis code are, with consent and licence terms, and which tools are GPL or have restricted licences.
- Reporting guidance: the OHBM COBIDAS recommendations for MRI (Nichols et al., 2017) and the older guidelines for fMRI reporting (Poldrack et al., 2008); for EEG and MEG, the COBIDAS-MEEG recommendations (Pernet et al., 2020) and the BIDS extensions for each modality.

## 7. Privacy of images and derivatives

Scope rule 2 and 3 in `SKILL.md` apply. In detail:

- **Faces.** A T1-weighted, T2-weighted, FLAIR or other 3D head image can be rendered into a recognisable face. Defacing, and DICOM header handling, are done with the routes in `biomedical-imaging-pathology` before sharing. After defacing, re-check the brain mask, the surfaces and the registration: defacing tools sometimes remove brain tissue or leave remnants of the face, and each pipeline reacts differently.
- **Headers and sidecars.** Scanner serial numbers, institution names, acquisition dates and times, operator names, protocol names and free text can all identify a person or a site. BIDS JSON sidecars inherit some of these from the converter. Check converter options for anonymising sidecars and look at the files.
- **Derivatives.** Cortical surfaces, brain masks, connectivity matrices and tractograms can be individual-specific. A matrix that can be matched back to its owner is personal data. Share group-level maps and summary measures where possible, and individual-level derivatives only under the consent and data use terms of the study.
- **MEG and EEG.** Digitised head shapes, electrode positions and the anatomical MRI used for source modelling carry the same concerns.
- **Models and chats.** Participant-level data in a chat stay on a private model; run text through `phi-deidentification` first when it goes anywhere else. Pipelines that report usage to a server (fMRIPrep, MRIQC) are run with their tracking and submission options off.
- **Animal data** carry no human privacy concern, and still need the study's data-sharing and animal-protocol records.

## References

- Benjamini, Y. and Hochberg, Y. (1995). Controlling the false discovery rate: a practical and powerful approach to multiple testing. Journal of the Royal Statistical Society B 57, 289-300.
- Botvinik-Nezer, R., et al. (2020). Variability in the analysis of a single neuroimaging dataset by many teams. Nature 582, 84-88.
- Eklund, A., Nichols, T. E. and Knutsson, H. (2016). Cluster failure: why fMRI inferences for spatial extent have inflated false-positive rates. PNAS 113, 7900-7905.
- Elliott, M. L., et al. (2020). What is the test-retest reliability of common task-functional MRI measures? New empirical evidence and a meta-analysis. Psychological Science 31, 792-806.
- Fortin, J.-P., et al. (2017). Harmonization of multi-site diffusion tensor imaging data. NeuroImage 161, 149-170.
- Fortin, J.-P., et al. (2018). Harmonization of cortical thickness measurements across scanners and sites. NeuroImage 167, 104-120.
- Genovese, C. R., Lazar, N. A. and Nichols, T. (2002). Thresholding of statistical maps in functional neuroimaging using the false discovery rate. NeuroImage 15, 870-878.
- Kriegeskorte, N., Simmons, W. K., Bellgowan, P. S. F. and Baker, C. I. (2009). Circular analysis in systems neuroscience: the dangers of double dipping. Nature Neuroscience 12, 535-540.
- Marek, S., et al. (2022). Reproducible brain-wide association studies require thousands of individuals. Nature 603, 654-660.
- Nichols, T. E. and Holmes, A. P. (2002). Nonparametric permutation tests for functional neuroimaging: a primer with examples. Human Brain Mapping 15, 1-25.
- Nichols, T. E., et al. (2017). Best practices in data analysis and sharing in neuroimaging using MRI. Nature Neuroscience 20, 299-303.
- Pernet, C. R., et al. (2020). Issues and recommendations from the OHBM COBIDAS MEEG committee for reproducible EEG and MEG research. Nature Neuroscience 23, 1473-1483.
- Poldrack, R. A., et al. (2008). Guidelines for reporting an fMRI study. NeuroImage 40, 409-414.
- Smith, S. M. and Nichols, T. E. (2009). Threshold-free cluster enhancement: addressing problems of smoothing, threshold dependence and localisation in cluster inference. NeuroImage 44, 83-98.
- Winkler, A. M., Ridgway, G. R., Webster, M. A., Smith, S. M. and Nichols, T. E. (2014). Permutation inference for the general linear model. NeuroImage 92, 381-397.
