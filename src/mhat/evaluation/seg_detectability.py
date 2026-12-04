"""Can the segmentation *hypothesis set* detect each ground-truth object?

This is an upstream measurement. Every other evaluation in this package scores a
tracking *solution*; this one scores the candidate pool the ILP gets to choose
from, and so separates "the tracker made the wrong choice" from "the right
choice was never on the menu". That distinction is what the FN-node diagnostics
on Fluo-N3DL-DRO could not make: 91% of the false-negative GT nodes had no
prediction of any kind, and the contention analysis put the blame on objects
that simply are not in the segmentation.

**The criterion is the dataset's own eval matcher.** The matcher and its
threshold come from an eval config, written exactly as for
``evaluate_tracks.py`` and validated by the same ``make_matcher``, and the GT is
that config's ``gt_tracks`` / ``gt_seg``. A candidate ``S`` detects a GT node
``R`` when the matcher would accept the pair:

``ctc``    ``|R & S| > 0.5 * |R|`` against the ``gt_seg`` mask (IoGT, as
           traccuracy's ``CTCMatcher``).
``iou``    ``|R & S| / |R | S| >= iou_threshold`` against the ``gt_seg`` mask
           (traccuracy's ``IOUMatcher``; default threshold 0.6).
``point``  the candidate's centroid lies within ``point_threshold`` (inclusive)
           of the node's ``gt_tracks`` position (traccuracy's ``PointMatcher``).
           Centroids are in world units, exactly as the tracker writes node
           positions (voxel centroid times the fragments' axis scale), and GT
           positions are used as stored, as the eval does.

``point_to_seg`` is refused: no dataset uses it, and traccuracy indexes the
segmentation with world-unit positions, which is only right at unit scale.

The question is only whether **some** candidate passes, not which one the
solver would pick, so this ignores the one-to-one assignment the point and
``one_to_one`` IoU matchers make. Recall here is therefore the ceiling on node
recall for any solution drawn from this pool, under that eval.

The candidate pool is rebuilt exactly as ``nodes_from_fragments`` builds it,
because a hypothesis that pool excludes is not available to the tracker no
matter how good the underlying fragments are:

* merges with normalized cost below ``min_merge_cost`` are applied first and are
  not candidates themselves: the fragments as they stand after them are;
* every later merge-tree node whose cost lies in ``[min_merge_cost,
  max_merge_cost]`` (both inclusive) is a candidate;
* all of them filtered by ``size_threshold``.

Rather than materializing each hypothesis mask, overlaps, sizes and coordinate
sums are accumulated up the merge tree: a merge node's value is the sum of its
two children's, since the children are disjoint by construction. That makes the
whole candidate pool measurable in one pass over each frame.

Three pools are scored per GT node, and their differences are the diagnosis:

``frag``      base fragments alone.
``gated``     the pool the tracker actually sees. **This is the one that
              matters** -- ``gated`` recall is the ceiling on node recall.
``ungated``   the entire merge tree, ignoring cost and size filters.

``frag << gated`` means fragments are over-segmented but agglomeration repairs
them. ``gated < ungated`` means the repair exists but ``min_merge_cost`` /
``max_merge_cost`` / ``size_threshold`` are throwing it away -- a config fix, not
a segmentation one. A miss in ``ungated`` too is the real failure: no union of
fragments passes, so only re-segmentation can help.

Recall can be a weak test. CTC ``TRA`` markers are often small seeds, not
nucleus outlines, so under ``ctc`` "covers more than half the marker" is
satisfied by any blob that swallows the seed -- Fluo-N3DL-DRO scores 0.9915
while its tracking falls apart. Diagnostics on the *tight* candidate (the
smallest gated candidate that passes, or under ``point`` the nearest one) say
whether the detecting object is the *right* object:

``collisions``  GT nodes whose tight candidate is also another node's. One blob
                spanning two nuclei is the ``MaxParents(1)`` contention that
                ends 64 of 71 DRO lineages. It needs two *annotated* nodes, so
                it misses most fusions on sparse GT.
``offset``      distance from the GT position (or mask centroid) to the tight
                candidate's centroid, in world units. A center several
                micrometers off the nucleus makes the correct link look longer
                than a wrong one.
``over_merge``  GT nodes whose tight candidate is bigger than
                ``over_merge_ratio`` whole cells, i.e. too big to be one cell.
                Unlike collisions it needs only one annotated node, so it sees
                the fusions sparse GT hides. It needs ``cell_volume`` (the
                volume of one cell, in voxels) and reports ``None`` without it
                -- there is no way to derive a cell's volume from the GT alone
                when the GT mask is a seed marker rather than an outline.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

# CTC's detection rule. Strictly greater than, per the benchmark definition.
CTC_DETECTION_FRACTION = 0.5

# A detected node whose smallest covering candidate is bigger than this many
# whole cells is fused with at least one neighbor. Two cells' worth of voxels
# cannot be one cell.
#
# This used to be expressed against the *GT mask* volume as a flat 20, which is
# only the same rule when the GT mask happens to be ~1/10 of a cell: DRO's
# 75-voxel marker in a ~710-voxel nucleus is ~11 mask volumes, so "> 20 masks"
# meant "> ~1.8 cells" there and nowhere else. On hand-drawn GT the mask IS the
# cell (ratio ~1) and 20 never fires; on Fluo-N3DL-TRIC the 9-voxel marker sits
# in a ~1300-voxel nucleus (ratio ~140) and 20 fires on every node, correct or
# not. The rule is about cells, so it is stated in cells, and the cell volume is
# a parameter -- see `summarize`.
DEFAULT_OVER_MERGE_RATIO = 2.0

POOLS = ("frag", "gated", "ungated")

# Matchers that compare masks (need gt_seg) and the ones scored here at all.
MASK_MATCHERS = ("ctc", "iou")
SUPPORTED_MATCHERS = ("ctc", "iou", "point")

# traccuracy's IOUMatcher default, which the eval uses when iou_threshold is unset.
IOU_DEFAULT_THRESHOLD = 0.6

# What a detectability.json written before the matcher was configurable used:
# the CTC rule against the CTC TRA tifs, keyed by TRA label rather than node id.
LEGACY_CRITERION = {"matching": {"matcher": "ctc", "gt": "CTC TRA tifs (legacy)"}}


def matching_settings(eval_config):
    """The matcher, its threshold and the GT paths from an eval config.

    The config is written as for ``evaluate_tracks.py`` (other keys, such as
    ``metrics`` or ``output_dir``, are ignored) and validated the same way: an
    explicit ``matcher`` is required, and ``make_matcher`` checks the threshold
    keys. So a config this accepts is one the tracking eval accepts too.
    """
    from mhat.evaluation.evaluate_tracking import make_matcher, matchers_dict

    if "matcher" not in eval_config:
        raise ValueError(
            "The eval config must set `matcher` explicitly "
            f"({list(matchers_dict)}). There is no default."
        )
    matcher = eval_config["matcher"]
    if matcher not in matchers_dict:
        raise ValueError(
            f"Invalid matcher {matcher!r}; valid matchers are {list(matchers_dict)}"
        )
    make_matcher(eval_config)  # the eval's own threshold-key checks
    if matcher not in SUPPORTED_MATCHERS:
        raise ValueError(
            f"matcher {matcher!r} is not supported by seg detectability "
            f"({list(SUPPORTED_MATCHERS)}): traccuracy's PointSegMatcher indexes "
            f"the segmentation with world-unit positions, so it is only right "
            f"for a unit-scale GT, and no dataset uses it."
        )
    if not eval_config.get("gt_tracks"):
        raise ValueError("The eval config is missing gt_tracks")
    if matcher in MASK_MATCHERS and not eval_config.get("gt_seg"):
        raise ValueError(
            f"matcher {matcher!r} compares masks, so the eval config needs "
            f"gt_seg (the tracking eval needs it too)"
        )

    settings = {"matcher": matcher, "gt_tracks": str(eval_config["gt_tracks"])}
    if matcher in MASK_MATCHERS:
        settings["gt_seg"] = str(eval_config["gt_seg"])
    if matcher == "point":
        settings["point_threshold"] = float(eval_config["point_threshold"])
    if matcher == "iou":
        settings["iou_threshold"] = float(
            eval_config.get("iou_threshold", IOU_DEFAULT_THRESHOLD)
        )
        settings["one_to_one"] = bool(eval_config.get("one_to_one", False))
    return settings


def make_criterion(
    settings,
    size_threshold,
    min_cost,
    max_cost,
    cell_volume=None,
    over_merge_ratio=DEFAULT_OVER_MERGE_RATIO,
):
    """Everything that decides a detectability number, as stored in the json.

    Two runs are comparable (gained/lost, one table) only when this is equal.
    ``over_merge`` is in here because the over-merge counts depend on it, so
    two runs scored against different cell volumes must not share a table.
    """
    return {
        "matching": dict(settings),
        "pool": {
            "size_threshold": size_threshold,
            "min_cost": min_cost,
            "max_cost": max_cost,
        },
        "over_merge": {
            "cell_volume": cell_volume,
            "over_merge_ratio": over_merge_ratio,
        },
    }


def criterion_of(payload):
    """The criterion a detectability.json was scored under."""
    return payload.get("criterion", LEGACY_CRITERION)


def describe_criterion(criterion):
    matching = criterion["matching"]
    matcher = matching["matcher"]
    if "gt" in matching:
        return f"{matcher} against {matching['gt']}"
    if matcher == "ctc":
        rule = "IoGT > 0.5"
    elif matcher == "iou":
        rule = f"IoU >= {matching['iou_threshold']}"
    else:
        rule = f"centroid distance <= {matching['point_threshold']}"
    return f"matcher = {matcher!r}: {rule}, GT {matching['gt_tracks']}"


def detected_markers(payload):
    """(frame, GT node) pairs the gated pool detects, from a detectability.json.

    Jsons from before the matcher was configurable have no ``detected`` field;
    for them the CTC rule on the stored gated fraction is the same test.
    """
    out = set()
    for t, frame in enumerate(payload["per_frame"]):
        for marker, entry in frame.items():
            if "detected" in entry:
                hit = entry["detected"]["gated"]
            else:
                hit = entry["gated"] > CTC_DETECTION_FRACTION
            if hit:
                out.add((t, marker))
    return out


def load_merge_history(path):
    """The merge history as ``(a, b, c, cost, timepoint)`` rows, cost-sorted.

    Deliberately a local copy of ``create_multihypo_graph.load_merge_history``
    rather than an import: this module has to stay readable against a *saved*
    segmentation run, including old ones written before the ``score`` ->
    ``cost`` column rename, without pulling in the tracking package.
    """
    rows = []
    with open(path) as handle:
        for row in csv.DictReader(handle):
            rows.append(
                [
                    int(row["a"]),
                    int(row["b"]),
                    int(row["c"]),
                    float(row.get("cost", row.get("score", 0.0))),
                    int(row["timepoint"]),
                ]
            )
    if not rows:
        return np.empty((0, 5))
    return np.array(rows, dtype=np.float64)


def prepare_merge_history(merge_history, max_node_id, n_frames):
    """Normalize and renumber exactly as ``run_tracking`` does before building.

    Both steps are global over the frames being tracked, so they must be applied
    to the whole (truncated) history at once -- normalizing per frame would
    rescale each frame's costs against a different range and silently change
    which merges the ``min_merge_cost``/``max_merge_cost`` gate admits.
    """
    merge_history = merge_history[merge_history[:, 4] < n_frames].copy()
    if len(merge_history) == 0:
        return merge_history

    costs = merge_history[:, 3]
    spread = costs.max() - costs.min()
    if spread > 0:
        merge_history[:, 3] = (costs - costs.min()) / spread
    else:
        merge_history[:, 3] = 0.0

    for idx in range(merge_history.shape[0]):
        max_node_id += 1
        c = merge_history[idx][2]
        merge_history[idx][2] = max_node_id
        later = merge_history[idx + 1 :, :3]
        later[later == c] = max_node_id

    return merge_history


def marker_overlaps(gt_frame, frag_frame):
    """Voxel counts of every (GT label, fragment) pair, plus GT label sizes.

    Only the GT voxels are visited. GT objects are a small fraction of a frame
    (CTC markers are a few hundred voxels each against ~96M in a DRO frame), so
    this is far cheaper than pairing up the full volume.
    """
    mask = gt_frame > 0
    gt_vals = gt_frame[mask].astype(np.int64)
    frag_vals = frag_frame[mask].astype(np.int64)

    marker_sizes = dict(
        zip(
            *(x.tolist() for x in np.unique(gt_vals, return_counts=True)),
            strict=True,
        )
    )

    # A single key per (marker, fragment) pair. `frag_vals` is a label image, so
    # its max bounds the fragment side of the key.
    stride = int(frag_vals.max()) + 1 if frag_vals.size else 1
    keys, counts = np.unique(gt_vals * stride + frag_vals, return_counts=True)

    overlaps = {}
    for key, count in zip(keys.tolist(), counts.tolist(), strict=True):
        marker, frag = divmod(key, stride)
        if frag == 0:
            continue  # background: contributes to no candidate
        overlaps.setdefault(frag, {})[marker] = count

    return overlaps, marker_sizes


def coordinate_sums(frag_frame, n_ids):
    """Summed voxel coordinates per fragment label, one row per spatial axis.

    Accumulated a slice of the leading axis at a time so the coordinate grids
    stay one rank below the frame -- materializing ``np.indices`` over a DRO
    volume would cost 2.3 GB to answer a question about a few thousand labels.

    Rank is taken from the frame, so a 3D frame gives (z, y, x) sums and a 2D
    one gives (y, x).
    """
    lead, *trailing = frag_frame.shape
    grids = (
        [
            grid.ravel().astype(np.float64)
            for grid in np.meshgrid(*(np.arange(n) for n in trailing), indexing="ij")
        ]
        if trailing
        else []
    )

    sums = np.zeros((frag_frame.ndim, n_ids), dtype=np.float64)
    for i in range(lead):
        plane = np.asarray(frag_frame[i]).ravel()
        sums[0] += np.bincount(plane, minlength=n_ids)[:n_ids] * i
        for axis, grid in enumerate(grids, start=1):
            sums[axis] += np.bincount(plane, weights=grid, minlength=n_ids)[:n_ids]
    return sums


def marker_centroids(gt_frame):
    """Centroid of every GT label, in voxel coordinates."""
    mask = gt_frame > 0
    if not mask.any():
        return {}
    coords = np.nonzero(mask)
    labels = gt_frame[mask].astype(np.int64)
    n = int(labels.max()) + 1
    counts = np.bincount(labels, minlength=n)
    out = {}
    sums = [
        np.bincount(labels, weights=axis.astype(np.float64), minlength=n)
        for axis in coords
    ]
    for marker in np.nonzero(counts)[0]:
        out[int(marker)] = tuple(float(s[marker] / counts[marker]) for s in sums)
    return out


def candidate_pool(frag_frame, merges, size_threshold, min_cost, max_cost):
    """Every node's size and coordinate sums, and which pools it belongs to.

    ``merges`` are this frame's rows only, already normalized and renumbered.
    The ``gated`` pool follows ``nodes_from_fragments`` step for step: the graph
    is seeded from the fragments as they stand at the first merge whose cost
    reaches ``min_cost`` (so merges below it are pre-applied, and their parts
    are not candidates), each later merge in ``[min_cost, max_cost]`` adds its
    node, and a frame where no merge reaches ``min_cost`` is seeded after all of
    them. Any node under ``size_threshold`` voxels is left out.

    Returns:
        (size, coord, pools, tree): node -> voxel count; node -> summed voxel
        coordinates (one entry per spatial axis); pool name -> set of nodes;
        and the ``(a, b, c)`` merges in order, for accumulating overlaps.
    """
    sizes = np.bincount(np.asarray(frag_frame).ravel())
    sizes[0] = 0  # background is not a candidate
    leaves = [int(i) for i in np.nonzero(sizes)[0]]
    sums = coordinate_sums(frag_frame, len(sizes))
    size = {n: int(sizes[n]) for n in leaves}
    coord = {n: sums[:, n].copy() for n in leaves}

    def admitted(node):
        return size.get(node, 0) > 0 and not (
            size_threshold and size[node] < size_threshold
        )

    zero = np.zeros(frag_frame.ndim)
    live = set(leaves)
    seeded = False
    gated = set()
    tree = []
    for a, b, c, cost, _ in merges:
        a, b, c = int(a), int(b), int(c)
        if cost >= min_cost and not seeded:
            seeded = True
            gated |= {n for n in live if admitted(n)}
        size[c] = size.get(a, 0) + size.get(b, 0)
        coord[c] = coord.get(a, zero) + coord.get(b, zero)
        tree.append((a, b, c))
        live.discard(a)
        live.discard(b)
        if size[c] > 0:
            live.add(c)
        if min_cost <= cost <= max_cost and admitted(c):
            gated.add(c)
    if not seeded:
        gated = {n for n in live if admitted(n)}

    pools = {
        "frag": set(leaves),
        "gated": gated,
        "ungated": set(leaves) | {c for _, _, c in tree if size[c] > 0},
    }
    return size, coord, pools, tree


def frame_detectability(
    gt_nodes,
    gt_frame,
    frag_frame,
    merges,
    size_threshold,
    min_cost,
    max_cost,
    scale,
    settings,
):
    """Per GT node: the best score and whether it is detected, in each pool.

    ``gt_nodes`` maps this frame's GT node ids to their stored positions;
    ``gt_frame`` is the GT mask labeled by node id (mask matchers only, else
    None). ``scale`` is the tracker's spatial voxel scale, one entry per axis.
    """
    scale = np.asarray(scale, dtype=np.float64)
    size, coord, pools, tree = candidate_pool(
        frag_frame, merges, size_threshold, min_cost, max_cost
    )

    def centroid(node):
        return coord[node] / size[node] * scale

    if settings["matcher"] == "point":
        return _point_scores(gt_nodes, size, pools, centroid, settings)
    return _mask_scores(
        gt_nodes, gt_frame, frag_frame, size, pools, tree, centroid, scale, settings
    )


def _mask_scores(
    gt_nodes, gt_frame, frag_frame, size, pools, tree, centroid, scale, settings
):
    overlaps, marker_sizes = marker_overlaps(gt_frame, frag_frame)
    for a, b, c in tree:
        combined = dict(overlaps.get(a, {}))
        for marker, count in overlaps.get(b, {}).items():
            combined[marker] = combined.get(marker, 0) + count
        if combined:
            overlaps[c] = combined
    by_marker = {}
    for node, counts in overlaps.items():
        for marker, count in counts.items():
            by_marker.setdefault(marker, []).append((node, count))
    gt_centroids = marker_centroids(gt_frame)

    if settings["matcher"] == "ctc":

        def score(count, marker_size, node_size):
            return count / marker_size

        def passes(value):
            return value > CTC_DETECTION_FRACTION
    else:
        threshold = settings["iou_threshold"]

        def score(count, marker_size, node_size):
            return count / (marker_size + node_size - count)

        def passes(value):
            return value >= threshold

    out = {}
    for marker in gt_nodes:
        marker_size = marker_sizes.get(marker, 0)
        best = dict.fromkeys(POOLS, 0.0)
        detected = dict.fromkeys(POOLS, False)
        # The *tightest* passing candidate, not the best-scoring one: under IoGT
        # the merge tree runs up to a single blob that covers every marker, so
        # "best" would name that blob for all of them and make the offset and
        # collision statistics meaningless.
        tight = None
        for node, count in by_marker.get(marker, []) if marker_size else []:
            value = score(count, marker_size, size[node])
            ok = passes(value)
            for pool in POOLS:
                if node in pools[pool]:
                    best[pool] = max(best[pool], value)
                    detected[pool] = detected[pool] or ok
            if (
                ok
                and node in pools["gated"]
                and (tight is None or size[node] < size[tight])
            ):
                tight = node
        offset = None
        if tight is not None:
            delta = centroid(tight) - np.asarray(gt_centroids[marker]) * scale
            offset = float(np.linalg.norm(delta))
        out[int(marker)] = {
            "size": int(marker_size),
            **best,
            "detected": detected,
            "tight_node": int(tight) if tight is not None else 0,
            "offset": offset,
            # Volume of the tightest detecting candidate, in voxels. Stored
            # absolutely so the over-merge threshold can be re-derived from a
            # finished run without re-scoring it.
            "tight_volume": int(size[tight]) if tight is not None else None,
            # The same over the GT mask's volume. CTC markers are often seeds,
            # not nucleus outlines, so this is well above 1 even when the
            # segmentation is perfect (~10 on DRO, ~140 on TRIC).
            "tight_size_ratio": size[tight] / marker_size
            if tight is not None
            else None,
        }
    return out


def _point_scores(gt_nodes, size, pools, centroid, settings):
    from scipy.spatial import cKDTree

    threshold = settings["point_threshold"]
    markers = list(gt_nodes)
    if not markers:
        return {}
    points = np.asarray([gt_nodes[m] for m in markers], dtype=np.float64)
    nearest = {}
    for pool in POOLS:
        nodes = sorted(pools[pool])
        if not nodes:
            nearest[pool] = None
            continue
        distances, index = cKDTree(np.asarray([centroid(n) for n in nodes])).query(
            points
        )
        nearest[pool] = (nodes, distances, index)

    out = {}
    for i, marker in enumerate(markers):
        entry = {"detected": {}}
        for pool in POOLS:
            if nearest[pool] is None:
                entry[pool] = None
                entry["detected"][pool] = False
                continue
            distance = float(nearest[pool][1][i])
            entry[pool] = distance
            # Inclusive, as traccuracy's KDTree distance query is.
            entry["detected"][pool] = distance <= threshold
        if entry["detected"]["gated"]:
            nodes, distances, index = nearest["gated"]
            entry["tight_node"] = int(nodes[index[i]])
            entry["offset"] = float(distances[i])
            # A point has no volume of its own, but the candidate does, so
            # over-merge works here as long as `cell_volume` is given -- and
            # this is exactly where it is needed, since sparse point GT hides
            # most fusions from `collisions`.
            entry["tight_volume"] = int(size[entry["tight_node"]])
        else:
            entry["tight_node"] = 0
            entry["offset"] = None
            entry["tight_volume"] = None
        entry["tight_size_ratio"] = None  # a point has no volume to compare to
        out[int(marker)] = entry
    return out


def load_gt(settings, n_frames):
    """GT node positions by frame, their axis names and scale, and the GT mask.

    Resolved as ``evaluate_tracks.gt_paths`` does: ``gt_tracks`` may be a bare
    geff or a motile-tracker export, and ``gt_seg`` may name an export to use
    its segmentation. Positions are read as stored (world units).

    Returns:
        (nodes_by_frame, pos_names, gt_scale, gt_seg): ``{t: {node: position}}``
        for t < n_frames, the spatial axis names, the geff's own axis scales
        (time first), and the opened GT mask array or None.
    """
    import geff
    import zarr

    from mhat.evaluation.evaluate_tracking import (
        find_geff_store,
        read_name_map_and_scale,
        resolve_geff_store,
    )

    store = resolve_geff_store(settings["gt_tracks"])
    name_map, gt_scale = read_name_map_and_scale(store.tracks)
    pos_names = list(name_map["pos"])
    graph, _ = geff.read(store.tracks)
    nodes_by_frame = {}
    for node, data in graph.nodes(data=True):
        t = int(data["time"])
        if t < n_frames:
            nodes_by_frame.setdefault(t, {})[int(node)] = tuple(
                float(data[name]) for name in pos_names
            )

    gt_seg = None
    if settings.get("gt_seg"):
        seg_path = Path(settings["gt_seg"])
        seg_store = find_geff_store(seg_path)
        if seg_store is not None:
            if seg_store.seg is None:
                raise FileNotFoundError(
                    f"gt_seg {seg_path} is a tracks store with no segmentation in it"
                )
            seg_path = seg_store.seg
        gt_seg = zarr.open(str(seg_path), mode="r")
    return nodes_by_frame, pos_names, gt_scale, gt_seg


def gt_mask_frame(gt_seg, t, frame_nodes, seg_path):
    """Frame ``t`` of the GT mask, with every label that is not one of this
    frame's GT nodes set to background, as ``remap_seg_to_track_ids`` drops
    labels with no node."""
    frame = np.array(gt_seg[t])  # a writable copy, in the store's own dtype
    keep = np.fromiter(frame_nodes, dtype=np.int64, count=len(frame_nodes))
    if frame.size and keep.size and not np.isin(keep, frame).any():
        raise ValueError(
            f"{seg_path} frame {t} holds none of that frame's GT node ids; it "
            f"must be labeled by geff node id, as convert_ctc_gt.py writes it."
        )
    frame[~np.isin(frame, keep)] = 0
    return frame


def evaluate(
    seg_dir,
    settings,
    n_frames=None,
    size_threshold=20,
    min_cost=0.0,
    max_cost=1.0,
):
    """Per-frame, per-GT-node detectability for one segmentation run."""
    import zarr

    from mhat.evaluation.evaluate_tracking import (
        check_positions_fit,
        resolve_geff_store,
    )
    from mhat.utils import get_axes_metadata, spatial_axis_names

    fragments = zarr.open(Path(seg_dir) / "data.zarr", "r")["fragments"]
    # The scale and axis names run_tracking would give this segmentation's
    # nodes: the fragments' own axes metadata, unit scale if there is none.
    axes = get_axes_metadata(fragments)
    if len(axes) != fragments.ndim:
        raise ValueError(
            f"{seg_dir} fragments are {fragments.ndim}D but their axes metadata "
            f"names {len(axes)} axes: {[a.get('name') for a in axes]}"
        )
    track_scale = [axis["scale"] for axis in axes]
    scale = tuple(track_scale[1:])
    print(
        f"  voxel scale ({', '.join(spatial_axis_names(axes))}) = {scale}", flush=True
    )
    total_frames = fragments.shape[0]
    n_frames = total_frames if n_frames is None else min(n_frames, total_frames)

    nodes_by_frame, pos_names, gt_scale, gt_seg = load_gt(settings, n_frames)
    # The same two checks the tracking eval makes between GT and prediction.
    if pos_names != list(spatial_axis_names(axes)):
        raise ValueError(
            f"Ground truth and segmentation disagree about their spatial axes: "
            f"{pos_names} vs {spatial_axis_names(axes)}."
        )
    # Same check as the tracking eval (evaluate_tracking.load_tracking_graphs):
    # the GT's positions must fit inside the movie, not agree with its declared
    # scale. The movie's extent is the fragments' shape times their scale.
    check_positions_fit(
        resolve_geff_store(settings["gt_tracks"]).tracks,
        (np.zeros(len(scale)), np.asarray(fragments.shape[1:]) * np.asarray(scale)),
        scale,
        f"the segmentation in {seg_dir}",
    )
    if not np.allclose(gt_scale[1:], track_scale[1:], rtol=1e-6, atol=0.0):
        print(
            f"Note: {settings['gt_tracks']} declares spatial scale {gt_scale[1:]} "
            f"and the segmentation's nodes would have {track_scale[1:]}; its "
            f"positions fit this movie, so they are world units in both.",
            flush=True,
        )

    merge_path = Path(seg_dir) / "merge_history.csv"
    merge_history = (
        load_merge_history(merge_path) if merge_path.is_file() else np.empty((0, 5))
    )

    # Same max-id convention as run_tracking: the largest *fragment* id over the
    # frames in play, which need not be the largest id in the merge history.
    max_node_id = max(int(fragments[t].max()) for t in range(n_frames))
    merge_history = prepare_merge_history(merge_history, max_node_id, n_frames)

    if gt_seg is not None and gt_seg.shape[0] < n_frames:
        raise ValueError(
            f"{settings['gt_seg']} has {gt_seg.shape[0]} frames, need {n_frames}"
        )

    per_frame = []
    for t in range(n_frames):
        frag_frame = np.asarray(fragments[t])
        frame_nodes = nodes_by_frame.get(t, {})
        gt_frame = None
        if gt_seg is not None:
            gt_frame = gt_mask_frame(gt_seg, t, frame_nodes, settings["gt_seg"])
            if gt_frame.shape != frag_frame.shape:
                raise ValueError(
                    f"frame {t}: GT {gt_frame.shape} != fragments {frag_frame.shape}"
                )
        merges = merge_history[merge_history[:, 4] == t] if len(merge_history) else []
        per_frame.append(
            frame_detectability(
                frame_nodes,
                gt_frame,
                frag_frame,
                merges,
                size_threshold,
                min_cost,
                max_cost,
                scale,
                settings,
            )
        )
        print(f"  frame {t}: {len(per_frame[-1])} GT nodes", flush=True)

    return per_frame


def _present(entries, key):
    """Every entry's ``key``, skipping entries that do not carry it."""
    return [e[key] for e in entries if e.get(key) is not None]


