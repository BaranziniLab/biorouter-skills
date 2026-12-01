# Structural MRI, lesion MRI, lesion-symptom mapping and diffusion

Research use only. Nothing here reads a scan clinically. Lesion counts, volumes and tract measures from a pipeline are research measurements that need visual quality control. Numbers are orientation values; confirm them against the installed tool's documentation and the cited paper.

## 1. Structural MRI measures

**Pipelines.** FreeSurfer's `recon-all` (surfaces, thickness, subcortical volumes), FastSurfer (a faster neural-network based equivalent, Henschel et al., 2020), SynthSeg (contrast- and resolution-agnostic whole-brain segmentation, Billot et al., 2023) and FSL tools such as FIRST and SIENA are the usual routes. Choose one for the whole study. Different pipelines give different absolute values, so never pool a volume from one pipeline with a volume from another.

**Brain extraction.** SynthStrip (Hoopes et al., 2022) works across contrasts. Check masks on every image or a planned random subset plus all outliers.

**Longitudinal data.** Use a longitudinal stream that builds a within-person template (Reuter et al., 2012 for FreeSurfer; SIENA for atrophy rate in FSL), not independent cross-sectional runs, which add noise equal to the effect size you look for. Keep scanner and sequence constant within a person if you can.

**Head size.** Regional volumes scale with head size. Adjust with an estimated total intracranial volume (Buckner et al., 2004) as a covariate or by a stated normalisation, and say which.

**Multi-site data.** Site changes thickness and volume. Include site in the model, or use a harmonisation method fitted in a way that does not remove real group differences, for example ComBat (Fortin et al., 2018), with biological covariates specified. Check that harmonisation does not use the outcome.

**Quality control.** Motion in structural scans lowers cortical thickness estimates and can mimic group differences (children, patients who move). Use MRIQC image quality metrics or visual rating before analysis, and rate blind to group.

## 2. Lesion segmentation in multiple sclerosis (research workflow)

Inputs: a 3D FLAIR is the main image, plus a T1-weighted image. Consensus recommendations on MRI protocols in MS (Wattjes et al., 2021) describe the sequences research and clinical protocols use; follow the protocol your study fixed.

**Choose a segmentation tool and fix it for the study.** Options include the Lesion Segmentation Toolbox (LPA and LGA algorithms, Schmidt et al., 2012; and a deep learning successor, LST-AI, Wiltgen et al., 2024), SAMSEG in FreeSurfer (Cerri et al., 2021), and nnU-Net-based models (Isensee et al., 2021) trained on public MS data. Differences in accuracy depend on data. Report the tool, its version and the model weights.

**Pipeline shape.**
1. Check input quality and orientation. Skull-strip. Bias-field correct.
2. Register FLAIR to T1 (rigid) and check the overlay.
3. Segment lesions. Write the binary mask in the image space you will measure in.
4. Fill lesions on the T1 before any tissue segmentation or cortical thickness estimation. Lesions that appear dark on T1 are misclassified as grey matter, which biases volumes and thickness. FSL provides a lesion-filling tool (Battaglini et al., 2012), and LST has its own.
5. Compute lesion volume (millilitres) and count (connected components, with the connectivity rule stated). Check how the tool treats lesions that touch each other.
6. Visual quality control on every case or a pre-planned fraction plus all extremes. Look at false positives (vessels, periventricular caps, image artefacts) and missed small lesions.

**Accuracy measures.** Overlap (the Dice coefficient) is dominated by large lesions, so it hides missed small ones. Report lesion-wise detection (true-positive and false-positive lesion counts) as well as overlap, and the volume difference (Commowick et al., 2018 describe a challenge evaluation with these measures). Compare with an independent expert on a subset when the tool is new for your scanner.

**Limits.** Reproducibility across scanners is poorer than within a scanner. Lesion count and volume from one tool are not interchangeable with another's. Do not state diagnostic criteria, dissemination or a diagnosis from the output; the central vein sign and paramagnetic rim lesions (Sati et al., 2016 for the central vein sign consensus) are research imaging markers that need dedicated sequences and rating protocols, not output of a lesion mask.

## 3. Lesion registration and normalisation (stroke, tumours, focal lesions)

- Segment the lesion in native space. Manual tracing by a trained rater is the reference. Automated results need visual correction.
- **Mask the lesion in the registration cost function**, so that registration does not stretch healthy tissue to fill the lesion (Brett et al., 2001). Registration with a mask in ANTs or FSL tools is standard; check the overlay afterwards.
- For large lesions, enantiomorphic normalisation replaces the lesioned area with the mirrored healthy tissue before registration (Nachev et al., 2008). Apply the resulting warp to the original lesion mask.
- Check the result visually for every participant. Normalised lesion masks that look like they have been warped are a cause of false localisation.

