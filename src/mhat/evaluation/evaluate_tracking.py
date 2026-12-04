import re
from dataclasses import dataclass
from pathlib import Path

import dask.array as da
import geff
import networkx as nx
import numpy as np
import tifffile
import zarr
from funtracks.import_export import import_from_geff
from traccuracy import TrackingGraph, matchers, metrics, run_metrics
from traccuracy._tracking_graph import EdgeFlag, NodeFlag
from traccuracy.matchers._matched import Matched

from mhat.utils import spatial_axis_names


class F1AOGMMetrics(metrics.AOGMMetrics):
    """Detection F1, division F1 and AOGM, as reported in the Ultrack paper.

    Bergamaschi et al., Nat. Methods 2025 (doi:10.1038/s41592-025-02778-0),
    Methods, "Tracking evaluation metrics":

    - **AOGM** is the weighted error sum with the CTC weights (NS 5, FN 10,
      FP 1, FP edge 1, FN edge 1.5, wrong semantics 1). Note that traccuracy's
      plain ``AOGMMetrics`` (``"aogm"`` below) defaults every weight to 1.
    - **Detection F1** is ``2 TP / (2 TP + FP + FN)`` over the detections the
      matcher pairs up. Under the CTC matcher one prediction can cover k GT
      cells (a non-split); it is counted as 1 TP and k - 1 FN -- one cell found,
      the rest still needing a split -- so ``FN`` here is CTC's FN plus the NS
      count. Under a one-to-one matcher there are no non-splits and this is
      plain matched / unmatched counting.
    - **Division F1** is ``2 TP / (2 TP + FP + FN)`` over divisions, using
      traccuracy's division classification (frame buffer 0). A division with
      the right parent but wrong daughters counts as both an FP and an FN, which
      reproduces traccuracy's own ``Division F1``. traccuracy only classifies
      divisions under a one-to-one matching, so with the CTC matcher the
      non-split pairs are dropped first: a prediction that merges two GT
      daughters cannot be a correct division. NaN when neither graph divides.

    Works under both one-to-one and many-to-one matchers. With sparse GT the FP
    terms (and so F1 and AOGM) count unannotated true objects as errors.
    """

    def __init__(self) -> None:
        super().__init__(
            vertex_ns_weight=5,
            vertex_fp_weight=1,
            vertex_fn_weight=10,
            edge_fp_weight=1,
            edge_fn_weight=1.5,
            edge_ws_weight=1,
        )

    def _compute(
        self,
        data: Matched,
        relax_skips_gt: bool = False,
        relax_skips_pred: bool = False,
    ) -> dict[str, float]:
        # Division classification must run on unannotated copies: traccuracy
        # marks flags on the graphs in place, and a later "division" metric on
        # the original graphs would otherwise skip annotation and reuse these.
        division_counts = _division_counts(data)
        errors = super()._compute(data)

        ctc_tp = len(data.gt_graph.get_nodes_with_flag(NodeFlag.CTC_TRUE_POS))
        det_tp = ctc_tp + len(data.pred_graph.get_nodes_with_flag(NodeFlag.NON_SPLIT))
        det_fp = errors["fp_nodes"]
        det_fn = errors["fn_nodes"] + errors["ns_nodes"]

        div_tp = division_counts["tp"]
        div_fp = division_counts["fp"] + division_counts["wc"]
        div_fn = division_counts["fn"] + division_counts["wc"]

        return {
            "AOGM": errors["AOGM"],
            "Detection F1": _f1(det_tp, det_fp, det_fn),
            "Detection TP": det_tp,
            "Detection FP": det_fp,
            "Detection FN": det_fn,
            "Division F1": _f1(div_tp, div_fp, div_fn),
            "Division TP": div_tp,
            "Division FP": div_fp,
            "Division FN": div_fn,
            "Wrong Children Divisions": division_counts["wc"],
            "Total GT Divisions": division_counts["gt"],
            "Total Pred Divisions": division_counts["pred"],
            **{k: v for k, v in errors.items() if k != "AOGM"},
        }


def _f1(tp, fp, fn):
    """``2 TP / (2 TP + FP + FN)``; NaN when there is nothing to score."""
    denominator = 2 * tp + fp + fn
    return 2 * tp / denominator if denominator else np.nan


