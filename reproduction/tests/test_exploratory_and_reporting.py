"""Regression tests for exploratory reproduction scripts, protocol branch disjointness,
frozen legacy manifest integrity, and reporting/packaging helpers."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'reproduction'))
from integrity import verify_manifest  # noqa: E402


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def test_legacy_manifest_remains_intact():
    """Frozen legacy scripts (including analyze_v2_stats.py) must match legacy_manifest.json."""
    hashes = json.loads((ROOT / 'reproduction/legacy_manifest.json').read_text(encoding='utf-8'))
    assert 'analyze_v2_stats.py' in hashes
    assert verify_manifest(ROOT / 'reproduction/legacy', hashes) == len(hashes)


@pytest.mark.skipif(importlib.util.find_spec('torch') is None, reason='torch not installed in minimal statistics env')
def test_exploratory_scripts_import_and_resolve_paths(tmp_path):
    """Both exploratory biological-subset CV scripts must import cleanly and resolve atlas/workspace paths."""
    struct_mod = _load_module('struct_bio_cv', ROOT / 'reproduction/exploratory/structural_biological_subset_cv.py')
    a424_mod = _load_module('a424_bio_cv', ROOT / 'reproduction/exploratory/a424_biological_subset_cv.py')

    # Verify A424 biological subset index file resolves inside a424_atlas_reference/
    assert a424_mod.BIO_NODES_FILE.is_file()
    bio_idx = [int(x) for x in a424_mod.BIO_NODES_FILE.read_text(encoding='utf-8').split()]
    assert len(bio_idx) == 148 and max(bio_idx) < 424 and min(bio_idx) >= 0

    # Verify structural biological subset column selector selects 36 columns (2*13 cortical + 2*5 subcortical)
    cols = (
        [f'ctx-lh-{r}' for r in struct_mod.BIO_CORTICAL]
        + [f'ctx-rh-{r}' for r in struct_mod.BIO_CORTICAL]
        + [f'Left {r}' for r in struct_mod.BIO_SUBCORTICAL]
        + [f'Right {r}' for r in struct_mod.BIO_SUBCORTICAL]
        + ['Left Hippocampus', 'Right Amygdala']
    )
    idx, names = struct_mod.bio_columns(cols)
    assert len(idx) == 36 and len(names) == 36

    # Verify --workspace and --out CLI resolution
    ws = tmp_path / 'ws'
    s_args = struct_mod.parse_args(['--workspace', str(ws), '--out', str(tmp_path / 'out_s')])
    s_paths = struct_mod.resolve_paths(s_args.workspace, s_args.out)
    assert s_paths['qc'] == ws / 'runs/structural_qc_locked_20260909/qc_lock.json'
    assert s_paths['out'] == tmp_path / 'out_s'

    a_args = a424_mod.parse_args(['--workspace', str(ws), '--out', str(tmp_path / 'out_a')])
    a_paths = a424_mod.resolve_paths(a_args.workspace, a_args.out, a_args.bio_nodes_file)
    assert a_paths['cov0'] == ws / 'runs/structural_fusion_locked_20260909/covariances.npy'
    assert a_paths['bio_nodes'] == a424_mod.BIO_NODES_FILE
    assert a_paths['out'] == tmp_path / 'out_a'


def test_protocol_four_branches_are_disjoint_and_match_frozen_branch():
    """Verify the clarified §7 conditions form an exact partition of L <= U matching analyze_v2_stats.branch."""
    stats_mod = _load_module('analyze_v2_stats', ROOT / 'reproduction/legacy/analyze_v2_stats.py')
    m = 0.02
    grid = [-0.05, -0.025, -0.02, -0.01, 0.0, 0.01, 0.02, 0.025, 0.05]
    for lo in grid:
        for hi in grid:
            if lo > hi:
                continue
            b1 = (lo >= -m) and (hi <= m)
            b2 = (lo > 0.0) and (hi > m)
            b3 = hi < -m
            b4 = (
                (lo < -m <= hi <= m)
                or (-m <= lo <= 0.0 and hi > m)
                or (lo < -m and hi > m)
            )
            matched = [name for name, cond in [
                ('B1_bounded_null', b1),
                ('B2_meaningful_increment', b2),
                ('B3_meaningful_decrement', b3),
                ('B4_inconclusive_underpowered', b4),
            ] if cond]
            assert len(matched) == 1, f'Non-disjoint or non-exhaustive at [{lo}, {hi}]: {matched}'
            assert matched[0] == stats_mod.branch(lo, hi)


def test_reporting_helpers_guards_idempotency_and_redaction(tmp_path):
    org = _load_module('organize_tf', ROOT / 'reporting/organize_tables_figures_20260914.py')
    pkg = _load_module('package_tf', ROOT / 'reporting/package_tables_figures_20260914.py')
    bld = _load_module('build_pt', ROOT / 'reporting/build_participant_tables_20260914.py')

    # n_observed == 0 and n_observed == 1 (missing sample SD) guards
    assert org.format_summary_row({'n_observed': '0', 'mean': '', 'sd': '', 'n_missing': '6'}, mode='mean') == 'NA'
    assert org.format_summary_row({'n_observed': '1', 'mean': '12.345', 'sd': '', 'n_missing': '0'}, mode='mean', dec=2) == '12.35 (NA); missing 0'
    assert org.format_summary_row({'n_observed': '3', 'mean': '10.0', 'sd': '2.5', 'n_missing': '1'}, mode='mean', dec=1) == '10.0 (2.5); missing 1'

    # resolve_repo_root works both from reporting/ and when copied into results/tables_figures_20260914/scripts/
    assert org.resolve_repo_root(ROOT / 'reporting/organize_tables_figures_20260914.py') == ROOT
    assert pkg.resolve_repo_root(ROOT / 'results/tables_figures_20260914/scripts/package_tables_figures_20260914.py') == ROOT

    # Default output zip lives inside <repo>/artifacts/
    out_zip = pkg.default_output_zip(ROOT)
    assert out_zip.is_relative_to(ROOT / 'artifacts')

    # Idempotent README section append
    initial = '# Title\n\nIntro paragraph.\n'
    once = pkg.upsert_files_and_reproduction_section(initial)
    twice = pkg.upsert_files_and_reproduction_section(once)
    assert once == twice
    assert twice.count('## Files and reproduction') == 1

    # Redacted source_root in participant_aggregation_manifest.json payload
    manifest = bld.build_manifest_payload({'cohort.csv': 'abc'}, {'parent_n': 378}, {'out.csv': 'def'})
    assert manifest['source_root'] == 'private analysis workspace (path redacted for publication)'
    assert str(tmp_path) not in json.dumps(manifest)
