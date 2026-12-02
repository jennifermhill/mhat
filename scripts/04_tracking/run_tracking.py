import argparse
import csv
import hashlib
import importlib.metadata
import json
import os
import pickle
from pathlib import Path

import geff
import motile
import networkx as nx
import numpy as np
import toml
import zarr
from motile_toolbox.visualization.napari_utils import assign_tracklet_ids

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
from mhat.tracking.utils import report_graph_statistics
from mhat.utils import (
    axes_mismatch,
    get_axes_metadata,
    get_experiment_metadata,
    seg_chunks,
)


def code_and_solver_versions() -> dict:
    """The git commit, ILP backend and library versions, for the run's record.

    Equal-cost ties break differently under Gurobi and SCIP, and the pinned
    libraries change costs and solutions, so a rerun that differs has to be
    comparable on these. Anything that cannot be determined is left out.
    """
    info = {}
    try:
        info.update(get_experiment_metadata())
    except Exception as exc:  # noqa: BLE001  gitpython missing, or not a git checkout
        print(f"Code version not recorded: {exc}")
    uses_gurobi, _ = gurobi_license_status()
    info["ilp_solver"] = "gurobi" if uses_gurobi else "scip"
    for package in ("motile", "ilpy", "gurobipy", "funtracks", "geff", "zarr"):
        try:
            info[f"{package}_version"] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            pass
    return info


# ---------------------------------------------------------------------------
# Candidate-graph cache
#
# Building the candidate graph dominates the runtime on large movies (~11.9 h of
# a 12.7 h Fluo-N3DL-DRO run; the ILP solve is ~10 min). Cost weights and
# constants are applied *after* the graph exists, so a single cached graph serves
# every cost-only sweep. The keys below are exactly the ones that change the
# graph itself -- every weight/constant, appear/disappear, division_weight,
# verbose, exp_uid and use_lk are deliberately absent. Getting this boundary
# wrong silently reuses a stale graph, so the resolved key and cache path are
# logged on every run, hit or miss.
#
# The cache lives in <output_dir>/graph_cache/: uids identify runs only within
# one output directory (MDA231 01_cells and 02_cells share a seg uid). The key
# also carries each input run's config.toml mtime, because a run may be redone
# under the same uid after its directory is deleted, and its uid alone would
# then return a graph built from the old fragments or flow. It carries the raw
# movie's resolved path and axes too (intensity_diff is read from the raw).
# ---------------------------------------------------------------------------

# 3: the z-flow gate now keeps the most confident voxels (it used to keep the
# least confident); graphs cached under the old gate must not be reused.
# 4: num_leaves no longer counts leaves under size_threshold, the top merge cost
# is kept at max_merge_cost, equal merge costs normalize to 0 instead of NaN,
# candidate edges no longer span an empty frame, and only the last frame is
# exempt from the disappear cost.
GRAPH_CACHE_VERSION = 4
GRAPH_CACHE_SUBDIR = "graph_cache"

GRAPH_CACHE_KEYS = [
    "seg_result",
    "flow_result",
    "max_timepoints",
    "size_threshold",
    "z_flow_min_confidence",
    "z_flow_conf_within_fragments",
    "z_flow_min_pass_pixels",
    "max_children",
    "max_edge_distance",
    "divisions",
]


def input_fingerprint(raw_dir, seg_dir, flow_dirs):
    """What the graph was built from.

    For each input run, when it was made: its config.toml mtime, in whole
    seconds (copies and renames keep it; sub-second precision may not survive
    a copy). For the raw movie, which the graph reads for ``intensity_diff``:
    its resolved path and its axes metadata, so a raw re-pointed in
    ``raw.toml`` or a corrected voxel size misses the cache.
    """
    inputs = {"seg": seg_dir, **{f"flow_{k}": v for k, v in flow_dirs.items()}}
    fingerprint = {
        name: int((Path(run_dir) / "config.toml").stat().st_mtime)
        for name, run_dir in sorted(inputs.items())
        if run_dir is not None
    }
    fingerprint["raw"] = {
        "path": Path(raw_dir).as_posix(),
        "axes": zarr.open(raw_dir, mode="r").attrs.get("axes"),
    }
    return fingerprint