## 4. Lesion-symptom mapping

Lesion-deficit inference has built-in problems that decide which method fits the question.

- Lesions are not random. In stroke, vascular territories are damaged together, so voxels near each other are correlated with the deficit and with each other. A mass-univariate map can point to a region that is merely often damaged along with the true region (Mah et al., 2014; Sperber and Karnath, 2017).
- Lesion volume predicts almost any deficit. Control for it, with a stated method (for example, regressing it from the behaviour, from the lesion data, or both, or a method that includes it; DeMarco and Turkeltaub, 2018; Sperber and Karnath, 2017).
- Statistics: voxel-wise tests need permutation-based control of the family-wise error rate or a cluster procedure (Mirman et al., 2018 compare corrections). Parametric false discovery rate can be too liberal or too conservative depending on the spatial correlation.
- Power: lesion-symptom mapping needs enough lesion coverage at each voxel and enough participants. There is no single sample-size rule; published guidance and simulations (Kimberg et al., 2007; Sperber and Karnath, 2017) show that small samples give unstable maps. Plan by simulation with the actual lesion data where possible and state the minimum lesion overlap per voxel used (a conventional choice is voxels lesioned in at least 5 to 10 people, or about 10 percent of the sample).

**Methods.**

| Method | Use | Notes |
|---|---|---|
| Voxel-based lesion-symptom mapping (VLSM; Bates et al., 2003) | One continuous or binary outcome, one voxel at a time | Simple, but mass-univariate, so the correlation problem applies; use a test suited to the distribution of the outcome |
| Multivariate mapping (support vector regression, SVR-LSM; Zhang et al., 2014) | Distributed relationships, takes lesion volume into account | Needs more participants than a univariate map; cross-validate and report the stability |
| ROI or tract based | A priori anatomy | Choose regions before seeing outcomes |
| Disconnection measures | The question is white matter pathway damage | Use tools such as BCBtoolkit (Foulon et al., 2018) or the Lesion Quantification Toolkit (Griffis et al., 2021), which estimate tract disconnection from lesion masks using normative tractography |
| Lesion network mapping (Boes et al., 2015; Fox, 2018) | Which network a lesion location falls in, using a normative connectome | Results depend on the normative connectome and the thresholds, and need a comparison against control lesions |

Normative tractography and connectomes come from other people, so they do not reflect an individual's plasticity or atrophy. Say that when a result depends on them.

**Behavioural data.** The behavioural measure must be reliable and measured at a consistent time after the lesion. Chronic and acute lesion maps answer different questions.

**Reporting.** Lesion overlap map, number of participants, minimum overlap, volume control method, correction method and software, and the data and code where consent allows.

## 5. Diffusion MRI

**Check the data first.** A diffusion series needs b-values and gradient directions (`bval` and `bvec` files) that match the images, and that match the software's orientation convention. After DICOM conversion, gradient directions are a frequent source of silent error (flipped axes). Verify with the tool's gradient check and with a colour fractional anisotropy map, in which the corpus callosum should be red (left to right), the corticospinal tract blue (top to bottom) and the cingulum and long association tracts green.

**Preprocessing order (typical, with MRtrix3 and FSL).**
1. Denoising with the MP-PCA method (`dwidenoise`, Veraart et al., 2016) before any interpolation.
2. Gibbs ringing removal (`mrdegibbs`, Kellner et al., 2016) on full Fourier data.
3. Susceptibility distortion, eddy current and motion correction (FSL `topup` and `eddy`, Andersson and Sotiropoulos, 2016), using the MRtrix wrapper `dwifslpreproc` when you use MRtrix. This needs images with opposite phase encoding or a fieldmap. Review the eddy quality reports (`eddy_quad` and `eddy_squad`, Bastiani et al., 2019).
4. Bias field correction (`dwibiascorrect`) and brain mask (`dwi2mask`).
5. QSIPrep (Cieslak et al., 2021) bundles these steps in a container; read its command-line help for any tracking option and switch it off.

**Models.**
- The tensor model (fractional anisotropy, mean, axial and radial diffusivity) is valid for single-shell data with moderate b-values; it describes a voxel as one fibre population and mislabels crossing fibres. FA differences are not myelin or "integrity" differences (Jones et al., 2013).
- Multi-shell data permit constrained spherical deconvolution with multi-shell, multi-tissue response functions (Jeurissen et al., 2014) and models such as NODDI (Zhang et al., 2012), which carry model assumptions that must be stated.
- Tract-based spatial statistics (Smith et al., 2006) gives a skeleton-based voxel-wise analysis, and along-tract methods (AFQ; Yeatman et al., 2012; TractSeg, Wasserthal et al., 2018) give profile measures.

