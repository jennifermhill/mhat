"""Combining two channel GTs: contested voxels, mapping, collisions.

A wrong decision here silently becomes part of a ground truth: a voxel handed to the
dimmer channel, a node dropped because its mask overlaps another channel's (on
NC281-high-resT every suspected duplicate was two cells), a node left without a mask
unreported, a node mapped to a label by id when the ids are not the labels, or a
collision missing from the curation output.
"""

import csv
import json

import geff
import networkx as nx
import numpy as np
import pytest
import zarr

from mhat.evaluation.gt_combine import combine_channel_gt

SEG_SHAPE = (2, 1, 10, 10)  # (t, z, y, x); the raws add a channel axis
BG = 200.0
AXES = {
    "axis_names": ["time", "z", "y", "x"],
    "axis_types": ["time", "space", "space", "space"],
    "axis_scales": [1.0, 1.0, 1.0, 1.0],
}


def centroid(seg_t, lab):
    return np.argwhere(seg_t == lab).mean(0)


def write_gt(gt_dir, seg, nodes, edges):
    """nodes: node id -> (t, label in seg)."""
    gt_dir.mkdir(parents=True)
    zarr.open(
        str(gt_dir / "correct_seg.zarr"),
        mode="w",
        shape=seg.shape,
        chunks=(1, *seg.shape[1:]),
        dtype=np.uint32,
    )[:] = seg
    g = nx.DiGraph()
    for n, (t, lab) in nodes.items():
        z, y, x = centroid(seg[t], lab)
        g.add_node(n, time=t, z=float(z), y=float(y), x=float(x))
    g.add_edges_from(edges)
    geff.write(g, gt_dir / "correct_tracks.zarr", **AXES)


def write_raw(path, img):
    zarr.open(
        str(path),
        mode="w",
        shape=img.shape,
        chunks=(1, *img.shape[1:]),
        dtype=np.float32,
    )[:] = img


def scene(tmp_path):
    """Frame 0: green g1 and red r1 share one column (red brighter there); green g2 and
    red r2 have identical masks (green brighter). Frame 1: all apart.

    The red seg labels (3, 4) differ from the red node ids (7, 5 at t0; 8, 9 at t1).
    """
    gs, rs = np.zeros(SEG_SHAPE, np.uint32), np.zeros(SEG_SHAPE, np.uint32)
    gs[0, 0, 1:5, 1:5] = 1
    gs[0, 0, 6:9, 1:4] = 2
    gs[1, 0, 1:5, 1:5] = 1
    gs[1, 0, 6:9, 1:4] = 2
    rs[0, 0, 1:5, 4:8] = 3
    rs[0, 0, 6:9, 1:4] = 4
    rs[1, 0, 1:5, 6:10] = 3
    rs[1, 0, 6:9, 6:9] = 4
    green = BG + 100.0 * (gs[:, None] != 0)
    red = BG + np.where(rs[:, None] == 3, 300.0, 0.0) + 100.0 * (rs[:, None] == 4)
    merged = green + 0.5 * red - 0.5 * BG
    write_gt(
        tmp_path / "green",
        gs,
        {1: (0, 1), 2: (1, 1), 3: (0, 2), 4: (1, 2)},
        [(1, 2), (3, 4)],
    )
    write_gt(
        tmp_path / "red",
        rs,
        {7: (0, 3), 8: (1, 3), 5: (0, 4), 9: (1, 4)},
        [(7, 8), (5, 9)],
    )
    for name, img in (("g.zarr", green), ("r.zarr", red), ("m.zarr", merged)):
        write_raw(tmp_path / name, img)
    return combine_channel_gt(
        tmp_path / "green",
        tmp_path / "red",
        tmp_path / "g.zarr",
        tmp_path / "r.zarr",
        tmp_path / "m.zarr",
        tmp_path / "out",
        echo=lambda s: None,
    )


def test_combined_gt(tmp_path):
    s = scene(tmp_path)
    assert s["merge_fit"]["red"] == pytest.approx(0.5)
    # New ids: green nodes 1..4 -> 1..4, red 5, 7, 8, 9 -> 5, 6, 7, 8. Nothing dropped,
    # not even the red node whose mask is identical to a green one.
    assert s["nodes_out"] == 8 and s["edges_out"] == 4
    assert s["mapping"]["red"]["label_differs_from_id"] == 4
    seg = zarr.open(str(tmp_path / "out" / "correct_seg.zarr"), mode="r")[:]
    assert seg[0, 0, 2, 4] == 6  # contested column: red contributes 150 vs green's 100
    assert seg[0, 0, 2, 2] == 1  # green's own voxels
    assert (seg[0, 0, 6:9, 1:4] == 3).all()  # identical masks: every voxel to green
    assert s["nodes_without_mask"] == [
        {"channel": "red", "source_node_id": 5, "id": 5, "t": 0}
    ]
    g, _ = geff.read(tmp_path / "out" / "correct_tracks.zarr")
    assert sorted(g.edges) == [(1, 2), (3, 4), (5, 8), (6, 7)]
    assert g.nodes[6]["channel"] == "red" and g.nodes[6]["source_node_id"] == 7
    # Green 1 lost column 4 to red: it moves to the centroid of columns 1-3 (x 2.0,
    # not its channel's 2.5). The emptied red node keeps its channel position.
    assert (g.nodes[1]["y"], g.nodes[1]["x"]) == (2.5, 2.0)
    assert (g.nodes[6]["y"], g.nodes[6]["x"]) == (2.5, 5.5)
    assert (g.nodes[5]["y"], g.nodes[5]["x"]) == (7.0, 2.0)


def test_collisions_for_curation(tmp_path):
    scene(tmp_path)
    coll = tmp_path / "out" / "collisions"
    g, _ = geff.read(coll / "collisions_tracks.zarr")
    roles = {n: g.nodes[n]["role"] for n in g.nodes}
    assert roles == {
        1: "collision",
        6: "collision",
        3: "collision",
        5: "collision",
        2: "context",
        7: "context",
        4: "context",
        8: "context",
    }
    assert g.nodes[5]["partner_id"] == 3 and g.nodes[5]["overlap_voxels"] == 9
    assert g.nodes[1]["partner_id"] == 6 and g.nodes[1]["overlap_voxels"] == 4
    assert sorted(g.edges) == [(1, 2), (3, 4), (5, 8), (6, 7)]
    red = zarr.open(str(coll / "collisions_seg_red.zarr"), mode="r")[:]
    green = zarr.open(str(coll / "collisions_seg_green.zarr"), mode="r")[:]
    assert (red[0, 0, 6:9, 1:4] == 5).all()  # the emptied node's own, unresolved mask
    assert (green[0, 0, 1:5, 1:5] == 1).all()  # contested column still green's here
    summary = json.loads((tmp_path / "out" / "combine_summary.json").read_text())
    assert len(summary["pairs"]) == 2
    # Only the pair whose red node lost its mask is worth review; green 1 keeps 75 %.
    with open(coll / "collision_review.csv") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 1
    assert rows[0]["reason"] == "red lost its whole mask; large overlap"
    assert (rows[0]["green_id"], rows[0]["red_id"]) == ("3", "5")
    assert (rows[0]["z_voxel"], rows[0]["y_px"], rows[0]["x_px"]) == ("0", "7", "2")