def uses_drift_distance(flow_dirs):
    """Whether ``drift_distance`` reaches the graph, so belongs in the cache key.

    ``build_candidate_graph`` prefers ``add_flow_dist_attr`` whenever *either*
    flow exists, and falls back to the ``drift_distance`` parameter only when
    neither does. Keep this in step with that branch: including the parameter
    when it is unused only costs a rebuild, but leaving it out when it is used
    would hand back a graph whose ``drift_dist`` came from another drift vector.
    """
    return flow_dirs["3d"] is None and flow_dirs["2d"] is None


def graph_cache_key(config, include_drift_distance, fingerprint):
    """The graph-affecting subset of a tracking config, as a JSON-able dict.

    ``include_drift_distance`` is set only when there is no flow at all: with
    2D or 3D flow, ``add_flow_dist_attr`` wins over the ``drift_distance``
    parameter and it never touches the graph.
    ``fingerprint`` is ``input_fingerprint`` of the runs the graph is built from.
    """
    key = {"_version": GRAPH_CACHE_VERSION, "inputs": fingerprint}
    for name in GRAPH_CACHE_KEYS:
        key[name] = config.get(name)
    # These two carry legacy aliases; resolve them the same way the builder does
    # so an old-style config keys to the same cache as a new-style one.
    key["min_merge_cost"] = config.get(
        "min_merge_cost", config.get("min_merge_score", 0.0)
    )
    key["max_merge_cost"] = config.get(
        "max_merge_cost", config.get("max_merge_score", 1.0)
    )
    if include_drift_distance:
        key["drift_distance"] = config.get("drift_distance")
    return key


def graph_cache_paths(config, cache_dir, include_drift_distance, fingerprint):
    """Resolve ``(key, pickle path, sidecar json path)`` for this config."""
    key = graph_cache_key(config, include_drift_distance, fingerprint)
    blob = json.dumps(key, sort_keys=True, default=str)
    digest = hashlib.sha256(blob.encode()).hexdigest()[:16]
    base = Path(cache_dir)
    return key, base / f"{digest}.pkl", base / f"{digest}.json"


def save_graph_bundle(bundle, key, pkl_path, json_path):
    """Write the bundle atomically, so a killed job never leaves a torn cache."""
    pkl_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = pkl_path.with_suffix(f".pkl.tmp.{os.getpid()}")
    with open(tmp_path, "wb") as handle:
        pickle.dump(bundle, handle, protocol=pickle.HIGHEST_PROTOCOL)
    os.replace(tmp_path, pkl_path)
    with open(json_path, "w") as handle:
        json.dump(key, handle, indent=2, sort_keys=True, default=str)
    size_gb = pkl_path.stat().st_size / 1e9
    print(f"Saved candidate graph cache to {pkl_path} ({size_gb:.2f} GB)")


