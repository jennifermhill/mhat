"""Over-merge must be counted in whole cells, not in GT-mask volumes.

Regression test for the 2026-11-13 fix. The threshold used to be a flat
``OVER_MERGE_RATIO = 20`` applied to ``candidate volume / GT mask volume``,
which only means "bigger than ~2 cells" when the GT mask happens to be ~1/10 of
a cell. That held for Fluo-N3DL-DRO (75-voxel marker, ~710-voxel nucleus) and
nowhere else: on Fluo-N3DL-TRIC the marker is 9 voxels inside a ~1300-voxel
nucleus, so a *correct* candidate scores ~140 and every node was counted as
over-merged.

That is the silent-wrong-answer case TESTING_POLICY.md asks for -- nothing
crashes, the column just reads a plausible 1.0 and `collect_seg_sweep.py` uses
it to break ties between segmentations.
"""

import numpy as np
import pytest

from mhat.evaluation.seg_detectability import DEFAULT_OVER_MERGE_RATIO, summarize

CELL = 1000.0


def frame(*volumes, mask_volume=9):
    """One frame of detected GT nodes, each with a tight candidate volume."""
    return [
        {
            node: {
                "detected": {"frag": True, "gated": True, "ungated": True},
                "size": mask_volume,
                "tight_node": node,
                "offset": 0.0,
                "tight_volume": volume,
                "tight_size_ratio": volume / mask_volume,
            }
            for node, volume in enumerate(volumes, start=1)
        }
    ]


def test_correct_candidates_are_not_over_merged_whatever_the_marker_size():
    # Three single cells and one blob of four. Only the blob is fused.
    per_frame = frame(900, 1000, 1100, 4000)
    summary = summarize(per_frame, cell_volume=CELL)
    assert summary["n_over_merged"] == 1
    assert summary["over_merge_rate"] == pytest.approx(0.25)
    # The same segmentation scored against a marker 100x smaller than the cell
    # must give the same answer -- that is the whole point of the fix.
    tiny = summarize(frame(900, 1000, 1100, 4000, mask_volume=9), cell_volume=CELL)
    big = summarize(frame(900, 1000, 1100, 4000, mask_volume=900), cell_volume=CELL)
    assert tiny["n_over_merged"] == big["n_over_merged"] == 1


def test_threshold_is_cells_times_ratio():
    # ratio 2.0 x 1000 voxels = 2000; strictly greater, as the old rule was.
    summary = summarize(frame(1999, 2000, 2001), cell_volume=CELL)
    assert summary["over_merge_volume"] == pytest.approx(2000.0)
    assert summary["n_over_merged"] == 1
    assert (
        summarize(frame(5000), cell_volume=CELL, over_merge_ratio=10.0)["n_over_merged"]
        == 0
    )


def test_without_a_cell_volume_it_is_not_measured_rather_than_zero():
    summary = summarize(frame(900, 4000))
    assert summary["n_over_merged"] is None
    assert summary["over_merge_rate"] is None
    assert "cell_volume" in summary["over_merge_unavailable"]
    # and the number a hand-drawn GT could be read off is still reported
    assert summary["gt_mask_volume_median"] == pytest.approx(9.0)


def test_point_matcher_entries_can_over_merge_now():
    """A point GT has no mask volume, but the candidate still has a volume."""
    per_frame = [
        {
            1: {
                "detected": {"frag": True, "gated": True, "ungated": True},
                "tight_node": 1,
                "offset": 0.0,
                "tight_volume": 5000,
                "tight_size_ratio": None,
            },
        }
    ]
    summary = summarize(per_frame, cell_volume=CELL)
    assert summary["n_over_merged"] == 1
    assert summary["size_ratio_median"] is None  # no mask to compare against


def test_default_ratio_is_two_cells():
    assert DEFAULT_OVER_MERGE_RATIO == 2.0
    assert summarize(frame(2500), cell_volume=CELL)["n_over_merged"] == 1


def test_nothing_detected_is_not_measured():
    summary = summarize([{}])
    assert summary["n_over_merged"] is None
    assert summary["over_merge_rate"] is None
    assert not np.isnan(summary["recall"]["gated"])