def _unannotated_copy(tracking_graph):
    """A copy of a TrackingGraph with every traccuracy flag stripped."""
    flags = {f.value for f in NodeFlag} | {f.value for f in EdgeFlag}
    graph = nx.DiGraph()
    graph.add_nodes_from(
        (n, {k: v for k, v in d.items() if k not in flags})
        for n, d in tracking_graph.graph.nodes(data=True)
    )
    graph.add_edges_from(
        (u, v, {k: x for k, x in d.items() if k not in flags})
        for u, v, d in tracking_graph.graph.edges(data=True)
    )
    return TrackingGraph(
        graph=graph,
        frame_key=tracking_graph.frame_key,
        label_key=tracking_graph.label_key,
        location_keys=tracking_graph.location_keys,
        validate=False,
    )


def _division_counts(matched):
    """traccuracy division TP/FP/FN/wrong-children counts on the one-to-one part
    of ``matched``'s mapping, computed on flag-free copies of its graphs."""
    one_to_one = [
        (gt, pred)
        for gt, pred in matched.mapping
        if len(matched.gt_pred_map[gt]) == 1 and len(matched.pred_gt_map[pred]) == 1
    ]
    copy = Matched(
        _unannotated_copy(matched.gt_graph),
        _unannotated_copy(matched.pred_graph),
        one_to_one,
        {"name": "one-to-one subset", "matching type": "one-to-one"},
    )
    result = metrics.DivisionMetrics()._compute(copy)["Frame Buffer 0"]
    return {
        "tp": result["True Positive Divisions"],
        "fp": result["False Positive Divisions"],
        "fn": result["False Negative Divisions"],
        "wc": result["Wrong Children Divisions"],
        "gt": result["Total GT Divisions"],
        "pred": result["Total Predicted Divisions"],
    }


metrics_dict = {
    "basic": metrics.BasicMetrics,
    "cca": metrics.CellCycleAccuracy,
    "complete_tracks": metrics.CompleteTracks,
    "aogm": metrics.AOGMMetrics,
    "ctc": metrics.CTCMetrics,
    "division": metrics.DivisionMetrics,
    "f1_aogm": F1AOGMMetrics,
    "track_overlap": metrics.TrackOverlapMetrics,
}

matchers_dict = {
    "point": matchers.PointMatcher,
    "point_to_seg": matchers.PointSegMatcher,
    "iou": matchers.IOUMatcher,
    "ctc": matchers.CTCMatcher,
}

# The one threshold key each matcher takes. `point_to_seg` and `ctc` take none:
# a point matches the label it falls in, and the CTC rule is fixed.
MATCHER_THRESHOLD_KEYS = {"point": "point_threshold", "iou": "iou_threshold"}

# Keys from before the thresholds were named for their matcher.
RETIRED_THRESHOLD_KEYS = {
    "match_threshold": "point_threshold",
    "threshold": "point_threshold",
}


def make_matcher(config):
    """The traccuracy matcher the eval config asks for.

    Each matcher has its own threshold key, valid only with it:
    ``point_threshold`` (``point``: the largest pred-to-GT distance that still
    matches, in the scaled position units; required) and ``iou_threshold``
    (``iou``: the smallest IoU that matches; optional, traccuracy's default is
    0.6). ``point_to_seg`` and ``ctc`` take no threshold. A threshold key set
    for a matcher that doesn't use it raises, so it can't be silently ignored.
    The ``iou`` matcher also takes an optional ``one_to_one``.
    """
    matcher = config["matcher"]
    for old, new in RETIRED_THRESHOLD_KEYS.items():
        if old in config:
            raise ValueError(
                f"The eval config key `{old}` was replaced by `{new}` "
                f'(for matcher = "point"); `iou_threshold` is the key for '
                f'matcher = "iou".'
            )
    own_key = MATCHER_THRESHOLD_KEYS.get(matcher)
    for key in MATCHER_THRESHOLD_KEYS.values():
        if key in config and key != own_key:
            uses = next(m for m, k in MATCHER_THRESHOLD_KEYS.items() if k == key)
            raise ValueError(
                f'`{key}` only applies to matcher = "{uses}", but matcher is '
                f'"{matcher}".'
                + (
                    f" Use `{own_key}`."
                    if own_key
                    else f' The "{matcher}" matcher takes no threshold.'
                )
            )
    if matcher == "point" and "point_threshold" not in config:
        raise ValueError(
            'matcher = "point" needs `point_threshold`, the largest '
            "distance between a predicted and a ground-truth point that still "
            "counts as a match."
        )
    if "one_to_one" in config and matcher != "iou":
        raise ValueError(
            f'`one_to_one` only applies to matcher = "iou", but matcher is "{matcher}".'
        )
    kwargs = {"threshold": config["point_threshold"]} if matcher == "point" else {}
    if matcher == "iou":
        # IOUMatcher also takes one_to_one: force a one-to-one mapping by linear
        # assignment on the thresholded IoUs (traccuracy's default is False).
        for key in ("iou_threshold", "one_to_one"):
            if key in config:
                kwargs[key] = config[key]
    return matchers_dict[matcher](**kwargs)


