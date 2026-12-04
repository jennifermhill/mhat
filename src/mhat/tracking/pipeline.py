"""Shared multi-hypothesis candidate graph construction.

Used by both run_tracking.py and the SSVM fit/inspect scripts so they all
build the candidate graph the same way. Everything here is rank-agnostic: the
data's dimensionality is read off the fragments array (``ndim = fragments.ndim
- 1``) and never assumed, so the same code serves 2D+time and 3D+time movies.
"""

from __future__ import annotations

from pathlib import Path

import geff
import motile
import networkx as nx
import numpy as np
import zarr
from funtracks.import_export import import_from_geff
from motile_toolbox.visualization.napari_utils import assign_tracklet_ids

from mhat.dataset import Dataset, require_complete, require_dir
from mhat.evaluation.evaluate_tracking import (
    read_name_map_and_scale,
    remap_seg_to_track_ids,
)
from mhat.opticalflow.utils import confidence_score, open_flow_raw
from mhat.tracking import create_multihypo_graph, utils
from mhat.utils import get_axes_metadata, seg_chunks


def resolve_inputs(config):
    """The input locations a fit or solve config names, checked to exist and
    to have finished.

    Raw, segmentation and flow come from the output directory exactly as for
    ``run_tracking.py`` (``Dataset.flow_dirs`` holds the rank-dependent flow
    policy); the ground truth is given explicitly (``gt_tracks``, ``gt_seg``),
    e.g. the full GT or a subset under ``<output_dir>/gt/subsets/``. Like
    ``run_tracking.py``, a seg or flow run marked ``completed = false`` is
    refused: a killed job leaves partial outputs, and unwritten flow frames
    read as zero flow.

    Returns:
        (ds, raw_dir, seg_dir, flow_dirs, gt_tracks, gt_seg); the GT paths are
        None when the config gives none (a solve needs no GT).

    Raises:
        ValueError: If the config still uses ``gt_data_dir`` (or other keys of
            the old results layout).
        RuntimeError: If the seg run or a flow run did not finish.
    """
    if "gt_data_dir" in config:
        raise ValueError(
            "gt_data_dir is gone: set gt_tracks and gt_seg to the GT stores "
            "(e.g. <output_dir>/gt/ctc/correct_tracks.zarr and correct_seg.zarr)."
        )
    ds = Dataset.from_config(config)
    raw_dir = ds.require_raw_path()
    seg_dir = require_dir(
        ds.seg_dir(config["seg_result"]), "Segmentation data directory"
    )
    flow_dirs = ds.flow_dirs(config.get("flow_result"), config["seg_result"])
    require_complete(seg_dir, "Segmentation run")
    for kind, flow_dir in flow_dirs.items():
        if flow_dir is not None:
            require_complete(flow_dir, f"{kind.upper()} optical flow run")
    gt_tracks = Path(config["gt_tracks"]) if config.get("gt_tracks") else None
    gt_seg = Path(config["gt_seg"]) if config.get("gt_seg") else None
    return ds, raw_dir, seg_dir, flow_dirs, gt_tracks, gt_seg


