import csv
import argparse
import importlib.metadata
from pathlib import Path

import motile
import numpy as np
import toml
import tifffile as tiff
import zarr
import geff
import networkx as nx

from mhat.dataset import (
    Dataset,
    mark_complete,
    record_resolved,
    require_complete,
    require_dir,
    start_run,
)
from mhat.opticalflow.utils import confidence_score, open_flow_raw
from mhat.tracking import create_multihypo_graph, solve_with_motile, utils
from mhat.tracking.config_schema import validate_tracking_config
from mhat.tracking.solve_with_motile import gurobi_license_status
from mhat.utils import (
    axes_mismatch,
    get_axes_metadata,
    get_experiment_metadata,
    seg_chunks,
)
from motile_toolbox.visualization.napari_utils import assign_tracklet_ids


def code_and_solver_versions() -> dict:
    """The git commit, ILP backend and library versions, for the run's record.

    Equal-cost ties break differently under Gurobi and SCIP, and the pinned
    libraries change costs and solutions, so a rerun that differs has to be
    comparable on these. Anything that cannot be determined is left out.
    """
    info = {}
    try:
        info.update(get_experiment_metadata())
    except Exception as exc:  # gitpython missing, or not a git checkout
        print(f"Code version not recorded: {exc}")
    uses_gurobi, _ = gurobi_license_status()
    info["ilp_solver"] = "gurobi" if uses_gurobi else "scip"
    for package in ("motile", "ilpy", "gurobipy", "funtracks", "geff", "zarr"):
        try:
            info[f"{package}_version"] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            pass
    return info


