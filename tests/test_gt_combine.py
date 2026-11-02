"""Combining two channel GTs: duplicates, contested voxels, mapping, collisions.

A wrong decision here silently becomes part of a ground truth: a voxel handed to the
dimmer channel, a duplicate kept twice or the wrong copy dropped, a node mapped to a
label by id when the ids are not the labels, or a collision missing from the curation
output.
"""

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
    red r2 are one nucleus (identical masks, green brighter). Frame 1: all apart.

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
    # New ids: green nodes 1..4 -> 1..4, red 7, 8, 9 -> 5, 6, 7; dropped red 5 -> 8.
    assert s["dropped"] == [{"channel": "red", "source_node_id": 5, "id": 8}]
    assert s["nodes_out"] == 7 and s["edges_out"] == 3
    assert s["mapping"]["red"]["label_differs_from_id"] == 4
    seg = zarr.open(str(tmp_path / "out" / "correct_seg.zarr"), mode="r")[:]
    assert seg[0, 0, 2, 4] == 5  # contested column: red contributes 150 vs green's 100
    assert seg[0, 0, 2, 2] == 1  # green's own voxels
    assert (seg[0, 0, 6:9, 1:4] == 3).all()  # the duplicate keeps the green copy
    g, _ = geff.read(tmp_path / "out" / "correct_tracks.zarr")
    assert sorted(g.edges) == [(1, 2), (3, 4), (5, 6)]
    assert g.nodes[5]["channel"] == "red" and g.nodes[5]["source_node_id"] == 7


def test_collisions_for_curation(tmp_path):
    scene(tmp_path)
    coll = tmp_path / "out" / "collisions"
    g, _ = geff.read(coll / "collisions_tracks.zarr")
    roles = {n: g.nodes[n]["role"] for n in g.nodes}
    assert roles == {
        1: "collision",
        5: "collision",
        3: "collision",
        8: "collision",
        2: "context",
        6: "context",
        4: "context",
        7: "context",
    }
    assert not g.nodes[8]["kept"] and g.nodes[8]["collision"] == "duplicate"
    assert g.nodes[8]["partner_id"] == 3
    assert g.nodes[1]["collision"] == "contested" and g.nodes[1]["overlap_voxels"] == 4
    assert sorted(g.edges) == [(1, 2), (3, 4), (5, 6), (8, 7)]
    red = zarr.open(str(coll / "collisions_seg_red.zarr"), mode="r")[:]
    green = zarr.open(str(coll / "collisions_seg_green.zarr"), mode="r")[:]
    assert (red[0, 0, 6:9, 1:4] == 8).all()  # the dropped copy's own, unresolved mask
    assert (green[0, 0, 1:5, 1:5] == 1).all()  # contested column still green's here
    summary = json.loads((tmp_path / "out" / "combine_summary.json").read_text())
    assert sorted(p["kind"] for p in summary["pairs"]) == ["contested", "duplicate"]