def upgrade_saved_eval_config(config):
    """A copy of a *saved* eval config with the old threshold keys renamed.

    Evaluations on disk were written when ``match_threshold`` / ``threshold``
    meant the point matcher's distance (or, for ``iou``, the IoU threshold).
    This lets tools that reload those records (viewers) read them. New evals
    don't go through it: ``make_matcher`` rejects the old keys.
    """
    config = dict(config)
    target = MATCHER_THRESHOLD_KEYS.get(config.get("matcher"))
    for old in RETIRED_THRESHOLD_KEYS:
        if old in config:
            value = config.pop(old)
            if target is not None:
                config.setdefault(target, value)
    return config


def build_node_id_lut(graph):
    """Lookup table from segmentation label (= graph node id) to ``track_id``.

    Segmentations in this pipeline are labeled by graph node id -- both
    ``pred_seg.zarr`` from run_tracking and ``correct_seg.zarr`` from
    from_ctc_to_geff -- which is the invariant funtracks relies on as well
    (``Tracks.get_pixels`` does ``segmentation[time] == node``).
    ``import_from_geff`` renumbers ``track_id``, so labels still need mapping
    before traccuracy, which matches on ``track_id``, sees them.

    Node ids are unique per node, so one table covers the whole movie rather
    than one per frame. It is indexed by label, so it is sized by the largest
    node id: under a megabyte even for a 230k-node graph. Labels with no node
    map to 0 and stay background.
    """
    max_node = max(graph.nodes(), default=0)
    max_track_id = max(
        (int(data["track_id"]) for _, data in graph.nodes(data=True)), default=0
    )
    dtype = np.promote_types(np.min_scalar_type(max_track_id), np.uint16)
    lut = np.zeros(int(max_node) + 1, dtype=dtype)
    for node, data in graph.nodes(data=True):
        lut[int(node)] = int(data["track_id"])
    return lut


def _apply_lut(block, lut, seg_path):
    """Map one block of labels through ``lut``, refusing out-of-range labels."""
    if block.size:
        highest = int(block.max())
        if highest >= lut.size:
            raise ValueError(
                f"Segmentation at {seg_path} holds label {highest}, which is not "
                f"a graph node id (largest is {lut.size - 1}). The segmentation "
                f"and its tracks store are out of step -- regenerate them."
            )
    return lut[block]


def remap_seg_to_track_ids(graph, seg_path):
    """Relabel a node-id-labeled segmentation to the graph's ``track_id``s.

    Reads the zarr a frame at a time and maps each through
    :func:`build_node_id_lut`, so peak memory is the returned array rather than
    the input plus a copy of it, and the cost is one pass per frame instead of
    one full-volume comparison per node.

    We load the segmentation here rather than letting ``import_from_geff`` do
    it, because funtracks validates the store by scaling every coordinate by
    its axis scale -- including ``time``, which is a frame index, not a physical
    coordinate. On a dataset with a real frame interval (DRO: 30 s/frame) it
    reads frame ``int(t / 30)`` and rejects a perfectly good segmentation. Note
    that ``t`` below is used directly as an index, never scaled.

    Returns an in-memory array; use :func:`remap_seg_to_track_ids_lazy` when the
    whole volume does not need to be resident (a full-resolution label volume is
    ~10 GB on a dataset the size of Fluo-N3DL-DRO).
    """
    lut = build_node_id_lut(graph)
    segmentation = zarr.open(str(seg_path), mode="r")
    remapped = np.zeros(segmentation.shape, dtype=lut.dtype)
    # Check the first two frames that have nodes: a store whose labels restart
    # from 0 in the second frame passes a first-frame check alone, while one
    # that matches in both is very unlikely to be off later.
    n_checked = 0
    for t in range(segmentation.shape[0]):
        frame = np.asarray(segmentation[t])
        if n_checked < 2:
            nodes_here = [n for n, d in graph.nodes(data=True) if int(d["time"]) == t]
            if nodes_here:
                _check_labeled_by_node_id(frame, nodes_here, seg_path, t)
                n_checked += 1
        remapped[t] = _apply_lut(frame, lut, seg_path)
    return remapped