**Tractography.** Streamlines are model-based reconstructions, not measured axons. Studies show a large false positive rate and that anatomically valid connections are missed at the same time (Maier-Hein et al., 2017; Schilling et al., 2019). Use anatomical constraints (ACT, Smith et al., 2012), and filtering with SIFT2 (Smith et al., 2015) if streamline counts are used as connection strength, and do not interpret raw streamline counts as axon counts (Jones et al., 2013). For connectome analysis, record the parcellation, the number of streamlines, the seeding rule and the threshold.

**Multi-site and multi-shell.** Scanner and acquisition scheme change diffusion measures. Harmonise (Fortin et al., 2017) or include site, and do not combine acquisitions that differ in b-value without a model that allows for it.

**Quality control and exclusion.** Look at the eddy report, the number of outlier slices, motion and a colour FA map for each participant, with exclusion rules set before group analysis.

## 6. Common failures

1. Combining volumes or thickness from different pipelines or versions.
2. Cortical thickness with unfilled T1 hypointensities.
3. Reporting overlap only, for lesion segmentation.
4. A lesion-symptom map with no lesion-volume control and no multiple comparison correction.
5. Normalising a lesioned brain without a lesion mask in the cost function.
6. A flipped gradient table, found only by the colour FA map.
7. Streamline counts interpreted as connection strength with no filtering and no caveat.
8. Fractional anisotropy described as "white matter integrity" without hedging.

## References

