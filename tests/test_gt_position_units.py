"""The ground truth's positions must fit the movie the prediction was made on.

``evaluate_tracking`` matches positions as stored, so the invariant it has to
protect is that both graphs are in the same units on the same movie. It used to
check that instead by requiring the two stores to DECLARE the same voxel size,
which is a different claim and wrong in both directions: a ground truth
annotated on a coarser z grid of the same sample declares another scale while
its positions are the same world micrometers (NC281-high-resT's ``_highz``
runs), and a ground truth storing voxel indices can declare whatever the
prediction declares and still be matched in the wrong units.

A wrong-units match fails silently: every GT node simply goes unmatched or
matches the nearest wrong object, and the run reports plausible, bad metrics.

The movie below is the real `01_train_t10_highz` geometry -- 80 slices of
0.7 um, 512 px of 0.457755 um -- so both scenarios are the ones actually on
disk.
"""

import geff
import networkx as nx
import numpy as np
import pytest
import zarr

from mhat.evaluation.evaluate_tracking import check_gt_positions_in_view

SHAPE = (3, 80, 512, 512)  # t, z, y, x
PRED_SCALE = [10.0, 0.7, 0.457755062038726, 0.457755062038726]
SPARSE_Z = 2.8  # what the annotation's own movie had: 20 slices of 2.8 um
# Two cells, in world micrometers on the movie above.
WORLD = [(5.5588, 10.0, 12.0), (53.2, 233.9, 233.9)]


def write_gt(path, positions, declared_z):
    graph = nx.DiGraph()
    for i, (z, y, x) in enumerate(positions):
        graph.add_node(i, time=float(i), z=float(z), y=float(y), x=float(x))
    graph.add_edge(0, 1)
    geff.write(
        graph,
        path,
        axis_names=["time", "z", "y", "x"],
        axis_types=["time", "space", "space", "space"],
        axis_scales=[1.0, declared_z, PRED_SCALE[2], PRED_SCALE[3]],
        overwrite=True,
    )
    return path


def write_pred(tmp_path, with_seg=True):
    run = tmp_path / "run"
    run.mkdir(exist_ok=True)
    if with_seg:
        zarr.open(
            str(run / "pred_seg.zarr"),
            mode="w",
            shape=SHAPE,
            chunks=(1, *SHAPE[1:]),
            dtype=np.uint32,
        )
    return run


def test_cross_grid_ground_truth_is_accepted(tmp_path):
    """The regression: a sparse-z annotation scored against a dense-z run.

    It declares z = 2.8 against the run's 0.7 and its positions are the same
    world micrometers. The old scale-equality check refused this outright.
    """
    gt = write_gt(tmp_path / "gt.zarr", WORLD, SPARSE_Z)
    check_gt_positions_in_view(gt, write_pred(tmp_path), PRED_SCALE)


def test_voxel_positions_are_refused(tmp_path):
    """Voxel indices overshoot a movie whose voxels are under one world unit.

    Here all three are (0.7, 0.4578, 0.4578 um), so index 511 lands at 511
    against a 234 um field of view and index 76 at 76 against 56 um. An axis
    coarser than one world unit would not overshoot -- see the limitation in
    ``check_gt_positions_in_view``'s docstring.
    """
    voxels = [
        tuple(w / s for w, s in zip(pos, PRED_SCALE[1:], strict=True)) for pos in WORLD
    ]
    gt = write_gt(tmp_path / "gt.zarr", voxels, PRED_SCALE[1])
    with pytest.raises(ValueError, match="do not fit the movie") as exc:
        check_gt_positions_in_view(gt, write_pred(tmp_path), PRED_SCALE)
    message = str(exc.value)
    assert "y: ground truth" in message
    assert message.count("<-- outside") == 3  # every axis, and each one named


def test_slack_allows_an_annotation_just_outside(tmp_path):
    """primary_nk_cells really does have a node at z = -0.35 um."""
    gt = write_gt(tmp_path / "gt.zarr", [(-0.35, 10.0, 12.0), *WORLD[1:]], 0.7)
    check_gt_positions_in_view(gt, write_pred(tmp_path), PRED_SCALE)


def test_skipped_without_a_segmentation_to_measure(tmp_path):
    gt = write_gt(tmp_path / "gt.zarr", WORLD, SPARSE_Z)
    check_gt_positions_in_view(gt, write_pred(tmp_path, with_seg=False), PRED_SCALE)


def test_skipped_when_the_store_records_no_position_range(tmp_path):
    """Older stores carry axes without min/max; they must not fail the eval."""
    gt = write_gt(tmp_path / "gt.zarr", WORLD, SPARSE_Z)
    attrs = zarr.open(str(gt), mode="a").attrs
    geff_attrs = dict(attrs["geff"])
    geff_attrs["axes"] = [
        {**axis, "min": None, "max": None} for axis in geff_attrs["axes"]
    ]
    attrs["geff"] = geff_attrs
    check_gt_positions_in_view(gt, write_pred(tmp_path), PRED_SCALE)
