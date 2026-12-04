<h1 align="center">
  <img src="docs/assets/hero-overview.svg" width="100%"
       alt="On held-out ADHD-200 sites, age, sex, and motion/QC scored 0.686 ROC-AUC while frozen BrainLM scored 0.512. A separate feature-level fusion replay matched all 66 evaluation units." />
</h1>

<p align="center">
  <a href="https://github.com/NingyuSUN/adhd-mri-fmri/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/NingyuSUN/adhd-mri-fmri/ci.yml?branch=main&amp;label=CI&amp;labelColor=03522D&amp;style=flat-square" alt="Repository checks" /></a>
  <a href=".github/workflows/ci.yml"><img src="https://img.shields.io/badge/Python-3.10%20%7C%203.12-197A56?labelColor=03522D&amp;style=flat-square" alt="Python 3.10 and 3.12" /></a>
  <a href="docs/paper/FRESH_REPRODUCTION_STATUS.md"><img src="https://img.shields.io/badge/fusion%20replay-66%2F66%20units-03522D?labelColor=03522D&amp;style=flat-square" alt="Fusion replay matched 66 of 66 units" /></a>
  <a href="results/tables_figures_20260914/PACKAGE_MANIFEST.json"><img src="https://img.shields.io/badge/artifacts-SHA--256%20verified-197A56?labelColor=03522D&amp;style=flat-square" alt="SHA-256 artifact manifest" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-197A56?labelColor=03522D&amp;style=flat-square" alt="MIT license" /></a>
</p>

<p align="center"><a href="docs/PROJECT_EVIDENCE.md"><strong>Project Evidence</strong></a> · <a href="docs/RESULTS.md">Model-by-Model Results</a> · <a href="docs/paper/STATISTICAL_INTERPRETATION.md">Fusion Audit</a> · <a href="results/tables_figures_20260914/index.html">14-Table &amp; 9-Figure Package</a></p>

**ADHD-200 MRI / fMRI** is a confound-aware neuroimaging benchmark testing whether structural MRI (`ROI-CNN`, pretrained `Swin-T`), resting-state fMRI (connectivity, spectral, `1D-CNN`, temporal Transformer, frozen `BrainLM`), or multimodal fusion add generalizable signal beyond matched demographic and motion/QC baselines. Under both subject-level cross-validation and strict leave-one-site-out (LOSO) evaluation, **age + sex + motion/QC (`0.686` LOSO AUC) outperformed every tested imaging representation (`0.512` for frozen `BrainLM`)**, establishing a rigorously audited negative result.

## Main findings

Selected resting-state fMRI results on the 409-subject benchmark:

| Evaluation | Features | ROC-AUC |
|---|---|---:|
| Repeated mixed-site CV | Age + sex + motion/QC | 0.677 ± 0.058 |
| Repeated mixed-site CV | Functional connectivity + frozen BrainLM | 0.595 ± 0.031 |
| Nested leave-one-site-out | Age + sex + motion/QC | 0.686 |
| Nested leave-one-site-out | Frozen BrainLM | 0.512 |