def write_merge_history_csv(path, merge_history, no_merges):
    fields = ["a", "b", "c", "cost", "timepoint"]
    # The rows are float64; write the ids as integers so that
    # load_merge_history can read the file back (int("12345.0") raises).
    with open(path, "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(fields)
        if not no_merges:
            for a, b, c, cost, timepoint in merge_history:
                writer.writerow([int(a), int(b), int(c), cost, int(timepoint)])


def check_seg_axes_match_raw(raw_dir, seg_dir):
    """Refuse fragments whose axes differ from the raw movie's current ones.

    The fragments copied the raw movie's axes when they were made, and the
    tracking output takes its scale (and so every world-unit cost) from that
    copy alone. If the raw metadata was corrected since, the two disagree. (A
    raw without axes metadata only has a default, which proves nothing.)
    Metadata only, so ``run_tracking`` runs it before the graph-cache lookup:
    a cache hit never reaches ``build_candidate_graph``.
    """
    raw_zarr = zarr.open(raw_dir, mode="r")
    if raw_zarr.attrs.get("axes") is None:
        return
    seg_zarr_path = seg_dir / "data.zarr"
    seg_axes = get_axes_metadata(zarr.open(seg_zarr_path, mode="r")["fragments"])
    seg_array = f"{seg_zarr_path}/fragments"
    diff = axes_mismatch(seg_axes, get_axes_metadata(raw_zarr))
    if diff:
        raise ValueError(
            f"The segmentation {seg_array} carries axes that differ from the raw "
            f"movie's current ones: {diff} (segmentation vs raw). Tracking would "
            f"use the segmentation's scale. Regenerate the segmentation from the "
            f"corrected raw, or restore the raw metadata."
        )


def build_candidate_graph(config, raw_dir, seg_dir, flow_dirs):
    """Build the candidate graph and everything the solve/save path needs from it.

    Returns a bundle dict that is exactly what gets pickled into the graph cache.
    The ``fragments`` zarr is deliberately not part of it -- it is cheap to
    reopen from ``seg_dir``.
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
        min(max_timepoints, n_total_frames)
        if max_timepoints is not None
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
    img_shape = (n_frames, *fragments.shape[1:])
    raw_shape = (n_frames, *raw_zarr.shape[2:])
    print(
        f"Raw image shape: {raw_shape}, segmentation shape: {img_shape}, "
        f"flow_2d shape: {flow_2d_shape if flow_2d_zarr is not None else None}, "
        f"flow_3d shape: {flow_3d_shape if flow_3d_zarr is not None else None}"
    )
    check_seg_axes_match_raw(raw_zarr_path, seg_dir)
    axes = get_axes_metadata(seg_zarr_root[seg_group])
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
    no_merges = len(merge_history) == 0

    if no_merges:
        print("No merge history found. Running in no-merge (fragments-only) mode.")
    else:
        merge_history = create_multihypo_graph.normalize_costs(merge_history)
        merge_history = create_multihypo_graph.renumber_merge_history(
            merge_history, max_node_id
        )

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
            "Confidence-based Z flow filtering enabled: "
            f"min confidence={z_flow_min_confidence}, "
            f"min passing pixels={z_flow_min_pass_pixels}"
        )

    # Without flow, drift_distance is used; fail on a wrong length now, not
    # after every timepoint's graph has been built.
    if flow_2d is None and flow_3d is None and "drift_distance" in config:
        utils.resolve_drift(config["drift_distance"], ndim)

    # What this run actually used, as opposed to what the config asked for.
    # Kept in the bundle, so a graph-cache hit records it too; run_tracking
    # writes it to the run's config.toml together with the code and solver.
    resolved = {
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
    }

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
                tp=timepoint,
                scale=scale,
            )
            for node in cand_graph.nodes():
                cand_graph.nodes[node]["num_leaves"] = 1
            exclusion_sets = []
        else:
            cand_graph, exclusion_sets = create_multihypo_graph.nodes_from_fragments(
                frag_tp,
                merge_history[merge_history[:, 4] == timepoint],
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
            1
            for _, d in all_cand_graph.nodes(data=True)
            if not d.get("z_flow_reliable", True)
        )
        print(
            f"Z flow reliability: {n_unreliable}/{n_total} nodes flagged unreliable "
            f"({100 * n_unreliable / n_total:.1f}%) — these use XY-only drift_dist"
        )

    utils.add_cand_edges(
        all_cand_graph, max_edge_distance, max_children=config["max_children"]
    )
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

    return {
        "track_graph": track_graph,
        "all_exclusion_sets": all_exclusion_sets,
        "no_merges": no_merges,
        "merge_history": merge_history,
        "frag_ids": frag_ids,
        "max_node_id": max_node_id,
        "img_shape": img_shape,
        "axes": axes,
        "scale": scale,
        "resolved": resolved,
    }


def run_tracking(
    config,
    raw_dir,
    seg_dir,
    flow_dirs,
    output_dir,
    stats_only: bool = False,
    cache_dir: Path | None = None,
    force_save_graph: bool = False,
):
    """Build the candidate graph (or load it from ``cache_dir``), solve, write.

    ``cache_dir`` is the output directory's graph cache, or None to build the
    graph fresh and not save it.
    """

    start_run(output_dir, config)

    # Before the cache lookup: a hit skips build_candidate_graph, which would
    # otherwise be the only place this runs.
    check_seg_axes_match_raw(raw_dir, seg_dir)

    pkl_path = json_path = None
    if cache_dir is not None:
        key, pkl_path, json_path = graph_cache_paths(
            config,
            cache_dir,
            uses_drift_distance(flow_dirs),
            input_fingerprint(raw_dir, seg_dir, flow_dirs),
        )
        print(f"Graph cache key: {json.dumps(key, sort_keys=True, default=str)}")
        print(f"Graph cache path: {pkl_path}")
    else:
        print("Graph cache off (graph_cache unset or --no-graph-cache); building.")

    bundle = None
    if pkl_path is not None and pkl_path.is_file() and not force_save_graph:
        print(f"Graph cache HIT -- loading {pkl_path}")
        with open(pkl_path, "rb") as handle:
            bundle = pickle.load(handle)  # noqa: S301  our own graph cache
    elif pkl_path is not None:
        reason = "forced rebuild (--save-graph)" if force_save_graph else "MISS"
        print(f"Graph cache {reason} -- building the candidate graph.")

    if bundle is None:
        bundle = build_candidate_graph(config, raw_dir, seg_dir, flow_dirs)
        if pkl_path is not None:
            save_graph_bundle(bundle, key, pkl_path, json_path)

    # .get: bundles cached before the record existed have no "resolved".
    record_resolved(
        output_dir, {**bundle.get("resolved", {}), **code_and_solver_versions()}
    )

    solution_graph = solve_candidate_graph(config, bundle, output_dir, stats_only)
    if solution_graph is None:
        return
    print("Saving results...")
    write_solution(solution_graph, bundle, seg_dir, output_dir)


def solve_candidate_graph(config, bundle, output_dir, stats_only=False):
    """Everything between the candidate graph and the outputs: solve one config.

    Writes ``normalized_merge_history.csv``, ``normalized_costs.toml`` (with
    ``normalize_features``) and ``candidate_edges.npy`` into ``output_dir``, then
    solves. Shared with ``solve_many_weights.py``, which builds one bundle and
    calls this once per config, so both paths solve and write identically. The
    bundle is only read, never modified, so it can serve any number of configs.

    Returns:
        The solution graph, or None in stats-only mode.
    """
    track_graph = bundle["track_graph"]
    all_exclusion_sets = bundle["all_exclusion_sets"]
    no_merges = bundle["no_merges"]
    merge_history = bundle["merge_history"]
    normalized_merge_history_csv_path = output_dir / "normalized_merge_history.csv"

    if no_merges:
        # Warned here rather than in the builder so a cache hit says it too --
        # it is a statement about the cost config, not about the graph.
        coh_adh_keys = [
            "cohesion_weight",
            "cohesion_constant",
            "adhesion_weight",
            "adhesion_constant",
        ]
        if any(config.get(k, 0.0) != 0.0 for k in coh_adh_keys):
            print(
                "Warning: cohesion/adhesion weights/constants are nonzero "
                "but will be ignored in no-merge mode"
            )
    write_merge_history_csv(normalized_merge_history_csv_path, merge_history, no_merges)

    # Cost-only: the graph (and its cache key) are untouched. config.toml above
    # keeps the user-facing weights; the solver gets the effective ones.
    normalize_features = config.get("normalize_features", None)
    if normalize_features is not None:
        if normalize_features != "zscore":
            raise ValueError(
                f"Unknown normalize_features {normalize_features!r}; expected 'zscore'"
            )
        config, norm_stats = utils.zscore_cost_params(config, track_graph)
        print("z-scored cost features (weight * (x - mean) / std + constant):")
        for attr, s in norm_stats.items():
            print(
                f"  {attr:<16} n={s['count']:>7} "
                f"mean={s['mean']:.4g} std={s['std']:.4g} "
                f"w={s['weight']:+g} c={s['constant']:+g} -> "
                f"w_eff={s['weight_eff']:.6g} c_eff={s['constant_eff']:.6g}"
            )
        with open(output_dir / "normalized_costs.toml", "w") as handle:
            toml.dump(
                {
                    "effective_params": {
                        key: config[key]
                        for key in [
                            *(k for p in utils.COST_FEATURE_PARAMS.values() for k in p),
                            "appear_constant",
                            "disappear_constant",
                            "base_edge_constant",
                        ]
                        if key in config
                    },
                    "stats": norm_stats,
                },
                handle,
            )

    if stats_only:
        report_graph_statistics(config, track_graph)
        print("Stats-only mode: skipping ILP solve and result saving.")
        return None

    # Save candidate edge list for analysis (simple edges only, skip hyperedges)
    cand_edges_path = output_dir / "candidate_edges.npy"
    simple_edges = [
        (e[0], e[1])
        for e in track_graph.edges
        if isinstance(e[0], (int, np.integer)) and isinstance(e[1], (int, np.integer))
    ]
    if simple_edges:
        cand_edge_list = np.array(simple_edges, dtype=np.int64)
    else:
        cand_edge_list = np.empty((0, 2), dtype=np.int64)
    np.save(cand_edges_path, cand_edge_list)
    print(f"Saved {len(cand_edge_list)} candidate edges to {cand_edges_path}")

    print("Solving tracking with motile...")
    return solve_with_motile(
        config, track_graph, all_exclusion_sets, no_merges=no_merges
    )


def write_solution(solution_graph, bundle, seg_dir, output_dir):
    """Write ``pred_seg.zarr`` and ``pred_tracks.zarr`` for one solution.

    Labels ``solution_graph`` with tracklet ids. The bundle is only read.
    """
    merge_history = bundle["merge_history"]
    # A copy: the bundle may serve further configs (solve_many_weights.py).
    frag_ids = set(bundle["frag_ids"])
    max_node_id = bundle["max_node_id"]
    img_shape = bundle["img_shape"]
    axes = bundle["axes"]
    scale = bundle["scale"]
    output_seg_path = output_dir / "pred_seg.zarr"
    output_filepath_geff = output_dir / "pred_tracks.zarr"

    # Reopened rather than cached: the fragments zarr is lazy and costs nothing.
    fragments = zarr.open(seg_dir / "data.zarr")["fragments"]

    frag_ids.discard(0)
    lookup = utils.get_solution_lookup(
        merge_history, solution_graph, frag_ids, max_node_id, fragments.dtype
    )

    assign_tracklet_ids(solution_graph)

    output_zarr_root = zarr.open(
        output_seg_path,
        mode="a",
        shape=img_shape,
        chunks=seg_chunks(img_shape[1:]),
        dtype=np.uint32,
    )
    output_zarr_root.attrs["axes"] = axes
    for timepoint in range(img_shape[0]):
        output_zarr_root[timepoint] = lookup[fragments[timepoint]]

    # Save tracks to geff file format
    metadata = geff.GeffMetadata(
        directed=True,
        related_objects=[
            {"type": "labels", "path": "../pred_seg.zarr", "node_prop": "label"}
        ],
        node_props_metadata={},
        edge_props_metadata={},
    )
    # Axis names come from the data's own metadata rather than a 3D literal, so
    # a 2D run writes ["time", "y", "x"] and does not declare a z axis that no
    # node property backs. On every 3D dataset in this repo the metadata already
    # reads exactly time/z/y/x, so this is byte-identical there.
    axis_names = [axis["name"] for axis in axes]
    axis_types = [
        axis.get("type", "time" if i == 0 else "space") for i, axis in enumerate(axes)
    ]
    geff.write(
        solution_graph,
        output_filepath_geff,
        axis_names=axis_names,
        axis_types=axis_types,
        axis_scales=scale,
        metadata=metadata,
        overwrite=True,
    )
    mark_complete(output_dir)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    parser.add_argument(
        "--stats-only",
        action="store_true",
        help="Build candidate graph and print attribute statistics, then exit.",
    )
    parser.add_argument(
        "--no-graph-cache",
        action="store_true",
        help="Ignore graph_cache: build the graph fresh and do not save it.",
    )
    parser.add_argument(
        "--save-graph",
        action="store_true",
        help="Rebuild the candidate graph and overwrite any existing cache entry.",
    )
    args = parser.parse_args()
    config = toml.load(args.config)

    # Dataset.from_config first: its message about an old-layout config is the
    # useful one, where the schema would just list the old keys as unknown.
    ds = Dataset.from_config(config)
    if "graph_cache_dir" in config:
        raise ValueError(
            "graph_cache_dir is gone: the cache now lives in "
            "<output_dir>/graph_cache/. Set graph_cache = true instead."
        )
    validate_tracking_config(config, args.config)
    raw_dir = ds.require_raw_path()
    print(f"Loading raw data from {raw_dir}")
    ds.bind_raw()

    seg_dir = require_dir(
        ds.seg_dir(config["seg_result"]), "Segmentation data directory"
    )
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

    use_cache = config.get("graph_cache", False) and not args.no_graph_cache
    run_tracking(
        config,
        raw_dir,
        seg_dir,
        flow_dirs,
        output_dir,
        stats_only=args.stats_only,
        cache_dir=ds.output_dir / GRAPH_CACHE_SUBDIR if use_cache else None,
        force_save_graph=args.save_graph,
    )
