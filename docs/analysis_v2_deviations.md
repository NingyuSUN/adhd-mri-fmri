# Analysis v2 — deviations from the pre-registered protocol

> **Terminology note (added 2026-11-02).** "Pre-registered protocol" below means the internally frozen protocol in `docs/analysis_v2_protocol.md`; it was not registered externally, so the project now calls it prespecified. The "Gemini review" was an AI-assisted methods review. The deviation log itself is unchanged.

Protocol: `docs/analysis_v2_protocol.md` (finalized 2026-09-10 after Gemini review).
Run started 2026-09-10 ~11:45 JST on the training server. Deviations logged before results were
inspected (training still running, all `test.csv` withheld from summarisation).

## D1 — LOSO inner selection: single stratified holdout, not inner 3-fold
- **Protocol said:** §5B "inner selection on the 6 training sites: 3-fold, jointly
  stratified by site and label".
- **Implemented:** a single stratified 85/15 holdout of the 6 training sites
  (stratified by site×label, `random_state = 2026 + site_index`), used for C / α /
  MLP early-stopping; then predict the held-out site.
- **Reason:** it reuses the *identical, already-verified* fit + selection code path
  as framework 5A (`run_fold`), so the LOSO run introduces essentially no novel
  training code for an unattended multi-hour job. Gemini's review explicitly noted
  the inner scheme is "not load-bearing for the claim — the reviewer-relevant test
  is the outer held-out site", which a single inner holdout satisfies equally.
- **Impact:** C/α/epoch selection uses ~29–56 inner-validation subjects instead of
  a 3-fold average. Slightly noisier hyperparameter selection; the held-out site
  (the actual test) is untouched either way. If a reviewer requires inner 3-fold
  it is a bounded re-run of framework 5B only.
- Recorded in `protocol_v2.json` (`loso.inner` field) so the frozen spec matches
  what ran.

## D2 — verification is a consistency check, not independent re-preprocessing
- **Protocol said:** §10 "same as 20260909 … independent replay of all model
  outputs against saved predictions".
- **Implemented:** (a) per-fold `complete.json` already replays every saved model
  (LR `joblib` reload + MLP `torch.load`) against its own predictions inside
  `run_fold` with `assert_allclose`, and stores every file hash + `protocol_sha`;
  (b) `verify_v2.py` re-checks all `complete.json` hashes across cv+loso,
  re-derives `fold_metrics` / `site_metrics` from `predictions.csv` and checks they
  reproduce `summary.csv`, and re-runs `analyze_v2_stats.py` to confirm the
  decision is reproducible.
- **Not done:** re-running tangent/structural/covariate preprocessing from
  `covariances.npy` in a separate process (the 20260909 `verify_and_release`
  behaviour).
- **Reason:** v2's headline output is the *statistical* conclusion, computed from
  frozen prediction CSVs; the built-in per-fold replay already guards the model
  outputs, and the covariance input is byte-identical to the 20260909 round which
  passed full independent re-preprocessing verification.
- **Impact:** a same-source preprocessing bug shared with 20260909 would not be
  caught — but that round's independent verification did pass, and the
  preprocessing code hashes are frozen in `protocol_v2.json`.

## Fixed rather than deviated
- Covariance staging moved from `covariance_cache` into `prepare()` (atomic
  tmp+rename, single-process `--prepare-only` step) after a first launch attempt
  hit a read/write race between the parallel cv and loso processes. No effect on
  results — same covariance bytes as 20260909.

## Post-publication audit notes on frozen `reproduction/legacy/analyze_v2_stats.py`

Because `reproduction/legacy/analyze_v2_stats.py` is SHA-256 frozen in
`reproduction/legacy_manifest.json` as the historical script that ran on
2026-09-10, three implementation/protocol details identified in code audit are
recorded here (and addressed in `reproduction/statistics_audit.py` without
mutating the frozen legacy file):

1. **Row-order pairing in `loso_stats()` (`analyze_v2_stats.py:98-105`).**
   `loso_stats()` discards `subject_id` (`_`) when grouping `predictions.csv` by
   `(site, model)` and checks only `np.array_equal(yc, yr)`. On the frozen v2
   outputs all models were written in identical `subject_id` order per site, so
   empirical results were unaffected, but out-of-order CSV rows sharing `(site, y)`
   would be silently mis-paired. `reproduction/statistics_audit.py:paired_scores`
   enforces explicit `(site, subject_id)` alignment and uniqueness.
2. **Integer tie ranking in `boot_aucs()` (`analyze_v2_stats.py:39-53`).**
   Whereas `fast_auc()` (`line 35`) uses `scipy.stats.rankdata` (tie-averaging),
   vectorized `boot_aucs()` assigns strict integer ranks `1..n` via
   `np.argsort(..., kind='stable')`. Resampling subjects with replacement creates
   exact score ties whenever the same subject is drawn multiple times: same-class
   duplicate draws leave the positive rank sum unchanged, whereas cross-class
   exact score ties do not receive `0.5` credit. `reproduction/statistics_audit.py:auc`
   computes exact tie-averaged Mann-Whitney U AUC (`scipy.stats.rankdata`) across
   bootstrap sensitivity checks (`TableS8_LOSO_bootstrap_sensitivity.csv`).
3. **B2/B3/B4 decision-branch overlap and sign asymmetry (`analyze_v2_stats.py:163-172` vs `docs/analysis_v2_protocol.md` §7 & §14).**
   - In the original §7 table text, B4 wrote `−0.02 ≤ L ≤ +0.02 < U`, overlapping
     B2 (`L > 0 and U > +0.02`) on intervals with `0 < L ≤ +0.02 < U` (such as
     LOSO `primary` `[+0.009, +0.046]`). In `analyze_v2_stats.py:branch()`, B2 is
     checked before B4, so `0 < L ≤ +0.02 < U` maps to `B2_meaningful_increment`;
     §7's B4 clause has been clarified to `−0.02 ≤ L ≤ 0 and U > +0.02` so the
     four table branches are strictly disjoint and exhaustive.
   - §14 prose described B2 as lying *"entirely above +0.02"* (`L > +0.02`),
     whereas §7 and `branch()` trigger B2 whenever `L > 0 and U > +0.02` (treating
     any positive interval whose upper bound exceeds `+0.02` as a falsification
     trigger), while B3 (`U < −0.02`) requires the entire interval to lie below
     `−0.02` and routes strictly negative margin-straddling intervals
     (`L < −0.02 ≤ U < 0`) to `B4_inconclusive_underpowered`.
     `reproduction/statistics_audit.py:interval_evidence` separates sign support
     (`L > 0`) from materiality support (`L > +0.02`).
