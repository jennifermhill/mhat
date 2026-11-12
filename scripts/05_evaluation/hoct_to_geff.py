"""Convert a HOCT ``tracks.geff`` export into the GEFF track format used by this
project, so HOCT results can be evaluated with the standard pipeline
(``evaluate_tracks.py``).

RUN IN THE ``hoct`` ENV
-----------------------
HOCT (via tracksdata) writes a **zarr v3** geff (``zarr.json``, sharded zstd
arrays). The pipeline is pinned to ``zarr<3`` and cannot open it, so this script
runs in an env with zarr 3 (``hoct``) and writes the output with
``zarr_format=2``, which the pipeline reads.

INPUT
-----
One node per detection, keyed by HOCT's node id (from 0), with ``t`` and
``z, y, x`` in **voxel** units (the store's axes carry no scale; HOCT's own scale
is in ``extra.tracksdata.scale``, and ``scaled_z/y/x`` are those voxels times it,
in float32). ``solution`` flags the selected nodes and edges -- the export may hold
the whole candidate graph, so only ``solution`` nodes and edges are kept.
``tracklet_id`` (from 1) splits tracks at divisions. Edges may skip frames
(``max_delta_t`` gap closing). Each node carries its object as ``mask`` (a boolean
crop) and ``bbox`` (``z0, y0, x0, z1, y1, x1``, voxels, end exclusive); the image
shape is ``extra.tracksdata.shape``. The intensity/shape properties are dropped.

COORDINATE CONVENTION
---------------------
The pipeline's ``pred_tracks.zarr`` / GT ``correct_tracks.zarr`` store positions
in WORLD units. Every spatial axis is multiplied by its scale read from an
existing pipeline GEFF store (the GT), as in ``ultrack_to_geff.py`` -- from the
float64 voxel positions, not HOCT's float32 ``scaled_*`` copies. A HOCT scale that
differs from the scale source is reported: positions are still converted
correctly through the voxel grid, but HOCT then ran its distance-based steps in
different units than the pipeline.

Node id = HOCT id + 1 (0 is segmentation background in this project), with the
original id kept as ``hoct_id``; ``track_id`` = ``tracklet_id``.

SEGMENTATION
------------
Unless ``--no-seg`` is given, the solution nodes' masks are pasted into
``pred_seg.zarr`` beside the tracks, a ``(t, z, y, x)`` uint32 array labeled by
node id (the pipeline's convention), so the CTC matcher can score the result.
Masks of different nodes should not overlap (HOCT's candidates come from one
label array); any overlap is reported, and the later node wins.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import geff
import networkx as nx
import numpy as np
import zarr


def read_axes(scale_source: Path) -> tuple[list[str], list[float]]:
    """Axis names and scales of an existing GEFF store (``time`` first)."""
    meta = geff.GeffMetadata.read(scale_source)
    names = [a.name for a in meta.axes]
    scale = [a.scale if a.scale is not None else 1.0 for a in meta.axes]
    print(f"Using axes {names} with scale {scale} from {scale_source}")
    return names, scale


def tracksdata_extra(meta) -> dict:
    """The ``extra.tracksdata`` metadata HOCT writes (scale, image shape, ...)."""
    extra = meta.extra or {}
    return extra.get("tracksdata", {}) if isinstance(extra, dict) else {}


def rasterize_masks(graph: nx.DiGraph, hoct: nx.DiGraph, shape) -> np.ndarray:
    """A ``(t, z, y, x)`` uint32 label array, each node's mask filled with its id."""
    seg = np.zeros(shape, dtype=np.uint32)
    n_overlap = 0
    for node, d in sorted(graph.nodes(data=True)):
        h = hoct.nodes[d["hoct_id"]]
        bbox = np.asarray(h["bbox"], dtype=int)
        mask = np.asarray(h["mask"], dtype=bool)
        lo, hi = bbox[:3], bbox[3:]
        if tuple(hi - lo) != mask.shape:
            raise ValueError(
                f"node {node}: bbox {bbox.tolist()} does not fit mask {mask.shape}"
            )
        crop = seg[d["time"], lo[0] : hi[0], lo[1] : hi[1], lo[2] : hi[2]]
        n_overlap += int(np.count_nonzero(crop[mask]))
        crop[mask] = node
    print(
        f"Rasterized {graph.number_of_nodes()} masks into {shape}: "
        f"{n_overlap} voxels overwritten by an overlapping mask"
    )
    return seg