def remap_seg_to_track_ids_lazy(graph, seg_path):
    """``remap_seg_to_track_ids`` as a lazy dask array, for viewing.

    The mapping is elementwise, so it applies per chunk and nothing beyond the
    chunks actually touched is ever read: pulling one z-slice of a 10 GB volume
    costs a few MB. Use this wherever the segmentation is displayed rather than
    measured -- napari pulls only the slice on screen.

    Unlike the eager version this cannot check the node-id convention up front,
    since that would mean reading a frame; a mislabeled store shows up as
    background instead of raising.
    """
    lut = build_node_id_lut(graph)
    return da.from_zarr(seg_path).map_blocks(
        _apply_lut, lut=lut, seg_path=seg_path, dtype=lut.dtype
    )


def _check_labeled_by_node_id(frame, nodes, seg_path, t, sample=5):
    """Fail loudly if a segmentation frame is not labeled by graph node id.

    Every node in a frame came from an object in that frame, so under the
    convention its node id must appear as a label.
    """
    missing = [n for n in nodes[:sample] if not np.any(frame == n)]
    if missing:
        raise ValueError(
            f"Segmentation at {seg_path} is not labeled by graph node id: "
            f"node ids {missing} have no pixels in frame {t}."
        )


def _slice_seg_jaccard(ref, pred):
    """Sum of CTC-SEG Jaccard scores over the reference objects in one 2D slice.

    For each reference label R (background 0 excluded), the predicted label S
    with the largest overlap is a match iff |R ∩ S| > 0.5 |R| (the CTC detection
    criterion, which at most one predicted label can satisfy). A matched pair
    contributes the Jaccard index J = |R ∩ S| / (|R| + |S| - |R ∩ S|);
    unmatched reference objects contribute 0.

    Returns (jaccard_sum, n_reference_objects).
    """
    jaccard_sum = 0.0
    ref_labels = np.unique(ref)
    ref_labels = ref_labels[ref_labels != 0]
    for rl in ref_labels:
        ref_mask = ref == rl
        ref_area = int(ref_mask.sum())
        overlap_pred = pred[ref_mask]
        overlap_pred = overlap_pred[overlap_pred != 0]
        if overlap_pred.size:
            vals, counts = np.unique(overlap_pred, return_counts=True)
            best = vals[np.argmax(counts)]
            inter = int(counts.max())
            if inter > 0.5 * ref_area:  # CTC detection criterion
                pred_area = int((pred == best).sum())
                union = ref_area + pred_area - inter
                jaccard_sum += inter / union
    return jaccard_sum, len(ref_labels)


def compute_ctc_seg(seg_gt_dir, pred_seg_path):
    """Compute the CTC SEG measure from sparse ``man_seg`` reference slices.

    The CTC segmentation ground truth (the ``SEG`` folder) is sparse: only a
    subset of objects/slices are pixel-accurately annotated, unlike the coarse
    ``TRA`` markers. For 3D data each file is a single annotated 2D z-slice
    named ``man_seg_{t}_{z}.tif``; for 2D data it is ``man_seg{t}.tif``. Each
    reference slice is scored against the matching slice of the predicted
    segmentation, and SEG is the mean Jaccard over all annotated reference
    objects.

    Args:
        seg_gt_dir: Path to the CTC ``SEG`` folder holding ``man_seg*.tif``.
        pred_seg_path: Path to ``pred_seg.zarr`` with axes (t, z, y, x) for 3D
            or (t, y, x) for 2D.

    Returns:
        The SEG score in [0, 1], or None if no reference slices were found.
    """
    seg_gt_dir = Path(seg_gt_dir)
    pred_seg = zarr.open(str(pred_seg_path), mode="r")

    # man_seg_{t}_{z}.tif (3D sparse slice) or man_seg{t}.tif (2D frame)
    pat_3d = re.compile(r"man_seg_(\d+)_(\d+)\.tif$")
    pat_2d = re.compile(r"man_seg_?(\d+)\.tif$")

    total_jaccard = 0.0
    total_objs = 0
    n_slices = 0
    for tif in sorted(seg_gt_dir.glob("man_seg*.tif")):
        m3 = pat_3d.search(tif.name)
        if m3 is not None:
            t, z = int(m3.group(1)), int(m3.group(2))
            pred_slice = np.asarray(pred_seg[t, z])
        else:
            m2 = pat_2d.search(tif.name)
            if m2 is None:
                continue
            t = int(m2.group(1))
            pred_slice = np.asarray(pred_seg[t])
        ref = tifffile.imread(tif)
        j_sum, n = _slice_seg_jaccard(ref, pred_slice)
        total_jaccard += j_sum
        total_objs += n
        n_slices += 1

    if n_slices == 0 or total_objs == 0:
        return None
    return total_jaccard / total_objs


