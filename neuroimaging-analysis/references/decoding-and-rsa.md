# Decoding, searchlight, RSA and encoding models

Research use only. Applies to fMRI, EEG, MEG and calcium imaging population data. Numbers are orientation values; confirm them against the cited papers and the installed software.

## 1. Pick the question first

| Question | Method |
|---|---|
| Does a region or time window carry information about a label (condition, stimulus class, choice)? | Cross-validated classification (decoding, MVPA) |
| Which locations carry it, with no region chosen in advance? | Searchlight decoding or RSA |
| How similar are the representations of stimuli, and does a model explain that geometry? | Representational similarity analysis (RSA) |
| How well do stimulus features predict the signal? | Encoding model (the reverse direction of decoding) |
| When does information appear and is it stable? | Time-resolved decoding and temporal generalisation (EEG and MEG) |

Use ordinary univariate contrasts (`fmri-preprocessing-glm-connectivity.md`) when the question is about average activation. Decoding answers whether information is present in a pattern, not whether a region is "involved in" a function and not how the information is coded.

## 2. Build the data matrix without leaking

Leakage is the most common serious error. Any step that learns from the data must be fitted on the training part of each split only.

- **Trial estimates for fMRI.** Fit one beta per trial or one per run and condition. For event-related designs with close trials, a least-squares-separate estimate (one model per trial, all other trials as one nuisance regressor) gives more stable single-trial estimates than one big model (Mumford et al., 2012). Do not smooth for fine-grained patterns unless planned.
- **Splits follow the data's dependence.** In fMRI, trials from one run share noise and slow drift, so hold out whole runs (leave-one-run-out). In EEG and MEG, hold out blocks or runs when they exist. Random trial-wise folds across a run overstate accuracy.
- **Inside the fold:** feature scaling, dimension reduction, feature selection, hyper-parameter tuning, and any removal of the mean pattern. Put them in a pipeline object so they refit per fold. Tuning with nested cross-validation uses an inner loop that never sees the test fold.
- **Class balance.** Balance classes by design, or use balanced accuracy or area under the curve and stratified splits. A majority-class model on 70/30 labels scores 70 percent.
- **Confounds that predict the label.** Reaction time, motion, trial order, stimulus luminance and visual or acoustic properties can all be decoded. Check that nuisance variables do not predict the label, or regress them out within folds (a confound-aware design is better than hoping).
- **Selection by the label.** Choosing voxels, channels or time windows by their relationship to the label on the whole dataset is circular (Kriegeskorte et al., 2009). Do it inside the training fold or use an independent localiser.

## 3. Classifiers and chance

- Start with a regularised linear model (logistic regression or a linear support vector machine). Linear readouts are easier to interpret and rarely worse than nonlinear ones with small samples. Check the regularisation strength by nested cross-validation, not by the test result.
- Report cross-validated accuracy or area under the curve with the cross-validation scheme, number of folds, number of trials per class and the training size.
- **Chance level.** With few trials, accuracies above the nominal chance level occur by chance, and the spread is wide (Combrisson and Jerbi, 2015). Use a permutation test: refit with shuffled labels (shuffled within runs when the cross-validation holds out runs), build the null distribution of the accuracy, and take a p-value from it. 1,000 shuffles is a minimum for p near 0.05; use more for small p.
- **Group inference.** A t-test of accuracies against chance across participants asks whether the average participant's accuracy exceeds chance in a way that could come from a few people; it does not say the effect is typical of the population. Prevalence inference (Allefeld et al., 2016) answers that question. Whichever you use, name it.
- **Reading the numbers.** A small accuracy over chance can be real. A high accuracy is not evidence of a rich code. Compare with a ceiling that comes from the data's reliability, and say how many people showed the effect.
- Assessment of decoders, cross-validation pitfalls and guidelines: Varoquaux et al. (2017).

## 4. Searchlight

A searchlight decodes within small spheres (or on surface patches) centred on each location (Kriegeskorte et al., 2006). The result is an accuracy map. Problems to plan for:

- The sphere overlaps its neighbours, so the map is spatially smooth, and the centre of a significant sphere is not the source of the information.
- The map has tens of thousands of tests; use permutation-based family-wise control (`inference-and-reporting.md`).
- Do not use the map to define regions and then test the same data again.
- Compute is large; run it as a cluster job (`ucsf-hpc`) and fix the sphere radius in advance.

## 5. Representational similarity analysis (Kriegeskorte et al., 2008)

1. Compute a representational dissimilarity matrix (RDM) per participant and region: one entry for every pair of conditions.
2. Choose the distance. Correlation distance is common. Cross-validated distances such as the crossnobis estimate (Walther et al., 2016) are unbiased by noise and have a meaningful zero, which makes a test of "any difference between these two conditions" valid. Use cross-validation across runs.
3. Compare RDMs with model RDMs using a rank correlation or a regression, and compare several models in one analysis.
4. **Noise ceiling.** Report the lower and upper bounds of the correlation that an ideal model could reach given between-participant reliability (Nili et al., 2014). A model near the ceiling is as good as the data allow.
5. **Inference.** Bootstrap or permute over stimuli and over participants, not over cells of the matrix, because the entries of an RDM are not independent.
6. Pattern component modelling and encoding models are related members of one family (Diedrichsen and Kriegeskorte, 2017). Choose by the question.