def build_track_graph(config, raw_dir: Path, seg_dir: Path, flow_dirs: dict):
    """Load arrays, run multi-hypo construction, attach attributes.

    Raw, fragments and flow are all read one timepoint at a time, so the
    movie is never held in memory while the graph is built.

    Returns:
        (track_graph, fragments, merge_history, exclusion_sets, scale, axes)
    """
    raw_zarr_path = raw_dir
    seg_zarr_path = seg_dir / "data.zarr"
    flow_2d_zarr_path = (
        flow_dirs["2d"] / "flow.zarr" if flow_dirs["2d"] is not None else None
    )
    flow_3d_zarr_path = (
        flow_dirs["3d"] / "flow.zarr" if flow_dirs["3d"] is not None else None
    )
    merge_history_csv_path = seg_dir / "merge_history.csv"

    raw_zarr = zarr.open(raw_zarr_path)
    seg_zarr_root = zarr.open(seg_zarr_path)
    fragments = seg_zarr_root["fragments"]

    if flow_2d_zarr_path is not None:
        flow_2d_zarr = open_flow_raw(zarr.open(flow_2d_zarr_path))
    else:
        flow_2d_zarr = None
    if flow_3d_zarr_path is not None:
        flow_3d_root = zarr.open(flow_3d_zarr_path)
        flow_3d_zarr = open_flow_raw(flow_3d_root)  # (vz, vy, vx)
        if "confidence" in flow_3d_root:
            confidence_3d_zarr = flow_3d_root["confidence"]
        else:
            confidence_3d_zarr = None
    else:
        flow_3d_zarr = None
        confidence_3d_zarr = None

    def load_timepoint(zarr_arr, timepoint, channel=None, pad_last=False):
        """Load a single timepoint from a zarr.

        Flow zarrs are one frame shorter than the movie (the last frame has no
        successor), so with ``pad_last`` that one missing frame comes back as
        zeros. Anything else past the end raises: a raw movie shorter than the
        segmentation would otherwise read as all-zero intensity without a word.
        Passing a channel selects it while reading, so the other channels are
        never fetched.
        """
        if zarr_arr is None:
            return None
        if timepoint >= zarr_arr.shape[0]:
            if not (pad_last and timepoint == zarr_arr.shape[0]):
                raise ValueError(
                    f"Timepoint {timepoint} was requested, but this array has "
                    f"only {zarr_arr.shape[0]} frames (shape {zarr_arr.shape})."
                    + (
                        " Only the one trailing frame of a flow store may be missing."
                        if pad_last
                        else ""
                    )
                )
            frame_shape = zarr_arr.shape[1:] if channel is None else zarr_arr.shape[2:]
            return np.zeros(frame_shape, dtype=zarr_arr.dtype)
        return zarr_arr[timepoint] if channel is None else zarr_arr[timepoint, channel]

    # Keep the zarr handles around so downstream is-not-None checks still work.
    flow_2d = flow_2d_zarr
    flow_3d = flow_3d_zarr

    axes = get_axes_metadata(seg_zarr_root["fragments"])
    scale = [axis["scale"] for axis in axes]
    img_shape = fragments.shape
    # One source of truth for the rank: the fragments array itself, which the
    # axes metadata always agrees with. Everything downstream (positions, geff
    # axis names, the flow gating) follows from it rather than assuming 3D.
    ndim = fragments.ndim - 1
    assert len(axes) == ndim + 1, (
        f"{seg_zarr_path}/fragments is {fragments.ndim}D but its axes metadata "
        f"names {len(axes)} axes: {[a['name'] for a in axes]}"
    )
    assert ndim == 2 or flow_2d is None or flow_3d is not None, (
        "3D data with a 2D flow but no 3D flow: nothing can estimate axial motion"
    )

    merge_history = create_multihypo_graph.load_merge_history(merge_history_csv_path)
    # A cellpose / skip-merges segmentation has no merge hierarchy. Mirror
    # run_tracking.py: build nodes straight from the segmentation and skip
    # normalize/renumber (normalize_costs would call np.min on an empty array).
    no_merges = len(merge_history) == 0
    if no_merges:
        print("No merge history found. Building candidate graph in no-merge mode.")
    else:
        # renumber_merge_history needs the largest fragment id up front; take it
        # one frame at a time rather than materializing the whole array. Only
        # this path needs it, so no-merge mode skips the read entirely.
        max_node_id = max(int(fragments[t].max()) for t in range(img_shape[0]))
        merge_history = create_multihypo_graph.normalize_costs(merge_history)
        merge_history = create_multihypo_graph.renumber_merge_history(
            merge_history, max_node_id
        )

    if "z_flow_conf_threshold" in config:
        raise ValueError(
            "z_flow_conf_threshold is gone: it gated on |confidence| above a "
            "raw value, which kept the least confident voxels. Use "
            "z_flow_min_confidence, a score in [0, 1] (0.9 keeps about the most "
            "confident 10% of each timepoint's voxels); the old values do not "
            "carry over."
        )
    z_flow_min_confidence = config.get("z_flow_min_confidence", None)
    z_flow_min_pass_pixels = config.get("z_flow_min_pass_pixels", 10)
    if ndim == 2 and z_flow_min_confidence is not None:
        print(
            "Warning: z_flow_min_confidence / z_flow_min_pass_pixels filter the "
            "axial flow component, which 2D data does not have. Ignoring them."
        )
        z_flow_min_confidence = None
    if confidence_3d_zarr is None and z_flow_min_confidence is not None:
        print(
            "Warning: z_flow_min_confidence is set, but the 3D flow store has no "
            "'confidence' array to filter on. Z flow will not be filtered."
        )
        z_flow_min_confidence = None

    all_cand_graph = None
    all_exclusion_sets: list = []
    for t in range(img_shape[0]):
        # Lazy-load raw, fragment and flow data for this timepoint
        raw_tp = load_timepoint(raw_zarr, t, channel=0)
        frag_tp = load_timepoint(fragments, t)
        flow_2d_tp = load_timepoint(flow_2d_zarr, t, pad_last=True)
        flow_3d_tp = load_timepoint(flow_3d_zarr, t, pad_last=True)
        conf_3d_tp = load_timepoint(confidence_3d_zarr, t, pad_last=True)
        if conf_3d_tp is not None:
            # Same ranking as run_tracking.py: among the fragment voxels by default.
            within = config.get("z_flow_conf_within_fragments", True)
            conf_3d_tp = confidence_score(
                conf_3d_tp, mask=(frag_tp > 0) if within else None
            )
        if no_merges:
            cand_graph = utils.nodes_from_segmentation(
                frag_tp,
                raw_img=raw_tp,
                flow_3d=flow_3d_tp,
                flow_2d=flow_2d_tp,
                confidence_3d=conf_3d_tp,
                z_flow_min_confidence=z_flow_min_confidence,
                z_flow_min_pass_pixels=z_flow_min_pass_pixels,
                size_threshold=config["size_threshold"],
                tp=t,
                scale=scale,
            )
            for node in cand_graph.nodes():
                cand_graph.nodes[node]["num_leaves"] = 1
            exclusion_sets = []
        else:
            cand_graph, exclusion_sets = create_multihypo_graph.nodes_from_fragments(
                frag_tp,
                merge_history[merge_history[:, 4] == t],
                min_cost=config.get(
                    "min_merge_cost", config.get("min_merge_score", 0.0)
                ),
                max_cost=config.get(
                    "max_merge_cost", config.get("max_merge_score", 1.0)
                ),
                raw_img=raw_tp,
                flow_2d=flow_2d_tp,
                flow_3d=flow_3d_tp,
                confidence_3d=conf_3d_tp,
                z_flow_min_confidence=z_flow_min_confidence,
                z_flow_min_pass_pixels=z_flow_min_pass_pixels,
                size_threshold=config["size_threshold"],
                # A frame with no merges cannot read its timepoint off the (empty)
                # merge-history slice, so say which frame this is.
                timepoint=t,
                scale=scale,
            )
        if all_cand_graph is None:
            all_cand_graph = cand_graph
            all_exclusion_sets = exclusion_sets
        else:
            all_cand_graph = nx.compose(all_cand_graph, cand_graph)
            all_exclusion_sets.extend(exclusion_sets)

    utils.add_cand_edges(
        all_cand_graph, config["max_edge_distance"], max_children=config["max_children"]
    )
    all_cand_graph = utils.add_hyperedges(all_cand_graph, divisions=config["divisions"])
    utils.add_appear_ignore_attr(all_cand_graph)
    utils.add_disappear_ignore_attr(all_cand_graph, img_shape[0])
    track_graph = motile.TrackGraph(all_cand_graph, frame_attribute="time")

    # Either flow is enough to predict motion. On 3D data the assert above
    # guarantees a 3D flow whenever there is any flow; on 2D data the 2D flow
    # is the only flow there is.
    if flow_3d is not None or flow_2d is not None:
        utils.add_flow_dist_attr(track_graph)
    elif "drift_distance" in config:
        utils.add_drift_dist_attr(track_graph, drift=config["drift_distance"])
    else:
        utils.add_drift_dist_attr(track_graph, drift=0)
    utils.add_area_diff_attr(track_graph)
    utils.add_intensity_diff_attr(track_graph)
    utils.add_division_attr(track_graph)

    return track_graph, fragments, merge_history, all_exclusion_sets, scale, axes