# motile-tracker's geff export (funtracks ``export_to_geff``) writes a container
# rather than a bare geff: the geff in a ``tracks`` group and, when the tracks
# had a segmentation, that segmentation beside it as ``segmentation``.
EXPORT_TRACKS, EXPORT_SEG = "tracks", "segmentation"


@dataclass(frozen=True)
class GeffStore:
    """Where a tracks store's geff and segmentation are.

    Attributes:
        root: The store as the user names it: the geff itself, or the
            motile-tracker export container holding it. Its parent is the
            folder the ground truth belongs to.
        tracks: The geff.
        seg: The export's own segmentation, or None (a bare geff carries none;
            its segmentation, if any, is named separately).
        is_export: Whether ``root`` is a motile-tracker export container.
    """

    root: Path
    tracks: Path
    seg: Path | None
    is_export: bool


def _is_geff(path: Path) -> bool:
    return (path / "nodes").is_dir()


def find_geff_store(path) -> GeffStore | None:
    """The geff at ``path``, accepting a motile-tracker export as well.

    ``path`` is a bare geff (``correct_tracks.zarr`` as convert_ctc_gt.py
    writes it), a motile-tracker export container (``<name>.zarr/tracks`` plus
    ``<name>.zarr/segmentation``), or the ``tracks`` group inside one. Returns
    None if it is none of these.
    """
    path = Path(path)
    if path.name == EXPORT_TRACKS and _is_geff(path) and not _is_geff(path.parent):
        path = path.parent  # the tracks group of an export: use its container
    if _is_geff(path):
        return GeffStore(root=path, tracks=path, seg=None, is_export=False)
    if _is_geff(path / EXPORT_TRACKS):
        seg = path / EXPORT_SEG
        return GeffStore(
            root=path,
            tracks=path / EXPORT_TRACKS,
            seg=seg if seg.exists() else None,
            is_export=True,
        )
    return None


def resolve_geff_store(path) -> GeffStore:
    """``find_geff_store``, raising if ``path`` holds no geff."""
    store = find_geff_store(path)
    if store is None:
        raise FileNotFoundError(
            f"{path} is neither a geff (no nodes group) nor a motile-tracker "
            f"export (no {EXPORT_TRACKS}/nodes)"
        )
    return store


def read_name_map_and_scale(tracks_path: Path):
    """The funtracks ``node_name_map`` and axis scales for one geff store.

    funtracks derives dimensionality from the *caller's* map, never from the
    file: ``import_export/geff/_import.py`` counts how many of z/y/x appear in
    the map and sets ``ndims = that + 1``. So a hardcoded 3D map handed an
    honest 2D geff fails *silently* -- the rename loop is guarded by
    ``if source_key in node_props``, so the absent z is skipped without
    complaint while ``ndims`` stays 4, disagreeing with the length-3 scale
    derived from the same file's axes and surfacing far from the cause.

    The composite ``"pos"`` form funtracks also accepts is ndim-generic by
    construction, so building it from the store's own space axes keeps the map,
    the scale and the file in step whatever the rank.

    Note there is deliberately no ``"seg_id"`` entry. funtracks' docstring
    shows one, but adding it would make funtracks load the label array and
    attach a seg_id, which cuts against the design here: this module passes
    ``segmentation_path=None`` and does its own ``remap_seg_to_track_ids``, to
    dodge the funtracks bug that scales the *time* index by its axis scale (see
    the note in ``remap_seg_to_track_ids``). The label<->node-id convention
    stays owned by ``build_node_id_lut`` / ``remap_seg_to_track_ids``.

    Returns:
        (node_name_map, scale), where scale has one entry per axis in the file.
    """
    metadata = geff.GeffMetadata.read(tracks_path)
    axes = metadata.axes
    if axes is None:
        # No axes metadata at all: fall back to unit scale, with the rank taken
        # from which of z/y/x the store has as node properties. Hardcoding 3D
        # here would hand a 2D store the silent ndim mismatch described above.
        props = zarr.open(str(tracks_path), mode="r")["nodes/props"]
        spatial = [c for c in ("z", "y", "x") if c in props]
        if spatial not in (["y", "x"], ["z", "y", "x"]):
            raise ValueError(
                f"{tracks_path} has no axes metadata and its node properties "
                f"{list(props)} do not include y and x (optionally with z), so "
                f"its rank cannot be determined."
            )
        return (
            {"time": "time", "pos": spatial},
            [1.0] * (len(spatial) + 1),
        )

    node_name_map = {"time": "time", "pos": spatial_axis_names(axes)}
    # One entry per axis, not "per axis that happens to carry a scale" -- the
    # old comprehension silently shortened the list when one axis lacked a
    # scale, which then misaligned every position it was applied to.
    scale = [1.0 if a.scale is None else a.scale for a in axes]
    assert len(scale) == len(node_name_map["pos"]) + 1, (
        f"{tracks_path} has {len(axes)} axes but "
        f"{len(node_name_map['pos'])} of them are spatial: "
        f"{[a.name for a in axes]}"
    )
    return node_name_map, scale


