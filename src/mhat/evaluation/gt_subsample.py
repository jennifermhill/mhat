"""Temporal subsampling of a ground truth: keep frames offset, offset + k, ...

Simulates a slower acquisition from a GT annotated at the full frame rate. A kept node
is linked to every kept node reached from it by following track edges forward until
the next kept frame; a path that overshoots that frame or ends before it gives no
link, so a track break anywhere inside the skipped span stays a break. Times are
renumbered to the index of the kept frame, node ids and seg labels are unchanged, and
the time axis scale is multiplied by k. The matching raw movie has to be subsampled
the same way (same k and offset); ``dataset_descriptors.compute_descriptors`` refuses
a raw whose frame count differs.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import geff
import networkx as nx
import zarr
from motile_toolbox.visualization.napari_utils import assign_tracklet_ids

from mhat.tracking.gt_subsets import source_axis_kwargs


def kept_frames(n_frames: int, stride: int, offset: int = 0) -> list[int]:
    if stride < 1 or not 0 <= offset < stride:
        raise ValueError(
            f"need stride >= 1 and 0 <= offset < stride, got {stride}, {offset}"
        )
    return list(range(offset, n_frames, stride))


def subsample_graph(graph: nx.DiGraph, frames) -> nx.DiGraph:
    """The track graph as it would be if only ``frames`` had been acquired."""
    frames = list(frames)
    new_t = {f: i for i, f in enumerate(frames)}
    t_of = {n: int(d["time"]) for n, d in graph.nodes(data=True)}
    out = nx.DiGraph()
    for n, d in graph.nodes(data=True):
        if t_of[n] in new_t:
            out.add_node(n, **{**d, "time": new_t[t_of[n]]})
    for u in out.nodes:
        i = new_t[t_of[u]]
        if i + 1 >= len(frames):
            continue
        target = frames[i + 1]
        stack = list(graph.successors(u))
        while stack:
            v = stack.pop()
            if t_of[v] == target:
                out.add_edge(u, v)
            elif t_of[v] < target:
                stack.extend(graph.successors(v))
    return out


def subsample_gt(
    gt_dir, out_dir, stride: int, offset: int = 0, overwrite: bool = False
) -> dict:
    """Write the kept frames' correct_tracks.zarr + correct_seg.zarr to ``out_dir``."""
    gt_dir, out_dir = Path(gt_dir), Path(out_dir)
    tracks_path = gt_dir / "correct_tracks.zarr"
    seg_path = gt_dir / "correct_seg.zarr"
    if out_dir.resolve() == gt_dir.resolve():
        raise ValueError(
            "out_dir must differ from gt_dir; the source GT is never modified"
        )
    out_tracks, out_seg_path = (
        out_dir / "correct_tracks.zarr",
        out_dir / "correct_seg.zarr",
    )
    if (out_tracks.exists() or out_seg_path.exists()) and not overwrite:
        raise FileExistsError(f"{out_dir} already holds a GT (pass overwrite=True)")

    graph, metadata = geff.read(tracks_path)
    seg = zarr.open(str(seg_path), mode="r")
    frames = kept_frames(seg.shape[0], stride, offset)
    sub = subsample_graph(graph, frames)
    sub, _, _ = assign_tracklet_ids(sub)

    axes = metadata.axes or []
    scale = [a.scale if a.scale is not None else 1.0 for a in axes]
    axis_kwargs = source_axis_kwargs(tracks_path, scale)
    axis_kwargs["axis_scales"][0] = axis_kwargs["axis_scales"][0] * stride

    out_dir.mkdir(parents=True, exist_ok=True)
    for p in (out_tracks, out_seg_path):
        if p.exists():
            shutil.rmtree(p)
    nx.set_node_attributes(sub, {n: int(n) for n in sub.nodes}, "seg_id")
    labels = {"type": "labels", "path": "../correct_seg.zarr", "node_prop": "seg_id"}
    metadata = geff.GeffMetadata(
        directed=True,
        related_objects=[labels],
        node_props_metadata={},
        edge_props_metadata={},
    )
    geff.write(sub, out_tracks, metadata=metadata, overwrite=True, **axis_kwargs)
    info = {
        "source": str(gt_dir),
        "stride": stride,
        "offset": offset,
        "frames": frames,
        "nodes": sub.number_of_nodes(),
        "edges": sub.number_of_edges(),
        "source_nodes": graph.number_of_nodes(),
        "source_edges": graph.number_of_edges(),
    }
    zarr.open(str(out_tracks), mode="a").attrs["subsample"] = info

    out_seg = zarr.open(
        str(out_seg_path),
        mode="w",
        shape=(len(frames), *seg.shape[1:]),
        chunks=(1, *seg.shape[1:]),
        dtype=seg.dtype,
    )
    for i, f in enumerate(frames):
        out_seg[i] = seg[f]
    (out_dir / "subsample.json").write_text(json.dumps(info, indent=2))
    return info
