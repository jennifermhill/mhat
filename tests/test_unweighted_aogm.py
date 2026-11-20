"""`collect_gt_amount.unweighted_aogm` sums the six AOGM counts with weight 1.

Worth a test because a bug here is SILENT: picking the wrong block, or dropping
a key, returns a smaller but perfectly plausible error count into a plotted
column. The expected values below are hand-summed, and two of them are real
numbers measured from runs on disk (see the AOGM note in CLAUDE.md).
"""

import importlib.util
import sys
from pathlib import Path

SCRIPT = (
    Path(__file__).resolve().parents[1] / "scripts/05_evaluation/collect_gt_amount.py"
)
# The script imports its sibling `collect_sweep` by bare name, the way it does
# when run as `python scripts/05_evaluation/collect_gt_amount.py`.
sys.path.insert(0, str(SCRIPT.parent))
spec = importlib.util.spec_from_file_location("collect_gt_amount", SCRIPT)
collect_gt_amount = importlib.util.module_from_spec(spec)
spec.loader.exec_module(collect_gt_amount)

unweighted_aogm = collect_gt_amount.unweighted_aogm


def _counts(ns=0, fn_n=0, fp_n=0, fp_e=0, fn_e=0, ws=0):
    return {
        "ns_nodes": ns,
        "fn_nodes": fn_n,
        "fp_nodes": fp_n,
        "fp_edges": fp_e,
        "fn_edges": fn_e,
        "ws_edges": ws,
    }


def test_f1aogm_block_is_summed_unweighted():
    # NC281-high-resT t10 `t10seg_ss06_k05/regsweep_r06`: CTC-weighted AOGM is
    # 11281.5, the unweighted sum is 843 + 145 + 371 + 1557 = 2916.
    block = _counts(fn_n=843, fp_n=145, fp_e=371, fn_e=1557)
    assert unweighted_aogm({"F1AOGMMetrics": dict(block, AOGM=11281.5)}) == 2916


def test_plain_aogm_block_is_summed():
    # primary_nk_cells `nknone/runs/drift_only_repro`, which is scored with the
    # unweighted metric already: 33 + 26283 + 4 + 276 = 26596.
    block = _counts(fn_n=33, fp_n=26283, fp_e=4, fn_e=276)
    assert unweighted_aogm({"AOGMMetrics": dict(block, AOGM=26596)}) == 26596


def test_ctc_block_is_the_fallback():
    assert unweighted_aogm({"CTCMetrics": _counts(ns=2, fn_n=10, fp_e=3)}) == 15


def test_f1aogm_wins_over_ctc_when_both_present():
    both = {
        "F1AOGMMetrics": _counts(fn_n=5),
        "CTCMetrics": _counts(fn_n=900),
    }
    assert unweighted_aogm(both) == 5


def test_missing_terms_are_skipped_not_treated_as_zero_block():
    # A block reporting only some terms still sums the ones it has.
    assert unweighted_aogm({"F1AOGMMetrics": {"fn_nodes": 7, "fn_edges": 2}}) == 9


def test_no_aogm_block_is_none_not_zero():
    # None keeps the column blank; 0 would claim an error-free solution.
    assert unweighted_aogm({"BasicMetrics": {"Node Recall": 0.9}}) is None
    assert unweighted_aogm({}) is None


def test_block_present_but_empty_is_none():
    assert unweighted_aogm({"F1AOGMMetrics": {}}) is None