# How far outside the movie a ground-truth position may still lie, in
# prediction voxels. Annotations do sit slightly outside: primary_nk_cells has a
# node at z = -0.35 um on a 2 um grid, a sixth of a voxel past the first slice.
POSITION_SLACK_VOXELS = 3.0


def world_field_of_view(pred_data_dir: Path, scale):
    """(low, high) world bounds of the movie the prediction was made on.

    Measured from ``pred_seg.zarr``, which has the raw's shape, so every object
    either graph can describe lies inside it. Returns None when the run has no
    segmentation -- the one case where the extent cannot be had from the run
    alone.
    """
    seg_path = Path(pred_data_dir) / "pred_seg.zarr"
    if not seg_path.exists():
        return None
    spatial_shape = zarr.open(str(seg_path), mode="r").shape[1:]  # drop time
    spatial_scale = np.asarray(scale[-len(spatial_shape) :], dtype=float)
    return np.zeros(len(spatial_shape)), (
        np.asarray(spatial_shape, dtype=float) * spatial_scale
    )


def check_gt_positions_in_view(gt_tracks_path: Path, pred_data_dir: Path, scale):
    """``check_positions_fit`` against the field of view of one tracking run."""
    bounds = world_field_of_view(pred_data_dir, scale)
    if bounds is None:
        print(
            f"Note: {pred_data_dir} has no pred_seg.zarr, so the movie's extent "
            f"is unknown and the ground truth's positions cannot be checked "
            f"against it."
        )
        return
    check_positions_fit(
        gt_tracks_path, bounds, scale, f"the prediction in {pred_data_dir}"
    )


