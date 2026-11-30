<h1 align="center">
  <img src="docs/assets/hero-overview.svg" width="100%"
       alt="ADHD-200 MRI/fMRI — confound-aware benchmark with subject-level cross-validation, nested leave-one-site-out testing and prespecified statistics" />
</h1>

<p align="center">
  <a href="https://github.com/NingyuSUN/adhd-mri-fmri/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/NingyuSUN/adhd-mri-fmri/ci.yml?branch=main&amp;label=CI&amp;labelColor=03522D&amp;style=flat-square" alt="Repository checks" /></a>
  <a href=".github/workflows/ci.yml"><img src="https://img.shields.io/badge/Python-3.10%20%7C%203.12-197A56?labelColor=03522D&amp;style=flat-square" alt="Python 3.10 and 3.12" /></a>
  <a href="docs/paper/FRESH_REPRODUCTION_STATUS.md"><img src="https://img.shields.io/badge/fusion%20replay%202026--09--14-66%2F66%20units-03522D?labelColor=03522D&amp;style=flat-square" alt="Fusion replay accepted 2026-09-14: 66 of 66 units matched" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-197A56?labelColor=03522D&amp;style=flat-square" alt="MIT license" /></a>
</p>

> **Do structural MRI and resting-state fMRI add predictive information beyond demographics and motion, and does that information transfer to unseen sites?**

A confound-aware ADHD-200 benchmark: its controlled comparisons score structural-MRI and resting-state-fMRI models against
matched non-imaging baselines (age, sex, site and motion/QC as applicable) under subject-level cross-validation and
leave-one-site-out (LOSO) testing, with a prespecified statistical protocol for the later fusion analysis and CI checks on
the published tables.
The result is a documented negative finding: on the 409-subject fMRI benchmark **the age + sex + motion/QC baseline scored
above every imaging feature set under both mixed-site CV and LOSO**, and the tested imaging models did not establish
stable confound-independent generalization across sites.

Independently developed by Ningyu Sun · **[Project evidence: ownership, methods, results and reproducibility](docs/PROJECT_EVIDENCE.md)**

## Main findings

Selected fMRI results on the 409-subject benchmark:

| Evaluation | Features | ROC-AUC |
|---|---|---:|
| Repeated mixed-site CV | Age + sex + motion/QC | 0.677 ± 0.058 |
| Repeated mixed-site CV | Functional connectivity + frozen BrainLM | 0.595 ± 0.031 |
| Nested leave-one-site-out | Age + sex + motion/QC | 0.686 |
| Nested leave-one-site-out | Frozen BrainLM | 0.512 |