- Bastiani, M., et al. (2019). Automated quality control for within and between studies diffusion MRI data using a non-parametric framework for movement and distortion correction. NeuroImage 184, 801-812.
- Bates, E., et al. (2003). Voxel-based lesion-symptom mapping. Nature Neuroscience 6, 448-450.
- Battaglini, M., Jenkinson, M. and De Stefano, N. (2012). Evaluating and reducing the impact of white matter lesions on brain volume measurements. Human Brain Mapping 33, 2062-2071.
- Billot, B., et al. (2023). SynthSeg: segmentation of brain MRI scans of any contrast and resolution without retraining. Medical Image Analysis 86, 102789.
- Boes, A. D., et al. (2015). Network localization of neurological symptoms from focal brain lesions. Brain 138, 3061-3075.
- Brett, M., Leff, A. P., Rorden, C. and Ashburner, J. (2001). Spatial normalization of brain images with focal lesions using cost function masking. NeuroImage 14, 486-500.
- Buckner, R. L., et al. (2004). A unified approach for morphometric and functional data analysis in young, old, and demented adults using automated atlas-based head size normalization. NeuroImage 23, 724-738.
- Cerri, S., et al. (2021). A contrast-adaptive method for simultaneous whole-brain and lesion segmentation in multiple sclerosis. NeuroImage 225, 117471.
- Cieslak, M., et al. (2021). QSIPrep: an integrative platform for preprocessing and reconstructing diffusion MRI data. Nature Methods 18, 775-778.
- Commowick, O., et al. (2018). Objective evaluation of multiple sclerosis lesion segmentation using a data management and processing infrastructure. Scientific Reports 8, 13650.
- DeMarco, A. T. and Turkeltaub, P. E. (2018). A multivariate lesion symptom mapping toolbox and examination of lesion-volume biases and correction methods in lesion-symptom mapping. Human Brain Mapping 39, 4169-4182.
- Fortin, J.-P., et al. (2017). Harmonization of multi-site diffusion tensor imaging data. NeuroImage 161, 149-170.
- Fortin, J.-P., et al. (2018). Harmonization of cortical thickness measurements across scanners and sites. NeuroImage 167, 104-120.
- Foulon, C., et al. (2018). Advanced lesion symptom mapping analyses and implementation as BCBtoolkit. GigaScience 7, giy004.
- Fox, M. D. (2018). Mapping symptoms to brain networks with the human connectome. New England Journal of Medicine 379, 2237-2245.
- Griffis, J. C., Metcalf, N. V., Corbetta, M. and Shulman, G. L. (2021). Lesion Quantification Toolkit: a MATLAB software tool for estimating grey matter damage and white matter disconnections in patients with focal brain lesions. NeuroImage: Clinical 30, 102639.
- Henschel, L., et al. (2020). FastSurfer: a fast and accurate deep learning based neuroimaging pipeline. NeuroImage 219, 117012.
- Hoopes, A., Mora, J. S., Dalca, A. V., Fischl, B. and Hoffmann, M. (2022). SynthStrip: skull-stripping for any brain image. NeuroImage 260, 119474.
- Isensee, F., et al. (2021). nnU-Net: a self-configuring method for deep learning-based biomedical image segmentation. Nature Methods 18, 203-211.
- Jeurissen, B., Tournier, J.-D., Dhollander, T., Connelly, A. and Sijbers, J. (2014). Multi-tissue constrained spherical deconvolution for improved analysis of multi-shell diffusion MRI data. NeuroImage 103, 411-426.
- Jones, D. K., Knosche, T. R. and Turner, R. (2013). White matter integrity, fiber count, and other fallacies: the do's and don'ts of diffusion MRI. NeuroImage 73, 239-254.
- Kellner, E., Dhital, B., Kiselev, V. G. and Reisert, M. (2016). Gibbs-ringing artifact removal based on local subvoxel-shifts. Magnetic Resonance in Medicine 76, 1574-1581.
- Kimberg, D. Y., Coslett, H. B. and Schwartz, M. F. (2007). Power in voxel-based lesion-symptom mapping. Journal of Cognitive Neuroscience 19, 1067-1080.
- Mah, Y.-H., Husain, M., Rees, G. and Nachev, P. (2014). Human brain lesion-deficit inference remapped. Brain 137, 2522-2531.
- Maier-Hein, K. H., et al. (2017). The challenge of mapping the human connectome based on diffusion tractography. Nature Communications 8, 1349.
- Mirman, D., et al. (2018). Corrections for multiple comparisons in voxel-based lesion-symptom mapping. Neuropsychologia 115, 112-123.
- Nachev, P., Coulthard, E., Jager, H. R., Kennard, C. and Husain, M. (2008). Enantiomorphic normalization of focally lesioned brains. NeuroImage 39, 1215-1226.
- Reuter, M., Schmansky, N. J., Rosas, H. D. and Fischl, B. (2012). Within-subject template estimation for unbiased longitudinal image analysis. NeuroImage 61, 1402-1418.
- Sati, P., et al. (2016). The central vein sign and its clinical evaluation for the diagnosis of multiple sclerosis: a consensus statement from the North American Imaging in Multiple Sclerosis Cooperative. Nature Reviews Neurology 12, 714-722.
- Schilling, K. G., et al. (2019). Limits to anatomical accuracy of diffusion tractography using modern approaches. NeuroImage 185, 1-11.
- Schmidt, P., et al. (2012). An automated tool for detection of FLAIR-hyperintense white-matter lesions in multiple sclerosis. NeuroImage 59, 3774-3783.
- Smith, R. E., Tournier, J.-D., Calamante, F. and Connelly, A. (2012). Anatomically-constrained tractography: improved diffusion MRI streamlines tractography through effective use of anatomical information. NeuroImage 62, 1924-1938.
- Smith, R. E., Tournier, J.-D., Calamante, F. and Connelly, A. (2015). SIFT2: enabling dense quantitative assessment of brain white matter connectivity using streamlines tractography. NeuroImage 119, 338-351.
- Smith, S. M., et al. (2006). Tract-based spatial statistics: voxelwise analysis of multi-subject diffusion data. NeuroImage 31, 1487-1505.
- Sperber, C. and Karnath, H.-O. (2017). Impact of correction factors in human brain lesion-behavior inference. Human Brain Mapping 38, 1692-1701.
- Veraart, J., et al. (2016). Denoising of diffusion MRI using random matrix theory. NeuroImage 142, 394-406.
- Wasserthal, J., Neher, P. and Maier-Hein, K. H. (2018). TractSeg: fast and accurate white matter tract segmentation. NeuroImage 183, 239-253.
- Wattjes, M. P., et al. (2021). 2021 MAGNIMS-CMSC-NAIMS consensus recommendations on the use of MRI in patients with multiple sclerosis. The Lancet Neurology 20, 653-670.
- Wiltgen, T., et al. (2024). LST-AI: a deep learning ensemble for accurate MS lesion segmentation. NeuroImage: Clinical (2024), article 103611.
- Yeatman, J. D., Dougherty, R. F., Myall, N. J., Wandell, B. A. and Feldman, H. M. (2012). Tract profiles of white matter properties: automating fiber-tract quantification. PLoS ONE 7, e49790.
- Zhang, H., Schneider, T., Wheeler-Kingshott, C. A. and Alexander, D. C. (2012). NODDI: practical in vivo neurite orientation dispersion and density imaging of the human brain. NeuroImage 61, 1000-1016.
- Zhang, Y., et al. (2014). Multivariate lesion-symptom mapping using support vector regression. Human Brain Mapping 35, 5861-5876.
- Andersson, J. L. R. and Sotiropoulos, S. N. (2016). An integrated approach to correction for off-resonance effects and subject movement in diffusion MR imaging. NeuroImage 125, 1063-1078.