def _over_merge_counts(volumes, cell_volume, over_merge_ratio):
    """(threshold volume, nodes over it, why it could not be measured).

    Counted in whole cells, so it needs a cell volume. Without one the count is
    None, not 0 -- "no fusions found" and "not measured" must not look the same
    in a table whose tie-break reads this column.
    """
    if not len(volumes):
        return None, None, "nothing detected"
    if cell_volume is None:
        return (
            None,
            None,
            (
                "cell_volume not given (pass --cell-volume, in voxels; the GT mask "
                "is a seed marker on CTC-converted ground truth, so its volume "
                "cannot stand in for a cell's)"
            ),
        )
    threshold = float(over_merge_ratio) * float(cell_volume)
    return threshold, int((volumes > threshold).sum()), None


def summarize(per_frame, cell_volume=None, over_merge_ratio=DEFAULT_OVER_MERGE_RATIO):
    """Recall under each pool, plus collisions, offsets, and where losses sit.

    ``cell_volume`` is the volume of ONE cell, in voxels; a tight candidate
    bigger than ``over_merge_ratio`` of them is counted as fused with a
    neighbor. Without it the over-merge counts are ``None`` rather than
    guessed: the GT mask is a seed marker on every CTC-converted ground truth,
    so its volume is not a cell's and no threshold expressed against it
    transfers between datasets. ``gt_mask_volume_median`` is reported so a
    ground truth whose masks DO outline whole cells can be read straight off.
    """
    totals = dict.fromkeys(POOLS, 0)
    n = 0
    misses = []
    detected_entries = []
    collisions = []

    for t, frame in enumerate(per_frame):
        # Which candidate each detected node claimed. Two nodes naming the same
        # candidate means one object is covering both, so the tracker can link
        # at most one of them forward -- see the module docstring.
        claims = {}
        for marker, entry in frame.items():
            n += 1
            for pool in POOLS:
                if entry["detected"][pool]:
                    totals[pool] += 1
            if not entry["detected"]["gated"]:
                misses.append({"t": t, "marker": marker, **entry})
                continue
            detected_entries.append(entry)
            claims.setdefault(entry["tight_node"], []).append(marker)

        for node, markers in claims.items():
            if len(markers) > 1:
                collisions.append({"t": t, "node": node, "markers": markers})

    offsets = _present(detected_entries, "offset")
    size_ratios = _present(detected_entries, "tight_size_ratio")
    tight_volumes = _present(detected_entries, "tight_volume")
    # Truthiness, not `is not None`: a marker_size of 0 means no GT mask at all.
    gt_mask_volumes = [e["size"] for e in detected_entries if e.get("size")]

    n_collided = sum(len(c["markers"]) for c in collisions)
    offsets_arr = np.asarray(offsets)
    ratios_arr = np.asarray(size_ratios)
    volumes_arr = np.asarray(tight_volumes)

    over_merge_volume, n_over, unavailable = _over_merge_counts(
        volumes_arr, cell_volume, over_merge_ratio
    )

    return {
        "n_markers": n,
        "n_frames": len(per_frame),
        "recall": {pool: (totals[pool] / n if n else 0.0) for pool in POOLS},
        "detected": dict(totals),
        # A gated miss that `ungated` rescues is a filter problem; one it does
        # not rescue is a fragment-boundary problem. See the module docstring.
        "gated_misses_rescued_by_ungated": sum(
            1 for m in misses if m["detected"]["ungated"]
        ),
        "n_collisions": len(collisions),
        "n_markers_collided": n_collided,
        "collision_rate": n_collided / n if n else 0.0,
        "offset_mean": float(offsets_arr.mean()) if offsets else None,
        "offset_median": float(np.median(offsets_arr)) if offsets else None,
        "offset_p90": float(np.percentile(offsets_arr, 90)) if offsets else None,
        "size_ratio_median": float(np.median(ratios_arr)) if size_ratios else None,
        "size_ratio_p90": float(np.percentile(ratios_arr, 90)) if size_ratios else None,
        # Absolute candidate volumes, so a finished run can be re-thresholded
        # against a corrected cell_volume without being scored again.
        "tight_volume_median": (
            float(np.median(volumes_arr)) if tight_volumes else None
        ),
        "tight_volume_p90": (
            float(np.percentile(volumes_arr, 90)) if tight_volumes else None
        ),
        # Read this off when the GT masks outline whole cells (hand-drawn GT):
        # it is then the cell_volume to pass. On marker GT it is the seed size,
        # which is exactly why it cannot be used automatically.
        "gt_mask_volume_median": (
            float(np.median(gt_mask_volumes)) if gt_mask_volumes else None
        ),
        "cell_volume": cell_volume,
        "over_merge_ratio": over_merge_ratio,
        "over_merge_volume": over_merge_volume,
        "over_merge_unavailable": unavailable,
        "n_over_merged": n_over,
        "over_merge_rate": (
            n_over / len(tight_volumes) if n_over is not None else None
        ),
        "collisions": collisions,
        "misses": misses,
    }


