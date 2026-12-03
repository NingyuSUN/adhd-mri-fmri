"""New, non-frozen script: compare a biologically-motivated A424 node subset
(fronto-striatal-thalamic circuit mapped via Glasser HCP-MMP lobe/module table,
148 of 424 nodes) against the full 424-node tangent-space functional connectivity,
under the SAME CV splits, SAME cohort, SAME tangent/ANOVA/LR/MLP design as
run_structural_fusion_locked.py's functional arm. CV only (no LOSO). Reuses the
already-frozen, hash-verified covariances.npy (no raw time-series recomputation).
Does not modify any frozen file; writes only to a new run directory.
"""
from pathlib import Path
import argparse
import json
import os
import sys
import time

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
LEGACY = HERE.parent / 'legacy'
VENDOR = LEGACY / 'vendor' / 'connectome0121'
for _p in (str(VENDOR), str(LEGACY), str(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import torch  # noqa: E402
from nilearn.connectome import sym_matrix_to_vec  # noqa: E402
from nilearn.connectome.connectivity_matrices import _geometric_mean  # noqa: E402
from refine_tangent_reference import transform  # noqa: E402
from run_connectome_representations import select_features  # noqa: E402
from run_functional_fusion import predict, save_json, train_neural  # noqa: E402, F401
from structural_biological_subset_cv import COHORT_NAME, PARENT, QC, fit_lr, fit_mlp  # noqa: E402
from threadpoolctl import threadpool_limits  # noqa: E402

BASE = Path(os.environ.get('ADHD_WORKSPACE', str(REPO_ROOT)))
COV0 = BASE / 'runs/structural_fusion_locked_20260909/covariances.npy'
COV0_META = BASE / 'runs/structural_fusion_locked_20260909/covariances.json'
COHORT378 = PARENT / 'cohort.csv'
BIO_NODES_FILE = HERE / 'a424_atlas_reference' / 'a424_biological_subset_node_indices.txt'
OUT = BASE / 'runs/a424_biological_subset_cv_20260918'


def resolve_paths(workspace: Path, out: Path | None = None, bio_nodes_file: Path | None = None) -> dict[str, Path]:
    ws = Path(workspace)
    parent = ws / 'runs/demographic_increment_20260908_locked_v2'
    return {
        'workspace': ws,
        'parent': parent,
        'cohort378': parent / 'cohort.csv',
        'qc': ws / 'runs/structural_qc_locked_20260909/qc_lock.json',
        'cov0': ws / 'runs/structural_fusion_locked_20260909/covariances.npy',
        'cov0_meta': ws / 'runs/structural_fusion_locked_20260909/covariances.json',
        'bio_nodes': Path(bio_nodes_file) if bio_nodes_file is not None else BIO_NODES_FILE,
        'out': Path(out) if out is not None else ws / 'runs/a424_biological_subset_cv_20260918',
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace', type=Path, default=BASE,
                        help='Analysis workspace root containing runs/ inputs')
    parser.add_argument('--out', type=Path, default=None,
                        help='Output directory (defaults to <workspace>/runs/a424_biological_subset_cv_20260918)')
    parser.add_argument('--bio-nodes-file', type=Path, default=BIO_NODES_FILE,
                        help='Path to 148-node A424 biological subset index file')
    return parser.parse_args(argv)


def tangent_scores(cov_arm, y, tr, va, te, fold, tag, folder):
    with __import__('warnings').catch_warnings(record=True):
        __import__('warnings').simplefilter('always')
        mean = _geometric_mean(cov_arm[tr], max_iter=100, tol=1e-8)
    _, logs = transform(cov_arm, mean)
    residual = float(np.linalg.norm(logs[tr].mean(axis=0)) / mean.size)
    raw = sym_matrix_to_vec(logs, discard_diagonal=True).astype(np.float32)
    tx, _, _ = select_features(raw, y, tr, k=min(1000, raw.shape[1]))
    p_lr = fit_lr(tx, y, tr, va, te)
    p_mlp = fit_mlp(tx, y, tr, va, te, fold, tag, folder)
    return p_lr, p_mlp, residual


def main(argv: list[str] | None = None):
    args = parse_args(argv)
    paths = resolve_paths(args.workspace, args.out, args.bio_nodes_file)
    torch.set_num_threads(4)
    out_dir = paths['out']
    out_dir.mkdir(parents=True, exist_ok=True)
    q = json.loads(paths['qc'].read_text())
    c0 = pd.read_csv(paths['cohort378'])
    sp_all = pd.read_csv(paths['parent'] / 'splits.csv')
    subj_ids = q['cohorts'][COHORT_NAME]
    c = c0[c0.subject_id.isin(subj_ids)].copy().reset_index(drop=True)
    sp = sp_all[sp_all.subject_id.isin(c.subject_id)].copy()
    assert len(c) == len(subj_ids)

    meta = json.loads(paths['cov0_meta'].read_text())
    assert meta['ids'] == c0.subject_id.tolist()
    cov0 = np.load(paths['cov0'], mmap_mode='r')
    ci = {s: i for i, s in enumerate(c0.subject_id)}
    cov_full = np.asarray(cov0[[ci[s] for s in c.subject_id]])
    assert cov_full.shape == (len(c), 424, 424)

    bio_idx = np.array([int(x) for x in paths['bio_nodes'].read_text().split()])
    assert len(bio_idx) == 148 and bio_idx.max() < 424
    cov_bio = cov_full[:, bio_idx][:, :, bio_idx]
    print('bio covariance shape', cov_bio.shape, flush=True)

    y_all = c.label.to_numpy(np.int64)
    lookup = {sid: i for i, sid in enumerate(c.subject_id)}
    rows = []
    t0 = time.time()
    from sklearn.metrics import roc_auc_score
    with threadpool_limits(limits=4):
        for r in range(1, 6):
            for f in range(1, 4):
                fold_dir = out_dir / f'repeat{r}_fold{f}'
                fold_dir.mkdir(exist_ok=True, parents=True)
                group = sp[sp.repeat.eq(r) & sp.fold.eq(f)]
                tr, va, te = [np.array([lookup[s] for s in group[group.role.eq(role)].subject_id])
                              for role in ['train', 'validation', 'test']]
                assert not (set(tr) & set(va) or set(tr) & set(te) or set(va) & set(te))
                y = y_all
                for tag, cov_arm in [('full424', cov_full), ('bio148', cov_bio)]:
                    p_lr, p_mlp, residual = tangent_scores(cov_arm, y, tr, va, te, f, f'{tag}_r{r}', fold_dir)
                    for model_name, p in [(f'tangent_lr_{tag}', p_lr), (f'tangent_mlp_{tag}', p_mlp)]:
                        auc = float(roc_auc_score(y[te], p))
                        rows.append(dict(repeat=r, fold=f, model=model_name, n_test=len(te), auc=auc, residual=residual))
                pd.DataFrame(rows).to_csv(out_dir / 'fold_metrics_partial.csv', index=False)
                print(f'repeat{r} fold{f} done at {time.time()-t0:.1f}s', flush=True)

    fm = pd.DataFrame(rows)
    fm.to_csv(out_dir / 'fold_metrics.csv', index=False)
    rm = fm.groupby(['repeat', 'model'])['auc'].mean().reset_index()
    rm.to_csv(out_dir / 'repeat_metrics.csv', index=False)
    summary = rm.groupby('model')['auc'].agg(['mean', 'min', 'max']).reset_index()
    summary.to_csv(out_dir / 'summary.csv', index=False)
    print(summary.to_string(index=False), flush=True)
    save_json(out_dir / 'status.json', dict(status='complete', cohort=COHORT_NAME, elapsed_seconds=time.time() - t0))


if __name__ == '__main__':
    main()