def load_gt(gt_tracks: Path, gt_seg: Path, scale):
    """Load a geff ground truth and its label volume, remapped to ``track_id``.

    ``scale`` is the *prediction's* scale (the one ``build_track_graph`` read off
    the segmentation), applied to the GT exactly as ``evaluate_tracking`` does,
    so the fit and the evaluation see the same GT coordinates. The name map is
    built from the GT store's own axes, so a 2D geff loads as 2D rather than
    silently skipping a ``z`` it does not have.

    Args:
        gt_tracks: The GT tracks (a geff).
        gt_seg: The GT segmentation, labeled by node id. Required: the fit matches
            candidates to GT cells by overlap.

    Returns:
        (gt_graph, gt_seg): the funtracks graph (``track_id`` renumbered by
        funtracks) and the GT segmentation relabeled to match it.
    """
    if gt_tracks is None or gt_seg is None:
        raise ValueError("Fitting needs gt_tracks and gt_seg in the config")
    gt_tracks_path = require_dir(Path(gt_tracks), "GT tracks")
    gt_seg_path = require_dir(Path(gt_seg), "GT segmentation")
    name_map, own_scale = read_name_map_and_scale(gt_tracks_path)
    assert len(own_scale) == len(scale), (
        f"{gt_tracks_path} has {len(own_scale)} axes but the prediction has "
        f"{len(scale)}: the ground truth and the data are not the same rank"
    )
    # Say so when the GT declares a different grid than the data. The fit itself
    # matches by mask overlap and never reads a GT position, so this is not
    # fatal the way it is in evaluate_tracking -- but GT positions do reach
    # geometry through gt_crops' "centroid" membership rule, which measures them
    # against a box in the prediction's frame. Not raising: the usual cause is a
    # GT that lost its declared scale on export while its positions stayed in
    # world units, and that GT fits correctly.
    if not np.allclose(own_scale[1:], scale[1:], rtol=1e-6, atol=0.0):
        print(
            f"WARNING: {gt_tracks_path} declares spatial scale "
            f"{[float(s) for s in own_scale[1:]]} but the data has "
            f"{[float(s) for s in scale[1:]]}. Positions are used as stored, so "
            f"check the ground truth's declaration before cropping it by "
            f"centroid; repair it in place, never by deleting the store."
        )
    # The label volume is loaded by remap_seg_to_track_ids rather than funtracks,
    # which would scale the time index by its axis scale (see evaluate_tracking).
    gt_tracks = import_from_geff(
        gt_tracks_path,
        node_name_map=name_map,
        segmentation_path=None,
        scale=list(scale),
    )
    gt_seg = remap_seg_to_track_ids(gt_tracks.graph, gt_seg_path)
    return gt_tracks.graph, gt_seg


