"""Seg detectability must score the pool the tracker builds, by the eval's rule.

Its recall is read as "the node recall a tracking of this segmentation could
reach under the dataset's eval". Both halves of that can go wrong silently,
returning a plausible recall for a different pool or a different criterion:

* the gated pool must be exactly ``nodes_from_fragments``' node set, including
  the inclusive ``max_cost`` bound and the pre-merge of merges below
  ``min_cost``, and its centroids must be the tracker's (world units);
* each matcher's threshold must sit on the same side as traccuracy's
  (``> 0.5`` IoGT, ``>=`` IoU, ``<=`` point distance), with point distances
  taken in world units rather than voxels.
"""

import numpy as np
import pytest

from mhat.evaluation.seg_detectability import candidate_pool, frame_detectability
from mhat.tracking.create_multihypo_graph import nodes_from_fragments

SCALE = (2.0, 0.5)  # anisotropic, so a voxel/world slip moves every centroid


def _frame_and_merges():
    frame = np.zeros((8, 8), dtype=np.int64)
    frame[0, 0:3] = 1  # 3 voxels
    frame[1, 0:3] = 2  # 3
    frame[3, 0:4] = 3  # 4
    frame[5, 0:5] = 4  # 5
    frame[7, 6:8] = 5  # 2: below size_threshold
    merges = np.array(
        [
            [1, 2, 6, 0.05, 0],  # below min_cost: pre-merged, 1 and 2 never candidates
            [6, 3, 7, 0.30, 0],  # in the window
            [4, 5, 8, 0.50, 0],  # exactly max_cost: inclusive
            [7, 8, 9, 0.80, 0],  # above max_cost
        ]
    )
    return frame, merges


def test_gated_pool_and_centroids_match_nodes_from_fragments():
    frame, merges = _frame_and_merges()
    graph, _ = nodes_from_fragments(
        frame,
        merges,
        min_cost=0.1,
        max_cost=0.5,
        raw_img=np.zeros(frame.shape),
        size_threshold=3,
        timepoint=0,
        scale=[1.0, *SCALE],
    )
    size, coord, pools, _ = candidate_pool(frame, merges, 3, 0.1, 0.5)

    assert pools["gated"] == set(graph.nodes) == {3, 4, 6, 7, 8}
    for node, data in graph.nodes(data=True):
        ours = coord[node] / size[node] * np.asarray(SCALE)
        assert np.allclose(ours, data["centroid"]), node


def _one_voxel_point_scores(gt_nodes, threshold):
    frame = np.zeros((5, 5), dtype=np.int64)
    frame[2, 3] = 1  # world centroid (2 * 2.0, 3 * 0.5) = (4.0, 1.5)
    return frame_detectability(
        gt_nodes,
        None,
        frame,
        [],
        0,
        0.0,
        1.0,
        SCALE,
        {"matcher": "point", "point_threshold": threshold},
    )


def test_point_distance_is_inclusive_and_in_world_units():
    scores = _one_voxel_point_scores({10: (4.0, 2.5), 11: (4.0, 2.51)}, 1.0)
    assert scores[10]["detected"]["gated"]  # exactly 1.0 away
    assert scores[10]["offset"] == pytest.approx(1.0)
    assert not scores[11]["detected"]["gated"]  # 1.01 away


def test_point_does_not_match_in_voxel_units():
    # (2, 3) is the candidate's voxel centroid; in world units it is ~2.5 away.
    scores = _one_voxel_point_scores({10: (2.0, 3.0)}, 1.0)
    assert not scores[10]["detected"]["gated"]


@pytest.mark.parametrize(
    "settings, detected",
    [
        ({"matcher": "ctc"}, True),  # IoGT 3/4 > 0.5
        ({"matcher": "iou", "iou_threshold": 0.6}, False),  # IoU 3/6 = 0.5
        ({"matcher": "iou", "iou_threshold": 0.5}, True),  # >= is inclusive
    ],
)
def test_mask_matcher_thresholds(settings, detected):
    gt = np.zeros((4, 4), dtype=np.int64)
    gt[0, 0:4] = 7  # GT node 7: 4 voxels
    frag = np.zeros((4, 4), dtype=np.int64)
    frag[0, 0:3] = 1
    frag[1, 0:2] = 1  # covers 3 of 7, size 5
    scores = frame_detectability(
        {7: (0.0, 0.0)},
        gt,
        frag,
        [],
        0,
        0.0,
        1.0,
        SCALE,
        settings,
    )
    assert scores[7]["detected"]["gated"] is detected
