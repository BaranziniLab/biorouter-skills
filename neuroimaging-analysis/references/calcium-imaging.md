# Calcium imaging: Suite2p, CaImAn, deconvolution and statistics

Research use only. This skill owns calcium imaging analysis (two-photon, one-photon miniscope and a short note on fibre photometry). Suite2p (GPL-3.0) and CaImAn (GPL-2.0) are tools the person installs from their own releases: run them through their command line or Python interfaces, never copy their source into a skill, script or repository. Parameter names and defaults differ between releases (Suite2p in particular changed its settings layout in recent major versions), so read the installed version's documentation and record the settings file you actually ran. Numbers below are orientation values.

## 1. Choose the pipeline by modality

| Data | Usual route | Notes |
|---|---|---|
| Two-photon, sparse or moderate labelling | Suite2p or CaImAn (constrained non-negative matrix factorisation) | Both run registration, cell detection, signal extraction and deconvolution |
| Two-photon, dense labelling | Suite2p or CaImAn with attention to overlapping cells | Overlapping cell bodies are the main failure |
| One-photon miniscope | CaImAn's CNMF-E mode (Zhou et al., 2018) or a miniscope-specific pipeline | The large, structured out-of-focus background defeats methods designed for two-photon data |
| Fibre photometry | Photometry-specific analysis, no cell extraction | Population signal from one fibre; see section 8 |

Suite2p's reference is Pachitariu et al. (2017); CaImAn's is Giovannucci et al. (2019); the factorisation model comes from Pnevmatikakis et al. (2016).

## 2. Inputs and data hygiene

- Record frame rate, number of planes, number of channels, which channel carries the indicator, indicator and promoter, zoom, objective, field size in micrometres and pixel size. Cell diameter in pixels follows from pixel size, so it differs across zoom levels.
- Keep the raw movie. Registered movies are large; delete them only after analysis is final and the settings are saved.
- Work in the BIDS-like layout your lab uses, or convert to NWB for sharing (`neurophysiology-analysis` handles NWB conversion).
- Animals: record the animal, session, field of view and depth. These identify the units of analysis (section 7).
- Large movies and CaImAn runs need substantial memory and disk. Run on the cluster through `ucsf-hpc`; Suite2p runs on CPU; whether a GPU helps depends on the version and on optional steps such as Cellpose-based detection.

## 3. Motion correction

- Awake behaving recordings need non-rigid registration; brain tissue moves unevenly with heartbeat, respiration and locomotion. Rigid registration is enough for stable head-fixed anaesthetised preparations.
- For one-photon data, spatial filtering of the frames before estimating shifts improves registration, because the background otherwise dominates the correlation.
- Check the result: view the registered movie and the mean image, and check the registration quality plots the tool provides. Frames with poor correlation to the reference should be flagged and examined. Crop edges that shift out of the field of view, and distrust cells at the edges.
- Slow drift of the focal plane (axial motion) cannot be fixed by in-plane registration. If cells appear and disappear, split the session or exclude them.
- Registration to a reference built from a stable part of the session is better than a reference from the first few frames when the session is long.

## 4. Cell detection

- Set the expected cell diameter (or the equivalent) from the anatomy and the pixel size. Typical neuronal cell bodies span roughly ten to twenty micrometres; measure your own preparation.
- Detection methods find activity, so silent cells are missed. A structural channel (a red fluorescent protein expressed in all neurons) allows detection of inactive cells and a way to check labelling.
- Dendrites and axonal boutons are not spatially compact in a single plane; use settings suited to them rather than soma defaults.
- Automated classifiers sort candidates into cells and not-cells. Treat their output as a first pass. Curate by eye on a fixed protocol (mean image, activity trace, shape, neighbourhood), by a rater blind to condition, with the rule written down. Report how many candidates were accepted and rejected.
- Multi-plane data: a cell can appear in neighbouring planes. Check for and remove duplicates.
- Longitudinal tracking of the same cells across days is a separate registration problem; use a tool made for it and check matches visually.

## 5. Neuropil and fluorescence traces

- The fluorescence of a cell contains light from the surrounding neuropil. The usual correction subtracts a scaled neuropil trace: corrected trace equals the raw trace minus a coefficient times the neuropil trace (Chen et al., 2013, used a coefficient of 0.7 in their cortical recordings). A fixed coefficient such as that is a convention; the best value depends on the indicator, the preparation and the optics. Suite2p applies a fixed coefficient (a default of 0.7) rather than estimating it per cell. Check the installed version.
- Over-subtraction makes traces dip below baseline and creates negative dF/F; under-subtraction makes neighbouring cells look correlated. Look at cells next to blood vessels, which should carry no real signal.
- Compute dF/F with a baseline that suits the recording: a rolling low percentile, a rolling minimum of smoothed data, or a long-timescale estimate. A baseline close to zero after neuropil subtraction produces enormous dF/F values for small noise; guard against it by using a minimum baseline value or working in a different unit.
- Photobleaching lowers the baseline over a session. A rolling baseline handles it, a fixed one does not.
- Indicator kinetics matter: GCaMP6 variants (Chen et al., 2013), jGCaMP7 (Dana et al., 2019) and jGCaMP8 (Zhang et al., 2023) differ in rise and decay time and in the linearity of the response to action potentials, so the analysis time scale and the deconvolution decay constant must be set for the indicator and the frame rate.