def check_positions_fit(gt_tracks_path: Path, bounds, scale, measured):
    """Raise unless the ground truth's positions can be world units on this movie.

    Positions are matched as stored, so what has to hold is that both graphs are
    in the same units on the same movie. That is NOT the same claim as "both
    stores declare the same voxel size", which is what this used to check:

    - Equal scales are not necessary. A ground truth annotated on a 2.8 um z
      grid and scored against a 0.7 um run of the same sample declares a
      different scale while its positions are the same world micrometers
      (NC281-high-resT's ``_highz`` runs). The old check refused that outright,
      which is why an ``allow_gt_scale_mismatch`` opt-out had to exist.
    - Equal scales are not sufficient. ``get_axes_metadata`` hands a zarr with
      no axes metadata unit scale, so a segmentation without axes gives a
      prediction declaring 1.0 -- against which a ground truth storing voxel
      indices and declaring 1.0 passes, and is matched in the wrong units.

    What is checked instead is the positions themselves: they must fit inside
    the movie. A ground truth storing voxel indices overshoots on any axis whose
    voxel is under one world unit -- every micrometer-per-pixel axis in this
    repo -- and one belonging to a larger movie overshoots too. The declared
    scales are reported by the caller either way, so a cross-grid comparison
    still says so in the log.

    The limitation worth knowing: positions that are uniformly too SMALL fit
    inside the movie and pass. Voxel indices on a movie whose every axis is
    coarser than one world unit would be such a case. No dataset here is in that
    regime (every xy axis is sub-micrometer), and the store-level check --
    ``logs/gt_scale_fix/audit_gt_scale.py``, which compares each ground truth's
    declared scale with its dataset's ``raw.toml`` -- covers it from the other
    side.

    ``bounds`` is (low, high) per spatial axis, in world units, and ``measured``
    names what they were taken from, for the message. Skipped, with a note, when
    the ground truth's axes carry no position range (older stores). Never
    "repaired" by deleting a store: a hand annotation can be the only copy of
    itself.
    """
    axes = [
        a
        for a in (geff.GeffMetadata.read(gt_tracks_path).axes or [])
        if a.type != "time"
    ]
    lows = [a.min for a in axes]
    highs = [a.max for a in axes]
    if not axes or any(v is None for v in (*lows, *highs)):
        print(
            f"Note: {gt_tracks_path} records no position range on its axes, so "
            f"its positions cannot be checked against the prediction's movie."
        )
        return
    low, high = bounds
    slack = POSITION_SLACK_VOXELS * np.asarray(scale[-len(low) :], dtype=float)
    gt_low = np.asarray(lows, dtype=float)
    gt_high = np.asarray(highs, dtype=float)
    outside = (gt_low < low - slack) | (gt_high > high + slack)
    if not outside.any():
        return
    rows = "\n".join(
        f"    {axis.name}: ground truth {lo:.6g}..{hi:.6g}, movie 0..{top:.6g}"
        f"{'   <-- outside' if bad else ''}"
        for axis, lo, hi, top, bad in zip(
            axes, gt_low, gt_high, high, outside, strict=True
        )
    )
    raise ValueError(
        f"{gt_tracks_path} stores positions that do not fit the movie "
        f"{measured} was made on:\n{rows}\n"
        f"Positions are matched as stored, in world units, so a ground truth "
        f"that does not fit is in other units (voxel indices rather than world) "
        f"or belongs to another movie. Repair the store in place -- never delete "
        f"it, it can be the only copy of its annotations."
    )


def load_tracking_graphs(
    config,
    gt_tracks_path: Path,
    gt_seg_path: Path | None,
    pred_data_dir: Path,
):
    """Load GT and predicted tracks (with segmentations) as traccuracy graphs.

    Shared by ``evaluate_tracking`` and the post-evaluation diagnostics so both
    see exactly the same graphs, positions and scale.

    Args:
        config (dict): Evaluation configuration dictionary.
        gt_tracks_path (Path): Ground-truth tracks geff.
        gt_seg_path (Path | None): Ground-truth segmentation, labeled by geff
            node id, or None.
        pred_data_dir (Path): Tracking run directory holding
            ``pred_tracks.zarr`` and, optionally, ``pred_seg.zarr``.

    Returns:
        results (dict): Dictionary of metric results.
    """

    # Validate the config before the (slow) graph and segmentation loads, so a
    # typo costs seconds rather than the full load time.
    if "matcher" not in config:
        raise ValueError(
            "The eval config must set `matcher` explicitly "
            f"({list(matchers_dict)}). There is no default."
        )
    matcher = config["matcher"]
    if matcher not in matchers_dict:
        raise ValueError(
            f"Invalid matcher specified: {matcher}\n"
            f"Valid matchers are: {list(matchers_dict)}"
        )
    metrics = config.get("metrics", ["basic", "track_overlap"])
    for metric in metrics:
        if metric not in metrics_dict:
            raise ValueError(
                f"Invalid metric specified: {metric}\n"
                f"Valid metrics are: {list(metrics_dict)}"
            )
    make_matcher(config)  # checks the threshold keys now, with the rest

    # Each store's name map is built from its own metadata, so a GT/pred axis
    # divergence fails loudly here rather than silently mis-mapping one of them
    # against the other's axes.
    gt_tracks_path = Path(gt_tracks_path)
    pred_tracks_path = pred_data_dir / "pred_tracks.zarr"
    gt_name_map, gt_own_scale = read_name_map_and_scale(gt_tracks_path)
    pred_name_map, scale = read_name_map_and_scale(pred_tracks_path)
    if gt_name_map["pos"] != pred_name_map["pos"]:
        raise ValueError(
            f"Ground truth and prediction disagree about their spatial axes: "
            f"{gt_name_map['pos']} vs {pred_name_map['pos']}. Matching them "
            f"would compare different coordinates against each other."
        )

    # Node positions are matched as stored, in world units; neither store's
    # scale is applied to them (funtracks' `scale` only affects segmentations,
    # which are loaded separately here), and the prediction's scale is what is
    # passed along. So what has to hold is that both are in the same units on
    # the same movie -- checked on the positions, not on the declared scales.
    check_gt_positions_in_view(gt_tracks_path, pred_data_dir, scale)
    if not np.allclose(gt_own_scale[1:], scale[1:], rtol=1e-6, atol=0.0):
        print(
            f"Note: {gt_tracks_path} declares spatial scale {gt_own_scale[1:]} "
            f"and the prediction declares {scale[1:]}, so this scores a ground "
            f"truth across grids (e.g. a sparse-z annotation against a dense-z "
            f"run). Its positions fit this movie, so they are world units in "
            f"both and the matching is right."
        )

    # Segmentations are loaded by remap_seg_to_track_ids, not funtracks -- see
    # the note there about funtracks scaling the time index.
    gt_tracks = import_from_geff(
        gt_tracks_path,
        node_name_map=gt_name_map,
        segmentation_path=None,
        scale=scale,
    )

    if gt_seg_path is not None:
        gt_seg = remap_seg_to_track_ids(gt_tracks.graph, gt_seg_path)
    else:
        gt_seg = None

    gt_graph = TrackingGraph(
        graph=gt_tracks.graph,
        frame_key="time",
        label_key="track_id",
        location_keys="pos",
        segmentation=gt_seg,
    )

    pred_seg_path = pred_data_dir / "pred_seg.zarr"
    pred_seg_path = pred_seg_path if pred_seg_path.exists() else None
    pred_tracks = import_from_geff(
        pred_tracks_path,
        node_name_map=pred_name_map,
        segmentation_path=None,
        scale=scale,
    )

    if pred_seg_path is not None:
        pred_seg = remap_seg_to_track_ids(pred_tracks.graph, pred_seg_path)
    else:
        pred_seg = None

    pred_graph = TrackingGraph(
        graph=pred_tracks.graph,
        frame_key="time",
        label_key="track_id",
        location_keys="pos",
        segmentation=pred_seg,
    )

    return gt_graph, pred_graph, scale