def build_graph(hoct: nx.DiGraph, axis_names: list[str], scale: list[float]):
    """Solution subgraph in the pipeline's GEFF convention, world units."""
    world = dict(zip(axis_names[1:], scale[1:], strict=True))
    kept = [n for n, d in hoct.nodes(data=True) if d["solution"]]
    kept_set = set(kept)
    edges = [(u, v) for u, v, d in hoct.edges(data=True) if d["solution"]]
    dangling = [(u, v) for u, v in edges if u not in kept_set or v not in kept_set]
    if dangling:
        raise ValueError(
            f"{len(dangling)} solution edges have an endpoint outside the "
            f"solution nodes, e.g. {dangling[:3]}"
        )

    graph = nx.DiGraph()
    for n in sorted(kept):
        d = hoct.nodes[n]
        if int(d["tracklet_id"]) < 1:
            raise ValueError(f"node {n} has tracklet_id {d['tracklet_id']} < 1")
        graph.add_node(
            int(n) + 1,
            time=int(d["t"]),
            label=int(n) + 1,
            track_id=int(d["tracklet_id"]),
            hoct_id=int(n),
            **{axis: float(d[axis]) * world[axis] for axis in axis_names[1:]},
        )
    graph.add_edges_from((int(u) + 1, int(v) + 1) for u, v in edges)

    dts = np.array(
        [graph.nodes[v]["time"] - graph.nodes[u]["time"] for u, v in graph.edges]
    )
    if (dts <= 0).any():
        raise ValueError(f"{int((dts <= 0).sum())} edges do not go forward in time")
    n_div = sum(1 for n in graph if graph.out_degree(n) > 1)
    n_merge = sum(1 for n in graph if graph.in_degree(n) > 1)
    print(
        f"Kept {len(kept)}/{hoct.number_of_nodes()} nodes and {len(edges)}/"
        f"{hoct.number_of_edges()} edges (solution). Built graph: "
        f"{graph.number_of_nodes()} nodes, {graph.number_of_edges()} edges, "
        f"{len({d['track_id'] for _, d in graph.nodes(data=True)})} tracklets, "
        f"{n_div} divisions, {n_merge} merges, "
        f"{int((dts > 1).sum())} edges skipping frames (max dt {dts.max()})"
    )
    return graph


def hoct_to_geff(
    input_geff: str | Path,
    output_path: str | Path,
    scale_source: str | Path,
    write_seg: bool = True,
) -> None:
    hoct, meta = geff.read(input_geff, backend="networkx")
    print(
        f"Loaded {hoct.number_of_nodes()} nodes, {hoct.number_of_edges()} "
        f"edges from {input_geff}"
    )
    hoct_axes = [a.name for a in meta.axes]
    if hoct_axes != ["t", "z", "y", "x"]:
        raise ValueError(f"Expected HOCT axes t, z, y, x, got {hoct_axes}")

    axis_names, scale = read_axes(Path(scale_source))
    if axis_names != ["time", "z", "y", "x"]:
        raise ValueError(f"Unexpected axes {axis_names} in {scale_source}")
    own = tracksdata_extra(meta).get("scale")
    if own is None:
        print("WARNING: HOCT export records no scale; check it ran on this grid.")
    elif not np.allclose(own[1:], scale[1:]):
        # Spatial axes only: time is a frame index in both stores.
        print(f"WARNING: HOCT ran with scale {own}, the scale source has {scale}.")

    graph = build_graph(hoct, axis_names, scale)
    geff.write(
        graph,
        Path(output_path),
        axis_names=axis_names,
        axis_types=["time"] + ["space"] * (len(axis_names) - 1),
        axis_scales=scale,
        metadata=geff.GeffMetadata(
            directed=True, node_props_metadata={}, edge_props_metadata={}
        ),
        zarr_format=2,
        overwrite=True,
    )
    print(f"Wrote GEFF tracks to {output_path}")

    if not write_seg:
        return
    shape = tracksdata_extra(meta).get("shape")
    if shape is None or len(shape) != 4:
        raise ValueError(
            f"HOCT export records image shape {shape}, need (t, z, y, x) to write "
            f"the segmentation; rerun with --no-seg for points only."
        )
    seg = rasterize_masks(graph, hoct, tuple(shape))
    seg_path = Path(output_path).parent / "pred_seg.zarr"
    store = zarr.open_array(
        str(seg_path),
        mode="w",
        shape=seg.shape,
        dtype=seg.dtype,
        chunks=(1, 1, *seg.shape[2:]),  # as run_tracking's pred_seg.zarr
        zarr_format=2,
    )
    store[:] = seg
    store.attrs["axes"] = [
        {"name": name, "scale": s, "type": "time" if name == "time" else "space"}
        for name, s in zip(axis_names, scale, strict=True)
    ]
    print(f"Wrote segmentation to {seg_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Convert a HOCT tracks.geff (zarr v3) to the pipeline GEFF "
        "format (zarr v2). Run in the hoct env."
    )
    parser.add_argument("input_geff", help="HOCT tracks.geff")
    parser.add_argument(
        "output_geff",
        help="Output pred_tracks.zarr (GEFF store), e.g. beside tracks.geff in "
        "<D>/tracking/hoct/<run>/; evaluate with track_result = 'hoct/<run>'.",
    )
    parser.add_argument(
        "scale_source",
        help="Existing pipeline GEFF store to read the axes and scale from "
        "(GT correct_tracks.zarr, or any pred_tracks.zarr for the dataset).",
    )
    parser.add_argument(
        "--no-seg",
        action="store_true",
        help="Write the tracks only, no pred_seg.zarr (enough for the point matcher).",
    )
    args = parser.parse_args()
    hoct_to_geff(args.input_geff, args.output_geff, args.scale_source, not args.no_seg)
    print("Done!")


if __name__ == "__main__":
    main()