Condition RDMs from confounded designs mislead; make sure the model RDM is not explained by a nuisance variable such as presentation order or low-level image statistics.

## 6. Encoding models

Fit a regularised linear model from stimulus features (for example, a language model's layer, a visual model's activations, a semantic feature set) to each voxel, channel or neuron, and score it on held-out data. The score is a prediction correlation or explained variance on data never used for fitting. Choose regularisation by cross-validation inside the training set, and use held-out data from a different run or a different stimulus set to claim generalisation. Encoding scores depend on how correlated the feature set is with the held-out stimuli; test against a control feature space.

## 7. EEG and MEG time-resolved decoding

- A separate classifier is fit at each time point (or in a short sliding window) and scored on held-out trials.
- **Temporal generalisation** trains at one time point and tests at all others, giving a matrix (King and Dehaene, 2014). A diagonal-only pattern suggests a sequence of transient codes; a block of generalisation suggests a sustained one.
- Averaging small groups of trials into pseudo-trials improves signal-to-noise for classification, and must be done inside the folds.
- Statistics across time use cluster-based permutation or a similar procedure; see `eeg-meg.md`, and mind what cluster tests do and do not say about onset time.
- In MNE-Python, the `mne.decoding` module has `SlidingEstimator`, `GeneralizingEstimator`, `cross_val_multiscore`, `LinearModel`, `Vectorizer` and `CSP`. Check the installed version's documentation for argument names.

## 8. Classifier weights are not maps of the signal

The weights of a linear decoder depend on the noise as well as the signal, and a large weight can sit on a channel that carries only noise that cancels shared noise elsewhere. To show where the information is, convert weights to activation patterns (Haufe et al., 2014); MNE's `get_coef` with `inverse_transform` does this for a `LinearModel`. Do not read raw weights as brain maps.

## 9. Common failures

1. Preprocessing, scaling or feature selection fitted on all data, then cross-validated.
2. Trial-wise folds within a run, which leaks drift and noise.
3. Accuracy tested against nominal chance with a small number of trials.
4. A t-test of accuracies reported as if it showed a typical effect.
5. Weights shown as brain maps.
6. A decodable label that is really a confound (response, order, motion, stimulus property).
7. Searchlight map thresholded at an uncorrected level.
8. A noise ceiling not reported, so a low correlation cannot be read.

## References

- Allefeld, C., Goergen, K. and Haynes, J.-D. (2016). Valid population inference for information-based imaging: from the second-level t-test to prevalence inference. NeuroImage 141, 378-392.
- Combrisson, E. and Jerbi, K. (2015). Exceeding chance level by chance: the caveat of theoretical chance levels in brain signal classification and statistical assessment of decoding accuracy. Journal of Neuroscience Methods 250, 126-136.
- Diedrichsen, J. and Kriegeskorte, N. (2017). Representational models: a common framework for understanding encoding, pattern-component, and representational-similarity analysis. PLoS Computational Biology 13, e1005508.
- Haufe, S., et al. (2014). On the interpretation of weight vectors of linear models in multivariate neuroimaging. NeuroImage 87, 96-110.
- King, J.-R. and Dehaene, S. (2014). Characterizing the dynamics of mental representations: the temporal generalization method. Trends in Cognitive Sciences 18, 203-210.
- Kriegeskorte, N., Goebel, R. and Bandettini, P. (2006). Information-based functional brain mapping. PNAS 103, 3863-3868.
- Kriegeskorte, N., Mur, M. and Bandettini, P. (2008). Representational similarity analysis: connecting the branches of systems neuroscience. Frontiers in Systems Neuroscience 2, 4.
- Kriegeskorte, N., Simmons, W. K., Bellgowan, P. S. F. and Baker, C. I. (2009). Circular analysis in systems neuroscience: the dangers of double dipping. Nature Neuroscience 12, 535-540.
- Mumford, J. A., Turner, B. O., Ashby, F. G. and Poldrack, R. A. (2012). Deconvolving BOLD activation in event-related designs for multivoxel pattern classification analyses. NeuroImage 59, 2636-2643.
- Nili, H., et al. (2014). A toolbox for representational similarity analysis. PLoS Computational Biology 10, e1003553.
- Varoquaux, G., et al. (2017). Assessing and tuning brain decoders: cross-validation, caveats, and guidelines. NeuroImage 145, 166-179.
- Walther, A., et al. (2016). Reliability of dissimilarity measures for multi-voxel pattern analysis. NeuroImage 137, 188-200.