def evaluate_tracking(
    config,
    gt_tracks_path: Path,
    gt_seg_path: Path | None,
    pred_data_dir: Path,
    return_matched: bool = False,
):
    """Calculate metrics for linked tracks by comparing to ground truth.

    Args:
        config (dict): Evaluation configuration dictionary.
        gt_tracks_path (Path): Ground-truth tracks geff.
        gt_seg_path (Path | None): Ground-truth segmentation, labeled by geff
            node id, or None.
        pred_data_dir (Path): Tracking run directory holding
            ``pred_tracks.zarr`` and, optionally, ``pred_seg.zarr``.
        return_matched (bool): If True, also return the traccuracy ``Matched``
            object so callers can run further diagnostics without re-matching.

    Returns:
        results (dict): Dictionary of metric results, or (results, matched) if
        ``return_matched`` is True.
    """
    gt_graph, pred_graph, _ = load_tracking_graphs(
        config, gt_tracks_path, gt_seg_path, pred_data_dir
    )

    # match_threshold = config.get("match_threshold", 5.0)
    metrics = config.get("metrics", ["basic", "track_overlap"])

    # Check that the specified metrics are valid
    for metric in metrics:
        if metric not in metrics_dict:
            raise ValueError(
                f"Invalid metric specified: {metric}\n"
                f"Valid metrics are: {list(metrics_dict.keys())}"
            )

    results, matched = run_metrics(
        gt_graph,
        pred_graph,
        matcher=make_matcher(config),
        metrics=[metrics_dict[m]() for m in metrics],
    )

    # The CTC SEG measure uses the sparse `SEG` ground truth folder, not the
    # coarse `TRA` markers loaded here, so it is computed separately by the
    # caller (see compute_ctc_seg / run_evaluation).
    if return_matched:
        return results, matched
    return results


def match_tracking(
    config, gt_tracks_path: Path, gt_seg_path: Path | None, pred_data_dir: Path
):
    """Load the graphs and run only the matcher, returning the Matched object.

    Used by the standalone diagnostic scripts, which need the matching but not
    the metrics.
    """
    gt_graph, pred_graph, _ = load_tracking_graphs(
        config, gt_tracks_path, gt_seg_path, pred_data_dir
    )
    return make_matcher(config).compute_mapping(gt_graph, pred_graph)
