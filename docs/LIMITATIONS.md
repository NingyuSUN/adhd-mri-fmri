# Limitations

The [README](../README.md) keeps its summary short. This page holds the caveats behind the headline numbers and the reproducibility claims. Model-by-model numbers are in [RESULTS.md](RESULTS.md); the post hoc audit of the confirmatory analysis is in [paper/STATISTICAL_INTERPRETATION.md](paper/STATISTICAL_INTERPRETATION.md).

## Reading the headline numbers

- **Mixed-site CV** in the README table uses five repeats of four subject-level folds stratified by site and label. Its ± values are fold standard deviations, not confidence intervals. The fusion analysis reuses the saved 5-repeat × 3-fold splits and reports a corrected 90% interval.
- **Leave-one-site-out (LOSO)** values in the README table are macro averages across evaluable held-out sites. The structural LOSO values in [RESULTS.md](RESULTS.md) are pooled out-of-fold AUCs, and the fusion LOSO contrasts are within-site pair-weighted. These summaries are not interchangeable: in the primary cohort, the primary fusion contrast is +0.02754 pair-weighted but −0.01543 as an equal-site macro average.
- These protocols answer different questions and should not be treated as interchangeable scores. Mixed-site CV measures discrimination within ADHD-200 when every fold contains all sites; nested LOSO is a stress test for transfer to an unseen acquisition site.
- The README findings, banner and workflow diagram summarize several experiments; each uses its documented cohort and split. The four headline AUCs come from the locked 409-subject fMRI benchmark, and the structural results from a separate structural cohort (N = 923 as reported in RESULTS.md; 924 for the ROI-guided CNN). The prespecified statistics, the "66 / 66" replay count and the hash-bound table and figure package all belong to the later structural + functional fusion analysis on three overlapping QC cohorts (350, 302 and 375 subjects). That replay does not refit the 409-subject benchmark, and the 409-subject metrics are not paired baselines for the later cohorts.
- A baseline of age, sex and motion/QC that scores highest is a confound baseline, not a biomarker; see [Confounding](#confounding).
- Calibration diagnostics are descriptive; independent external validation is absent.

## Dataset and labels

ADHD-200 combines sites with different scanners, protocols, recruitment, class prevalence, age distributions, and sex distributions. ADHD itself is heterogeneous, and binary diagnosis labels do not capture subtype, symptom severity, comorbidity, medication, or developmental trajectories.

## Confounding

Age, sex, motion, and QC variables are strongly predictive. This does not mean they are valid biomarkers. They can encode recruitment and acquisition differences or diagnosis-correlated behavior. Any model using these variables must be interpreted as a confound baseline, not a diagnostic solution.

## Site generalization

Strict LOSO is intentionally difficult and better reflects transport to an unseen acquisition site. Some sites are small or single-class, so not every site contributes an estimable held-out AUC. Macro AUC is consequently uncertain and should be read together with site-wise results and bootstrap intervals.

## Structural MRI

The structural branch relies heavily on 2D slices and predefined ROIs, with one pretrained Swin-T experiment. These are practical baselines but do not exhaust volumetric or self-supervised methods. The matched confound baselines and strict site-held-out results nevertheless prevent interpreting the tested structural models as robust biomarkers.

## fMRI preprocessing

The work uses public derivatives and A424 time series, with additional motion restriction and frame scrubbing in robustness analyses. Nuisance modeling, temporal filtering, atlas choice, scrubbing thresholds, and scan duration can all affect connectivity estimates. The stage-3 cohort is smaller (`n=246`), reducing precision.

## Representation and model capacity

Frozen BrainLM, connectivity summaries, spectral features, selected edges, graph prototypes, and spatial modules do not cover every possible representation. However, repeated failure across strict and within-site checks means a more complex architecture alone is not strong evidence that the current data can support robust prediction.

## Metrics

AUC measures ranking, not calibration or clinical utility. Pooled AUC can be inflated or suppressed by site prevalence, so macro site AUC is primary. Confidence intervals remain wide for several comparisons.

## Leave-one-site-out uncertainty and QC sensitivity

The planned v2 reanalysis did not establish its primary equivalence hypothesis. Its primary LOSO increment was positive (+0.028), while two other QC cohorts gave negative estimates. The original site-stratified bootstrap conditions on fixed sites and models; it omits uncertainty from training and unseen-site sampling. The sign changes do not prove LOSO is invalid or establish the cause of instability.

A [post hoc audit](paper/STATISTICAL_INTERPRETATION.md) corrects NYU's primary pair weight to 67.07% (39.7% is its participant fraction). On common subjects with fixed weights, most of the QC-related shift persists. Further descriptive decomposition implicates the selected final fusion weight. This does not isolate all sources of training/tuning variability or establish causation.

The original corrected CV interval and its df=2 sensitivity do not establish equivalence to ±0.02. Cohorts and repeated folds reuse participants, and the many secondary comparisons are exploratory without family-wise error control.

The v2 protocol was frozen internally before the confirmatory run and first published together with its results. It is therefore described as prespecified, not as externally pre-registered, and the data had already been explored before it was written. The LOSO inner selection used a single stratified 85/15 holdout rather than the planned inner three-fold procedure, and the selected models were not refit on all six training sites; see the [deviation log](analysis_v2_deviations.md) and the [methods clarification](paper/METHODS_CLARIFICATION_20260914.md).

## Reproducibility scope

- **Quickstart.** `tools/quickstart.py` and `tools/validate_public_artifacts.py` read and check committed aggregate results. They do not train a model or reproduce raw-image preprocessing, and they require no subject-level data. The generated report and the SHA-256 manifest cover the fusion analysis's table and figure package; for the 409-subject headline table, CI checks only that the README agrees with [RESULTS.md](RESULTS.md) and the summary documents.
- **Feature-level replay.** The recorded [replay acceptance](paper/FRESH_REPRODUCTION_STATUS.md) covers 66 evaluation units (45 CV and 21 LOSO) of the fusion analysis. It is fresh fitting from frozen time-series and volume derivatives with hash-identical training code, not an independently authored algorithm, and it is a recorded acceptance rather than a CI job. The [reproduction guide](../reproduction/README.md) describes the required private derivatives and execution environment.
- **What the replay does not establish.** End-to-end reproducibility from raw MRI, expert anatomical QC, causal interpretation, external validation, and clinical utility.
- **Historical graph models.** The archived GCN/GAT prototype was run in Colab with a diagnosis-stratified 80/20 split and inspected test performance during training. Its historical scores are not independently reproduced final-test performance, and the later benchmark scores and replay evidence must not be attributed to it; see the [project evidence guide](PROJECT_EVIDENCE.md).

## Scope of the negative finding

Site and demographic structure, overlapping QC cohorts, limited sample size, and selection instability restrict interpretation. The three QC cohorts overlap and are not independent replications. Negative findings apply to the tested data and methods, not every possible imaging biomarker.

## External validation

The project has no prospective, independently collected external test cohort. The analyses therefore support only a research conclusion within the documented ADHD-200 setting.

## Clinical restriction

Research use only: this is not an ADHD diagnostic system. No output is validated for diagnosis, screening, treatment selection, or individual risk communication.