## 6. Deconvolution and spike inference

- Deconvolution estimates the underlying spiking-related activity from the fluorescence trace. Common choices are OASIS (Friedrich et al., 2017, in Suite2p and CaImAn) and supervised networks such as CASCADE (Rupprecht et al., 2021), which are trained on data with ground truth and are matched to noise level and frame rate.
- The output is a relative activity estimate, not a verified spike count. Do not report firing rates in hertz from deconvolved traces unless a method calibrated on your indicator and noise level supports it.
- The decay time constant is the main parameter; set it from the indicator and frame rate, and check on some cells that deconvolved traces and the raw transients correspond.
- For analyses that depend on timing within a frame, note the line-scan delay between the top and bottom of the field and between planes.
- Compare the results with and without deconvolution when a conclusion depends on timing or on the sparseness of activity.

## 7. Statistics: the unit is the animal, not the cell

Cells from one animal are not independent samples of the population. Treating each cell as an independent observation (pseudoreplication) inflates the false positive rate (Lazic, 2010). Choose a design-appropriate analysis:

- Average across cells within animal and test across animals, or
- Use a mixed-effects model with random effects for animal (and session or field of view nested within), which uses the cell-level data and respects the nesting (Aarts et al., 2014).
- Report the number of animals, sessions, fields of view and cells at each level.
- Population analyses (decoding, dimensionality, correlations) follow `decoding-and-rsa.md`: split by trial or by block, not by random time points, because adjacent frames are correlated; shuffle with methods that preserve the autocorrelation of each trace when you test noise correlations.
- Selecting responsive cells from the same trials used to compare conditions is circular (Kriegeskorte et al., 2009); select on independent trials or an independent condition.

## 8. Fibre photometry (short note)

A single optical fibre records a bulk fluorescence from many cells. There is no cell extraction. Motion and bleaching are handled with a control channel excited near the isosbestic point of the indicator (about 405 to 415 nm for GCaMP), fitted to the signal channel by regression (robust regression is common) and not by simple subtraction of raw values (Lerner et al., 2015). Report how the fit was done, the baseline, and the unit (dF/F or z-score), and use animals as the unit of analysis.

## 9. Reporting

Indicator and delivery, preparation and animals, microscope and acquisition settings, pipeline and version with the full settings file, motion correction method, cell selection criteria and rater blinding, neuropil coefficient, baseline method, deconvolution method and decay constant, numbers of animals, sessions, fields and cells, the statistical unit and model, and code and data availability.

## 10. Common failures

1. Cells treated as independent samples across animals.
2. Rigid registration of awake data with no check of the registered movie.
3. Soma default settings applied to dendrites or boutons.
4. A neuropil coefficient copied from a paper with no check on the data.
5. dF/F computed on a baseline near zero.
6. Deconvolved values reported as spike rates.
7. Responsive cells selected from the trials then used for the comparison.
8. Suite2p or CaImAn source pasted into a repository or skill; the tools are installed and run, not copied.

## References

- Aarts, E., Verhage, M., Veenvliet, J. V., Dolan, C. V. and van der Sluis, S. (2014). A solution to dependency: using multilevel analysis to accommodate nested data. Nature Neuroscience 17, 491-496.
- Chen, T.-W., et al. (2013). Ultrasensitive fluorescent proteins for imaging neuronal activity. Nature 499, 295-300.
- Dana, H., et al. (2019). High-performance calcium sensors for imaging activity in neuronal populations and microcompartments. Nature Methods 16, 649-657.
- Friedrich, J., Zhou, P. and Paninski, L. (2017). Fast online deconvolution of calcium imaging data. PLoS Computational Biology 13, e1005423.
- Giovannucci, A., et al. (2019). CaImAn: an open source tool for scalable calcium imaging data analysis. eLife 8, e38173.
- Kriegeskorte, N., Simmons, W. K., Bellgowan, P. S. F. and Baker, C. I. (2009). Circular analysis in systems neuroscience: the dangers of double dipping. Nature Neuroscience 12, 535-540.
- Lazic, S. E. (2010). The problem of pseudoreplication in neuroscientific studies: is it affecting your analysis? BMC Neuroscience 11, 5.
- Lerner, T. N., et al. (2015). Intact-brain analyses reveal distinct information carried by SNc dopamine subcircuits. Cell 162, 635-647.
- Pachitariu, M., et al. (2017). Suite2p: beyond 10,000 neurons with standard two-photon microscopy. bioRxiv, doi:10.1101/061507.
- Pnevmatikakis, E. A., et al. (2016). Simultaneous denoising, deconvolution, and demixing of calcium imaging data. Neuron 89, 285-299.
- Rupprecht, P., et al. (2021). A database and deep learning toolbox for noise-optimized, generalized spike inference from calcium imaging. Nature Neuroscience 24, 1324-1337.
- Zhang, Y., et al. (2023). Fast and sensitive GCaMP calcium indicators for imaging neural populations. Nature 615, 884-891.
- Zhou, P., et al. (2018). Efficient and accurate extraction of in vivo calcium signals from microendoscopic video data. eLife 7, e28728.