def geff_axis_kwargs(axes) -> dict:
    """``axis_names`` / ``axis_types`` for ``geff.write`` from zarr axes metadata.

    Names come from the data rather than a 3D literal, so a 2D run writes
    ``["time", "y", "x"]`` and does not declare a z axis that no node property
    backs. On every 3D dataset in this repo the metadata already reads exactly
    time/z/y/x, so the output there is unchanged.
    """
    return {
        "axis_names": [axis["name"] for axis in axes],
        "axis_types": [
            axis.get("type", "time" if i == 0 else "space")
            for i, axis in enumerate(axes)
        ],
    }


def write_tracking_outputs(
    solution_graph, fragments, merge_history, scale, axes, output_dir
):
    """Write ``pred_seg.zarr`` and ``pred_tracks.zarr`` the way run_tracking.py does.

    The segmentation is labeled by solution node id (the convention
    ``evaluate_tracking.remap_seg_to_track_ids`` relies on) and chunked one
    tile of one slice, whatever the rank. ``fragments`` may be a lazy zarr: it
    is read one frame at a time. Assigns tracklet ids on ``solution_graph``.
    """
    output_dir = Path(output_dir)
    frag_ids = set()
    for t in range(fragments.shape[0]):
        frag_ids.update(int(v) for v in np.unique(fragments[t]))
    frag_ids.discard(0)
    lookup = utils.get_solution_lookup(
        merge_history,
        solution_graph,
        frag_ids,
        max(frag_ids) if frag_ids else 0,
        fragments.dtype,
    )
    assign_tracklet_ids(solution_graph)

    output_seg_path = output_dir / "pred_seg.zarr"
    output_zarr_root = zarr.open(
        output_seg_path,
        mode="w",
        shape=fragments.shape,
        chunks=seg_chunks(fragments.shape[1:]),
        dtype=np.uint32,
    )
    output_zarr_root.attrs["axes"] = axes
    for t in range(fragments.shape[0]):
        output_zarr_root[t] = lookup[fragments[t]]

    metadata = geff.GeffMetadata(
        directed=True,
        related_objects=[
            {"type": "labels", "path": "../pred_seg.zarr", "label_prop": "label"}
        ],
        node_props_metadata={},
        edge_props_metadata={},
    )
    geff.write(
        solution_graph,
        output_dir / "pred_tracks.zarr",
        axis_scales=list(scale),
        metadata=metadata,
        overwrite=True,
        **geff_axis_kwargs(axes),
    )
