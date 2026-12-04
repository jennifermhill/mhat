"""gt_drift must sample the flow on the FLOW grid's scale, not the GT's.

``compare_gt_drift`` turns each GT world position into a voxel index to look the
flow up. It used the scale declared by the GT geff, which is wrong whenever the
GT declares a scale its positions are not in -- the case the
removed ``allow_gt_scale_mismatch`` flag used to permit, and the one
``primary_nk_cells/01_cells`` was in until its metadata was corrected on disk
(2026-12-04): unit scale declared, micrometers stored.

It fails silently: the indices are clipped into range, so the report still
prints plausible flow magnitudes and residuals, computed at the wrong voxels.
On primary_nk_cells that clipped 935 of 1070 GT nodes onto the top z slice and
put y/x at roughly half position, which made a flow that genuinely reduces the
drift residual look like one that slightly increased it.

The scene below is built so the two readings are far apart and both are
hand-checkable: with the right scale the flow cancels the motion exactly
(residual 0), with the GT's declared scale it samples empty voxels (residual 1).
"""

import geff
import networkx as nx
import pytest
import zarr

from mhat.evaluation.gt_drift import compare_gt_drift

# Anisotropic on purpose: z and the in-plane axes must be wrong in opposite
# directions under the declared scale, so a test cannot pass by luck.
SCALE = (2.0, 0.5, 0.5)  # z, y, x micrometers per voxel
SHAPE = (2, 2, 4, 4)  # t, z, y, x
POS_A = (2.0, 1.5, 1.0)  # world um -> voxel (1, 3, 2) at SCALE
MOVE = (0.0, 1.0, 0.0)  # world um the cell actually moves


def write_flow(path):
    """A flow store that is zero everywhere except at POS_A's true voxel."""
    root = zarr.open(str(path / "flow.zarr"), mode="w")
    arr = root.create_dataset("flow_raw", shape=(*SHAPE, 3), dtype="f4")
    # Stored in voxels; MOVE is world, so divide by the axis scale.
    arr[0, 1, 3, 2] = [m / s for m, s in zip(MOVE, SCALE, strict=True)]
    arr.attrs["channel_order"] = ["z", "y", "x"]
    arr.attrs["axes"] = [
        {"name": "time", "type": "time", "scale": 1.0},
        *(
            {"name": n, "type": "space", "scale": s, "unit": "micrometer"}
            for n, s in zip("zyx", SCALE, strict=True)
        ),
    ]
    return path


def write_gt(path, declared_scale):
    graph = nx.DiGraph()
    graph.add_node(1, time=0.0, z=POS_A[0], y=POS_A[1], x=POS_A[2])
    graph.add_node(
        2, time=1.0, **{a: p + m for a, p, m in zip("zyx", POS_A, MOVE, strict=True)}
    )
    graph.add_edge(1, 2)
    geff.write(
        graph,
        path,
        axis_names=["time", "z", "y", "x"],
        axis_types=["time", "space", "space", "space"],
        axis_scales=[1.0, *declared_scale],
        overwrite=True,
    )
    return path


def run(tmp_path, declared_scale):
    gt = write_gt(tmp_path / "gt.zarr", declared_scale)
    flow = write_flow(tmp_path / "flow3d")
    return compare_gt_drift(
        gt, None, {"3d": flow, "2d": None}, output_dir=None, plots=False, echo=False
    )["variants"]


def test_raw_displacement_is_the_move_itself(tmp_path):
    """Sanity: the un-corrected row never depends on any scale."""
    assert run(tmp_path, SCALE)["none"]["mean"] == pytest.approx(1.0)


@pytest.mark.parametrize("declared", [SCALE, (1.0, 1.0, 1.0)], ids=["honest", "unit"])
def test_flow_is_sampled_on_the_flow_grid_whatever_the_gt_declares(tmp_path, declared):
    """The regression: a GT declaring unit scale must not move the lookup.

    Under the old code the `unit` case divided a 2.0 um z by 1.0, asked for
    slice 2 of a 2-slice array, got slice 1 after clipping, and read the zero
    flow there -- leaving the full 1.0 um of motion as residual.
    """
    farneback = run(tmp_path, declared)["farneback"]
    assert farneback["flow_mag_mean"] == pytest.approx(1.0)
    assert farneback["mean"] == pytest.approx(0.0, abs=1e-6)