Mixed-site CV runs five repeats of four subject-level folds (`±` is fold SD, not a confidence interval); LOSO is the macro average across evaluable held-out sites ([how to read these numbers](docs/LIMITATIONS.md#reading-the-headline-numbers)). Across the complementary study branches:

- **Structural MRI:** Under strict LOSO, the matched age + sex baseline scored above both pretrained `Swin-T` and the `ROI-guided CNN` ([results](docs/RESULTS.md)).
- **Prespecified 3-cohort fusion (`350`, `302`, and `375` subjects):** Adding structural MRI to confound + functional features shifted primary mixed-site CV AUC by **`−0.011`** (Nadeau–Bengio corrected 90% CI `−0.040` to `+0.017`; `±0.02` equivalence unestablished) and flipped pair-weighted LOSO sign across cohorts (`+0.028`, `−0.086`, `−0.043`; [statistical interpretation](docs/paper/STATISTICAL_INTERPRETATION.md)).
- **Deterministic feature-level replay (`66/66` units):** Refitting the fusion pipeline from frozen derivatives matched original predictions across all `45` CV folds and `21` LOSO site units (`17` model outputs per unit; max difference `0.0`; [replay record](docs/paper/FRESH_REPRODUCTION_STATUS.md)).

<details>
<summary>View leave-one-site-out forest plot across cohorts and held-out sites</summary>

![Leave-one-site-out fusion and confound-baseline forest plot across held-out ADHD-200 sites](figures/v2_F1_loso_forest.png)

</details>

<a name="five-minute-review"></a>

## 30-Second Quickstart

Runs on Python 3.10+ using the standard library only—no ADHD-200 raw downloads or GPU required:

```bash
git clone https://github.com/NingyuSUN/adhd-mri-fmri.git && cd adhd-mri-fmri
python tools/quickstart.py --output-dir artifacts/quickstart
python tools/quickstart.py --check
python tools/validate_public_artifacts.py
```

Expected stdout verification (`artifacts/quickstart/summary.md` renders the primary fusion QC cohort summary):

```text
{"models": 7, "schema_version": "quickstart.v1", "status": "pass"}
{"aggregate_tables": 14, "figure_pdf": 8, "figure_png": 9, "manifest_files": 64, "notebook_files": 0, "path_checked_files": 135, "status": "pass"}
```

<details>
<summary>Run the locked statistical &amp; headline-consistency pytest suite (Python 3.12)</summary>

```bash
python3.12 -m venv .venv && source .venv/bin/activate
python -m pip install -q -r reproduction/requirements-statistics.lock
python -m pytest reproduction/tests -q
```

```text
79 passed, 1 skipped
```

See [reproduction/README.md](reproduction/README.md) and [docs/REPRODUCIBILITY.md](docs/REPRODUCIBILITY.md) for feature-level replay instructions.

</details>

## How Confound-Aware Evaluation Works

| Stage | Protocol / Validator | Anti-Leakage &amp; Statistical Guarantee |
|---|---|---|
| **1. Subject &amp; Site Split Lock** | [`docs/METHODS.md`](docs/METHODS.md) · [`docs/DATA.md`](docs/DATA.md) | Participant is the atomic split unit—slices and fMRI windows never cross train/test folds or held-out ADHD-200 sites. |
| **2. Matched Confound Floor** | [`docs/CASE_STUDY.md`](docs/CASE_STUDY.md) · [`docs/RESULTS.md`](docs/RESULTS.md) | Every neural/connectivity model is benchmarked directly against age, sex, site, and motion/QC under identical splits, scrubbing, and fold-internal residualization. |
| **3. Prespecified Fusion Statistics** | [`docs/analysis_v2_protocol.md`](docs/analysis_v2_protocol.md) · [`docs/analysis_v2_deviations.md`](docs/analysis_v2_deviations.md) | Freezes symmetric primary contrasts, Nadeau–Bengio corrected intervals, and `±0.02` AUC equivalence tests prior to confirmatory evaluation (with post hoc NYU `67.07%` pair-weight audit). |
| **4. CI Table &amp; Manifest Gate** | [`tools/validate_public_artifacts.py`](tools/validate_public_artifacts.py) · [`reproduction/tests/test_headline_numbers.py`](reproduction/tests/test_headline_numbers.py) | Verifies headline numbers against [`docs/RESULTS.md`](docs/RESULTS.md), checks SHA-256 hashes of `64` package files (`14` aggregate tables, `9` PNG / `8` PDF figures), and blocks subject-level columns. |

## Documentation &amp; Artifacts

| Resource | Entry point |
|---|---|
| Evidence &amp; synthesis | [Project evidence](docs/PROJECT_EVIDENCE.md) · [Case study](docs/CASE_STUDY.md) · [Final report](docs/FINAL_REPORT.md) · [Model card](docs/MODEL_CARD.md) |
| Results &amp; confirmatory audit | [Model-by-model results](docs/RESULTS.md) · [v2 protocol](docs/analysis_v2_protocol.md) · [v2 results](docs/analysis_v2_results.md) · [Deviations](docs/analysis_v2_deviations.md) · [Statistical audit](docs/paper/STATISTICAL_INTERPRETATION.md) |
| Reproduction &amp; figure package | [66/66 replay status](docs/paper/FRESH_REPRODUCTION_STATUS.md) · [Reproduction guide](reproduction/README.md) · [Table &amp; figure index](results/tables_figures_20260914/index.html) · [Engineering guide](docs/ENGINEERING.md) |
| Scope, status &amp; citation | [Methodological limitations](docs/LIMITATIONS.md) · [Project status](docs/PROJECT_STATUS.md) · [Changelog](CHANGELOG.md) · [Documentation index](docs/README.md) · [Citation](CITATION.cff) |

## Scope &amp; License

Research use only: this is not a clinical ADHD diagnostic system, and the negative finding applies to the tested datasets, preprocessing pipelines, and model families ([limitations](docs/LIMITATIONS.md)). Code: [MIT](LICENSE). ADHD-200 data remain subject to their original usage terms.