def run_tracking(config, raw_dir: Path, seg_dir: Path, flow_dirs: dict, output_dir: Path):

    raw_zarr_path = raw_dir
    seg_zarr_path = seg_dir / "data.zarr"
    flow_2d_zarr_path = flow_dirs["2d"] / "flow.zarr" if flow_dirs["2d"] is not None else None
    flow_3d_zarr_path = flow_dirs["3d"] / "flow.zarr" if flow_dirs["3d"] is not None else None
    output_seg_path = output_dir / "pred_seg.zarr"
    merge_history_csv_path = seg_dir / "merge_history.csv"
    normalized_merge_history_csv_path = output_dir / "normalized_merge_history.csv"
    output_filepath_geff = output_dir / "pred_tracks.zarr"

    start_run(output_dir, config)

    seg_group = "fragments"

    max_edge_distance = config["max_edge_distance"]
    max_timepoints = config.get("max_timepoints", None)

    # Raw, fragments and flow are all left as zarr arrays and read one timepoint
    # at a time; nothing here pulls a whole movie into memory.
    raw_zarr = zarr.open(raw_zarr_path)
    seg_zarr_root = zarr.open(seg_zarr_path)
    fragments = seg_zarr_root[seg_group]
    n_total_frames = fragments.shape[0]
    n_frames = (
        min(max_timepoints, n_total_frames) if max_timepoints is not None
        else n_total_frames
    )
    if n_frames < n_total_frames:
        print(f"Truncating to first {n_frames} timepoints (of {n_total_frames})")
    if flow_2d_zarr_path is not None:
        # Components come back in axis order, (vy, vx); legacy x-first stores
        # are reversed on read (see mhat.opticalflow.utils).
        flow_2d_zarr = open_flow_raw(zarr.open(flow_2d_zarr_path))
        flow_2d_shape = flow_2d_zarr.shape
    else:
        flow_2d_zarr = None
        flow_2d_shape = None
    if flow_3d_zarr_path is not None:
        flow_3d_zarr_root = zarr.open(flow_3d_zarr_path)
        flow_3d_zarr = open_flow_raw(flow_3d_zarr_root)  # (vz, vy, vx)
        flow_3d_shape = flow_3d_zarr.shape
        # Try to load the per-pixel confidence array from the same zarr (optional).
        if "confidence" in flow_3d_zarr_root:
            confidence_3d_zarr = flow_3d_zarr_root["confidence"]
        else:
            confidence_3d_zarr = None
    else:
        flow_3d_zarr = None
        flow_3d_shape = None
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

    # Create wrapper objects that support [timepoint] indexing for lazy loading
    # and is-not-None checks for downstream flow detection
    flow_2d = flow_2d_zarr  # None if no 2D flow
    flow_3d = flow_3d_zarr  # None if no 3D flow
    confidence_3d = confidence_3d_zarr  # None if no confidence

    # max_timepoints truncates the run to a prefix of the movie. img_shape is the
    # shape actually processed, so the timepoint loops and the output zarr all
    # follow from it (and n_frames feeds add_disappear_ignore_attr) rather than
    # from the zarr on disk.
    img_shape = (n_frames,) + tuple(fragments.shape[1:])
    raw_shape = (n_frames,) + raw_zarr.shape[2:]
    print(f"Raw image shape: {raw_shape}, segmentation shape: {img_shape}, flow_2d shape: {flow_2d_shape if flow_2d_zarr is not None else None}, flow_3d shape: {flow_3d_shape if flow_3d_zarr is not None else None}")
    axes = get_axes_metadata(seg_zarr_root[seg_group])
    # The fragments copied the raw movie's axes when they were made, and the
    # tracking output takes its scale (and so every world-unit cost) from that
    # copy alone. If the raw metadata was corrected since, the two disagree.
    # (A raw without axes metadata only has a default, which proves nothing.)
    diff = (
        axes_mismatch(axes, get_axes_metadata(raw_zarr))
        if raw_zarr.attrs.get("axes") is not None
        else None
    )
    if diff:
        raise ValueError(
            f"The segmentation {seg_zarr_path}/{seg_group} carries axes that "
            f"differ from the raw movie's current ones: {diff} (segmentation "
            f"vs raw). Tracking would use the segmentation's scale. Regenerate "
            f"the segmentation from the corrected raw, or restore the raw "
            f"metadata."
        )
    scale = [axis["scale"] for axis in axes]
    # One source of truth for the rank: the fragments array itself, which the
    # axes metadata above always agrees with. geff axis names, the flow gating
    # and every position attribute follow from it rather than assuming 3D.
    ndim = fragments.ndim - 1
    assert len(axes) == ndim + 1, (
        f"{seg_zarr_path}/{seg_group} is {fragments.ndim}D but its axes "
        f"metadata names {len(axes)} axes: {[a['name'] for a in axes]}"
    )
    # renumber_merge_history needs the largest fragment id up front; take it one
    # frame at a time rather than holding the whole array.
    max_node_id = max(int(fragments[t].max()) for t in range(n_frames))

    merge_history = create_multihypo_graph.load_merge_history(merge_history_csv_path)
    # Drop merges for timepoints that are not processed. max_node_id above only
    # covers the frames we keep, so leaving them in would let
    # renumber_merge_history hand out ids that collide with fragment ids from
    # the dropped frames and corrupt the merge chains.
    merge_history = merge_history[merge_history[:, 4] < n_frames]
    merge_history = create_multihypo_graph.normalize_costs(merge_history)
    merge_history = create_multihypo_graph.renumber_merge_history(
        merge_history, max_node_id
    )

    # Save the normalized and renumbered merge history
    fields = ["a", "b", "c", "cost", "timepoint"]

    with open(normalized_merge_history_csv_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(fields)
        for a, b, c, cost, timepoint in merge_history:
            writer.writerow([int(a), int(b), int(c), cost, int(timepoint)])

    z_flow_min_confidence = config.get("z_flow_min_confidence", None)
    z_flow_min_pass_pixels = config.get("z_flow_min_pass_pixels", 10)
    if ndim == 2 and z_flow_min_confidence is not None:
        print(
            "Warning: z_flow_min_confidence / z_flow_min_pass_pixels filter the "
            "axial flow component, which 2D data does not have. Ignoring them."
        )
        z_flow_min_confidence = None
    if confidence_3d is None and z_flow_min_confidence is not None:
        print(
            "Warning: z_flow_min_confidence is set, but the 3D flow store has no "
            "'confidence' array to filter on. Z flow will not be filtered."
        )
        z_flow_min_confidence = None
    if confidence_3d is not None and z_flow_min_confidence is not None:
        print(
            f"Confidence-based Z flow filtering enabled: min confidence={z_flow_min_confidence}, "
            f"min passing pixels={z_flow_min_pass_pixels}"
        )

    # Without flow, drift_distance is used; fail on a wrong length now, not
    # after every timepoint's graph has been built.
    if flow_2d is None and flow_3d is None and "drift_distance" in config:
        utils.resolve_drift(config["drift_distance"], ndim)

    # What this run actually used, as opposed to what the config asked for.
    record_resolved(
        output_dir,
        {
            "flow_kinds": [k for k, d in flow_dirs.items() if d is not None],
            "n_total_frames": n_total_frames,
            "n_frames": n_frames,
            "z_flow_min_confidence": z_flow_min_confidence,
            "z_flow_min_pass_pixels": z_flow_min_pass_pixels,
            "z_flow_conf_within_fragments": config.get(
                "z_flow_conf_within_fragments", True
            ),
            "min_merge_cost": config.get(
                "min_merge_cost", config.get("min_merge_score", 0.0)
            ),
            "max_merge_cost": config.get(
                "max_merge_cost", config.get("max_merge_score", 1.0)
            ),
            **code_and_solver_versions(),
        },
    )

    frag_ids = set()
    for timepoint in range(img_shape[0]):
        print(f"Processing timepoint {timepoint}")
        # Lazy-load raw, fragment and flow data for this timepoint
        raw_tp = load_timepoint(raw_zarr, timepoint, channel=0)
        frag_tp = load_timepoint(fragments, timepoint)
        flow_2d_tp = load_timepoint(flow_2d_zarr, timepoint, pad_last=True)
        flow_3d_tp = load_timepoint(flow_3d_zarr, timepoint, pad_last=True)
        conf_3d_tp = load_timepoint(confidence_3d_zarr, timepoint, pad_last=True)
        if conf_3d_tp is not None:
            # Ranked among the candidate voxels (fragments) by default, since
            # background residuals are orders of magnitude smaller than the
            # ones inside cells and would otherwise decide every threshold.
            within = config.get("z_flow_conf_within_fragments", True)
            conf_3d_tp = confidence_score(
                conf_3d_tp, mask=(frag_tp > 0) if within else None
            )
        # Gathered here, while the frame is in hand, instead of in a separate
        # pass over the whole movie
        frag_ids.update(int(v) for v in np.unique(frag_tp))
        cand_graph, exclusion_sets = create_multihypo_graph.nodes_from_fragments(
            frag_tp,
            merge_history[merge_history[:, 4] == timepoint],
            min_cost=config.get("min_merge_cost", config.get("min_merge_score", 0.0)),
            max_cost=config.get("max_merge_cost", config.get("max_merge_score", 1.0)),
            raw_img=raw_tp,
            flow_2d=flow_2d_tp,
            flow_3d=flow_3d_tp,
            confidence_3d=conf_3d_tp,
            z_flow_min_confidence=z_flow_min_confidence,
            z_flow_min_pass_pixels=z_flow_min_pass_pixels,
            size_threshold=config["size_threshold"],
            timepoint=timepoint,
            scale=scale,
        )
        if timepoint == 0:
            all_cand_graph = cand_graph
            all_exclusion_sets = exclusion_sets
        else:
            all_cand_graph = nx.compose(all_cand_graph, cand_graph)
            all_exclusion_sets.extend(exclusion_sets)

    if confidence_3d is not None and z_flow_min_confidence is not None:
        n_total = all_cand_graph.number_of_nodes()
        n_unreliable = sum(
            1 for _, d in all_cand_graph.nodes(data=True)
            if not d.get("z_flow_reliable", True)
        )
        print(
            f"Z flow reliability: {n_unreliable}/{n_total} nodes flagged unreliable "
            f"({100 * n_unreliable / n_total:.1f}%) — these use XY-only drift_dist"
        )

    utils.add_cand_edges(all_cand_graph, max_edge_distance, max_children=config["max_children"])
    print("Edges before hyperedges: ", all_cand_graph.number_of_edges())
    all_cand_graph = utils.add_hyperedges(all_cand_graph, divisions=config["divisions"])
    print("Edges after hyperedges: ", all_cand_graph.number_of_edges())
    utils.add_appear_ignore_attr(all_cand_graph)
    utils.add_disappear_ignore_attr(all_cand_graph, n_frames)
    track_graph = motile.TrackGraph(all_cand_graph, frame_attribute="time")
    # Either flow is enough to predict motion. On 3D data this is unchanged in
    # practice -- the assert below refuses a 2D-flow-only 3D run -- but on 2D
    # data the 2D flow is the only flow there is.
    if flow_3d is not None or flow_2d is not None:
        print("Calculating drift distances using optical flow...")
        utils.add_flow_dist_attr(track_graph)
    elif "drift_distance" in config:
        print("Calculating drift distances using drift_distance parameter...")
        utils.add_drift_dist_attr(track_graph, drift=config["drift_distance"])
    else:
        print("No drift distance or flow provided; setting drift distances to zero.")
        utils.add_drift_dist_attr(track_graph, drift=0)
    utils.add_area_diff_attr(track_graph)
    utils.add_intensity_diff_attr(track_graph)
    utils.add_division_attr(track_graph)

    print("Solving tracking with motile...")
    solution_graph = solve_with_motile(config, track_graph, all_exclusion_sets)

    print("Saving results...")

    frag_ids.discard(0)
    lookup = utils.get_solution_lookup(
        merge_history, solution_graph, frag_ids, max_node_id, fragments.dtype
    )

    assign_tracklet_ids(solution_graph)

    output_zarr_root = zarr.open(output_seg_path, mode="a", shape=img_shape, chunks=seg_chunks(img_shape[1:]), dtype=np.uint32)
    output_zarr_root.attrs["axes"] = axes
    for timepoint in range(img_shape[0]):
        output_zarr_root[timepoint] = lookup[fragments[timepoint]]

    # Save tracks to geff file format
    metadata = geff.GeffMetadata(directed=True, 
                                 related_objects=[{
                                     "type": "labels", 
                                     "path": "../pred_seg.zarr",
                                     "node_prop": "label"
                                 }],
                                 node_props_metadata={},
                                 edge_props_metadata={},
                                 )
    # Axis names come from the data's own metadata rather than a 3D literal, so
    # a 2D run writes ["time", "y", "x"] and does not declare a z axis that no
    # node property backs. On every 3D dataset in this repo the metadata already
    # reads exactly time/z/y/x, so this is byte-identical there.
    axis_names = [axis["name"] for axis in axes]
    axis_types = [
        axis.get("type", "time" if i == 0 else "space")
        for i, axis in enumerate(axes)
    ]
    geff.write(solution_graph,
               output_filepath_geff,
               axis_names=axis_names,
               axis_types=axis_types,
               axis_scales=scale,
               metadata=metadata,
               overwrite=True)
    mark_complete(output_dir)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    args = parser.parse_args()
    config = toml.load(args.config)
    validate_tracking_config(config, args.config)

    ds = Dataset.from_config(config)
    raw_dir = ds.require_raw_path()
    print(f"Loading raw data from {raw_dir}")
    ds.bind_raw()

    seg_dir = require_dir(ds.seg_dir(config["seg_result"]), "Segmentation data directory")
    print(f"Loading segmentation data from {seg_dir}")

    # Which flow is required depends on the data's rank (see Dataset.flow_dirs).
    # flow_result = "" is the explicit way to run without optical flow.
    flow_result = config["flow_result"] or None
    if flow_result is None:
        print("flow_result is empty: running without optical flow.")
    flow_dirs = ds.flow_dirs(flow_result, config["seg_result"])
    if flow_dirs["3d"] is not None:
        print(f"Loading 3D optical flow data from {flow_dirs['3d']}")
    if flow_dirs["2d"] is not None:
        print(f"Loading 2D optical flow data from {flow_dirs['2d']}")
    elif flow_dirs["3d"] is not None:
        print(
            f"2D optical flow directory {ds.flow_dir(flow_result, '2d')} does not "
            "exist, using 3D flow only."
        )
    # A killed seg or flow job leaves a run with partial outputs (unwritten
    # flow frames read as zero flow); refuse it rather than track on it.
    require_complete(seg_dir, "Segmentation run")
    for kind, flow_dir in flow_dirs.items():
        if flow_dir is not None:
            require_complete(flow_dir, f"{kind.upper()} optical flow run")

    exp_uid = config.get("exp_uid")
    if not exp_uid:
        exp_uid = ds.new_uid()
        config["exp_uid"] = exp_uid

    output_dir = ds.prepare_run_dir("tracking", exp_uid)
    print(f"Saving results to {output_dir}")

    run_tracking(config, raw_dir, seg_dir, flow_dirs, output_dir)