def _near_miss(miss, matching):
    """A gated miss a small segmentation change could flip."""
    value = miss["gated"]
    if value is None:
        return False
    if matching["matcher"] == "ctc":
        return value > 0.3
    if matching["matcher"] == "iou":
        return value > 0.6 * matching["iou_threshold"]
    return value <= 1.5 * matching["point_threshold"]


def format_report(label, summary, criterion):
    lines = [
        f"Segmentation detectability: {label}",
        "=" * 78,
        describe_criterion(criterion),
        f"GT nodes over {summary['n_frames']} frames: {summary['n_markers']}",
        "",
        "Candidate pool                  detected    recall",
        "-" * 78,
    ]
    names = {
        "frag": "base fragments only",
        "gated": "tracker's pool (size+cost)",
        "ungated": "whole merge tree",
    }
    for pool in POOLS:
        lines.append(
            f"  {names[pool]:<30}{summary['detected'][pool]:>6}"
            f"{summary['recall'][pool]:>10.4f}"
        )

    lines += [
        "",
        "Is the detecting object the RIGHT object?",
        "-" * 78,
        (
            f"  GT nodes sharing a candidate with another GT node: "
            f"{summary['n_markers_collided']} in {summary['n_collisions']} blobs"
            f"  ({summary['collision_rate']:.4f})"
        ),
        "      each one is a link MaxParents(1) cannot make at any cost",
    ]
    if summary["offset_median"] is not None:
        lines.append(
            f"  candidate centroid offset (world units): median "
            f"{summary['offset_median']:.2f}, mean {summary['offset_mean']:.2f}, "
            f"p90 {summary['offset_p90']:.2f}"
        )
    if summary.get("tight_volume_median") is not None:
        lines.append(
            f"  candidate volume (voxels): median "
            f"{summary['tight_volume_median']:.0f}, "
            f"p90 {summary['tight_volume_p90']:.0f}"
        )
    if summary["size_ratio_median"] is not None:
        lines.append(
            f"  candidate volume / GT mask volume: median "
            f"{summary['size_ratio_median']:.1f}, p90 {summary['size_ratio_p90']:.1f}"
        )
    if summary.get("over_merge_rate") is not None:
        lines += [
            (
                f"  OVER-MERGED (> {summary['over_merge_ratio']:.2f} cells = "
                f"{summary['over_merge_volume']:.0f} voxels, i.e. fused with a "
                f"neighbor): {summary['n_over_merged']} "
                f"({summary['over_merge_rate']:.4f})"
            ),
            (
                "      unlike collisions above, this counts fusions with "
                "UNANNOTATED neighbors too"
            ),
        ]
    else:
        why = summary.get("over_merge_unavailable")
        lines.append(f"  OVER-MERGED: not measured -- {why}")
        if summary.get("gt_mask_volume_median") is not None:
            lines.append(
                f"      GT mask volume median is "
                f"{summary['gt_mask_volume_median']:.0f} voxels; if those masks "
                f"outline whole cells, that is the --cell-volume to pass"
            )

    n_miss = len(summary["misses"])
    lines += [
        "",
        f"Undetectable by the tracker's pool: {n_miss}",
        (
            f"  ... of which the ungated merge tree would rescue: "
            f"{summary['gated_misses_rescued_by_ungated']}"
            "   (filter problem, not segmentation)"
        ),
        (
            f"  ... genuinely absent from every union of fragments: "
            f"{n_miss - summary['gated_misses_rescued_by_ungated']}"
        ),
    ]

    if n_miss:
        by_frame = {}
        for miss in summary["misses"]:
            by_frame[miss["t"]] = by_frame.get(miss["t"], 0) + 1
        lines += ["", "Misses per frame:"]
        lines += [f"  t={t:<4}{count}" for t, count in sorted(by_frame.items())]

        near = [m for m in summary["misses"] if _near_miss(m, criterion["matching"])]
        lines += [
            "",
            (
                f"Near misses: {len(near)}"
                "   -- these are the ones a small segmentation change can flip"
            ),
        ]
    return "\n".join(lines)


def write_results(out_dir, label, per_frame, summary, criterion):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    report = format_report(label, summary, criterion)
    (out_dir / "detectability_report.txt").write_text(report + "\n")
    with open(out_dir / "detectability.json", "w") as handle:
        json.dump(
            {
                "label": label,
                "criterion": criterion,
                "summary": summary,
                # Keyed by GT node id as a string; JSON has no int keys.
                "per_frame": [
                    {str(k): v for k, v in frame.items()} for frame in per_frame
                ],
            },
            handle,
        )
    return report