In this table, mixed-site CV is five repeats of four subject-level folds and ± is the fold standard deviation, not a
confidence interval; LOSO is the macro average over evaluable held-out sites. The two protocols answer different
questions — [how to read these numbers](docs/LIMITATIONS.md#reading-the-headline-numbers).

Results from the other branches, each on its own cohort:

- **Structural MRI.** Structural models also failed to show a reliable advantage over confounds: under strict LOSO the
  age + sex baseline scored above pretrained Swin-T and the ROI-guided CNN. [Results](docs/RESULTS.md)
- **Prespecified fusion analysis** (three overlapping QC cohorts of 350, 302 and 375 subjects). In the primary cohort,
  adding structural MRI to the confound-plus-functional model changed mixed-site CV AUC by −0.011 (corrected 90% interval
  −0.040 to +0.017); equivalence within ±0.02 was not established. The pair-weighted LOSO estimate changed sign across the
  cohorts (+0.028, −0.086, −0.043). [Statistical interpretation](docs/paper/STATISTICAL_INTERPRETATION.md)
- **Feature-level replay.** Refitting that fusion analysis from frozen derivatives with the same training code reproduced
  the original predictions in all 66 evaluation units (45 CV folds, 21 held-out-site units; 17 model outputs each; maximum
  difference 0.0). It is a recorded acceptance, not a CI job, and does not cover raw-MRI preprocessing. [Replay record](docs/paper/FRESH_REPRODUCTION_STATUS.md)

<a name="five-minute-review"></a>

## 30-Second Quickstart

Python 3.10 or later, standard library only. No ADHD-200 data, no model training.

```bash
git clone https://github.com/NingyuSUN/adhd-mri-fmri.git && cd adhd-mri-fmri
python tools/quickstart.py --output-dir artifacts/quickstart
python tools/validate_public_artifacts.py
```

Open `artifacts/quickstart/summary.md` for the generated report. It summarizes the later fusion analysis (primary QC cohort),
not the headline table above; the [table and figure index](results/tables_figures_20260914/index.html) lists the full package.
CI runs both tools on Python 3.10 and 3.12, and the unit tests on 3.12 (`python -m pytest reproduction/tests -q` after installing `reproduction/requirements-statistics.lock`).

## Evaluation Design

The controlled comparisons span an ROI-guided CNN and pretrained Swin-T on structural MRI; connectivity, spectral, 1D-CNN,
temporal-Transformer and frozen-BrainLM models on fMRI; and structural + functional late fusion.

- **Subject is the split unit.** Slices and time windows from one participant never cross a train/test boundary. [Methods](docs/METHODS.md)
- **Confounds are explicit baselines.** An imaging model is treated as evidence of signal only if it outperforms a
  baseline built from the available non-imaging variables under the same evaluation. [Case study](docs/CASE_STUDY.md)
- **Fitting stays inside the training fold.** Imputation, scaling, feature selection, residualization and hyperparameter
  selection never use a held-out fold or site. [Reproducibility guide](docs/REPRODUCIBILITY.md)
- **Robustness is probed.** Motion-restricted cohorts, frame scrubbing, training-fold residualization and within-site
  validation did not reveal a reproducible image-derived gain. [Results](docs/RESULTS.md)
- **Statistics are fixed before the confirmatory run.** A symmetric primary contrast, a Nadeau–Bengio corrected interval and
  a ±0.02 AUC equivalence test were frozen internally before the run and first published together with the results and the deviation
  log; a post hoc audit then corrected a reported site weight (NYU: 67.07% of case-control pairs, not about 40%). [Protocol](docs/analysis_v2_protocol.md)
- **Public tables are checked in CI.** CI compares the headline table with `docs/RESULTS.md`, re-verifies the SHA-256 manifest
  of the fusion analysis's package (14 tables, 9 publication figures) and runs the quickstart. [Engineering guide](docs/ENGINEERING.md)

<details>
<summary>View the full evaluation workflow</summary>

```mermaid
flowchart TD
    A["ADHD-200 participants + QC"] --> B["Structural MRI volumes"]
    A --> C["Resting-state fMRI time series"]
    A --> D["Demographics + motion/QC baseline"]
    B --> E["Subject-level mixed-site CV or held-out-site evaluation"]
    C --> E
    D --> E
    E --> F["Training-fold transforms + model fitting"]
    F --> G["Inner selection: classical / CNN / Transformer / BrainLM + fusion"]
    G --> H["Held-out predictions"]
    H --> I["Increment over confounds + site/QC sensitivity"]
```

This summarizes several experiments; each uses its documented cohort and split.

</details>

## Documentation & Artifacts

| Resource | Entry point |
|---|---|
| Project evidence | [Ownership, methods, results and reproducibility](docs/PROJECT_EVIDENCE.md) · [Case study](docs/CASE_STUDY.md) |
| Results | [Model-by-model results](docs/RESULTS.md) · [Final report](docs/FINAL_REPORT.md) · [Model card](docs/MODEL_CARD.md) |
| Methods and data | [Methods](docs/METHODS.md) · [Data layout and terms](docs/DATA.md) · [Engineering guide](docs/ENGINEERING.md) |
| Confirmatory statistics | [Protocol](docs/analysis_v2_protocol.md) · [Deviations](docs/analysis_v2_deviations.md) · [Results](docs/analysis_v2_results.md) · [Audit](docs/paper/STATISTICAL_INTERPRETATION.md) |
| Reproduction | [Replay record](docs/paper/FRESH_REPRODUCTION_STATUS.md) · [Reproduction guide](reproduction/README.md) · [Table and figure package](results/tables_figures_20260914/index.html) |
| Limitations | [Caveats behind the headline numbers and the reproducibility claims](docs/LIMITATIONS.md) |
| Project record | [Status](docs/PROJECT_STATUS.md) · [Changelog](CHANGELOG.md) · [Full documentation index](docs/README.md) · [Citation](CITATION.cff) |

Research use only: this is not an ADHD diagnostic system, and the negative finding applies to the tested data and
methods ([limitations](docs/LIMITATIONS.md)). Code: MIT. ADHD-200 data remain subject to their original terms.
