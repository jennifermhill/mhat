"""Combine the ground truths of two channels of one movie into the merged movie's GT.

For two-color data whose merged raw (e.g. ``data/NC281-high-resT/00_train_t10.zarr``)
is a weighted sum of the two channel raws, each channel annotated separately. Every
node of either channel becomes one node of the combined GT with a new id (= its label
in the combined seg). Where the two channels' masks collide, the automatic decision is
provisional and written out for manual curation:

- The weights of the merge are recovered from the raws, merged ~ a green + b red + c
  (least squares on sampled voxels; refuses a merge that is not linear in the
  channels). A channel's *contribution* at a voxel is its weight times its signal
  above background (background = median outside every mask of frame 0).
- Contested voxel: inside both a green and a red object. It goes to the channel that
  contributes more at that voxel.
- No node is ever dropped, however much two masks overlap: on NC281-high-resT
  01_train_t10 every suspected duplicate (one nucleus annotated in both channels)
  was, on curation, two cells. A node whose whole mask goes to the other channel is
  kept and reported in ``nodes_without_mask``.
- A node that lost contested voxels is placed at the centroid of what it kept, so
  every position is its mask's centroid (as motile-tracker sets it on an edit).
- Nodes are mapped to their channel's labels by position, never by id.

Output, in ``out_dir``: ``correct_tracks.zarr`` + ``correct_seg.zarr`` (the combined
GT), ``combine_summary.json``, and ``collisions/``: ``collisions_tracks.zarr`` holding
every node with a contested voxel, their in- and out-edges and the nodes at the other
end of those edges (``role`` = "context"), with ids equal to the combined GT's and
their original channel positions, plus ``collisions_seg_green.zarr`` /
``collisions_seg_red.zarr``, the original, unresolved channel masks of those nodes
labeled with the same ids, and ``collision_review.csv``, the pairs worth curating (see
``write_review``).
"""

from __future__ import annotations

import csv
import json
import shutil
from pathlib import Path

import geff
import networkx as nx
import numpy as np
import zarr
from motile_toolbox.visualization.napari_utils import assign_tracklet_ids
from scipy import ndimage

from mhat.evaluation.dataset_descriptors import label_at_position, read_tracks
from mhat.evaluation.evaluate_tracking import resolve_geff_store
from mhat.tracking.gt_subsets import source_axis_kwargs
from mhat.utils import get_axes_metadata

CHANNELS = ("green", "red")
NO_COLLISION = {
    "partner_id": 0,
    "overlap_voxels": 0,
    "iou": 0.0,
    "contribution": np.nan,
    "partner_contribution": np.nan,
}
# A contested pair goes into collision_review.csv when a node lost its whole mask or
# kept less than REVIEW_KEPT of it, when at least REVIEW_STRAY of a node's mask is cut
# off its main piece, or when the overlap covers REVIEW_OVERLAP of the smaller mask.
REVIEW_KEPT, REVIEW_STRAY, REVIEW_OVERLAP = 0.5, 0.1, 0.5


def fit_merge(
    green_raw, red_raw, merged_raw, n_frames=6, n_voxels=20000, max_residual_std=5.0
):
    """Least-squares (a, b, c) of merged = a green + b red + c, and the residual."""
    T = merged_raw.shape[0]
    X, y = [], []
    for t in np.unique(np.linspace(0, T - 1, n_frames).round().astype(int)):
        g = np.asarray(green_raw[t, 0], float).ravel()
        r = np.asarray(red_raw[t, 0], float).ravel()
        m = np.asarray(merged_raw[t, 0], float).ravel()
        rng = np.random.default_rng(int(t))
        sel = rng.choice(m.size, min(n_voxels, m.size), replace=False)
        X.append(np.stack([g[sel], r[sel], np.ones(sel.size)], 1))
        y.append(m[sel])
    X, y = np.concatenate(X), np.concatenate(y)
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    res = y - X @ coef
    fit = {
        "green": float(coef[0]),
        "red": float(coef[1]),
        "offset": float(coef[2]),
        "residual_std": float(res.std()),
        "residual_max": float(np.abs(res).max()),
    }
    if fit["residual_std"] > max_residual_std:
        raise ValueError(
            f"the merged raw is not a linear combination of the channels: {fit}"
        )
    return fit


def grid_scale(merged, names, gt_scale, echo=print):
    """Voxel size of the movie these annotations live on, as ``names`` orders it.

    Every geometric use of a scale here -- looking a world position up in a mask,
    turning a mask's voxel centroid back into a world position, placing a review
    row on napari's z slider -- is about the voxel grid, so it must come from the
    grid, not from what the ground truth declares. The two usually agree, but a
    geff's declared scale is only a declaration: a GT re-exported by an
    annotation tool can lose it (``primary_nk_cells/01_cells`` declared 1.0 on
    every axis while storing micrometers) and a GT copied to another movie keeps
    the old one. Either way the positions stay world units and stay right, while
    the declaration sends the lookup to the wrong voxels -- silently, because
    ``label_at_position`` clips into range and then falls back to a neighborhood
    vote, so the mapping report comes back plausible and wrong.

    Falls back to the ground truth's declaration only when the raw records no
    axes at all, which is the one case where there is nothing better. That case
    is read off ``attrs`` directly: ``get_axes_metadata`` answers a raw with no
    metadata with unit-scale defaults, which here would be a silent 1.0 rather
    than a fallback.
    """
    if merged.attrs.get("axes") is None:
        echo(
            "WARNING: the merged raw records no axes metadata; falling back to "
            f"the ground truth's declared scale {[float(s) for s in gt_scale]}."
        )
        return np.asarray(gt_scale, dtype=float)
    axes = [a for a in get_axes_metadata(merged) if a.get("type") != "time"]
    axes = [a for a in axes if a.get("name") in set(names)]
    if len(axes) != len(names):
        echo(
            f"WARNING: the merged raw names spatial axes "
            f"{[a.get('name') for a in axes]}, the ground truth {list(names)}; "
            f"falling back to the ground truth's declared scale {list(gt_scale)}."
        )
        return np.asarray(gt_scale, dtype=float)
    by_name = {a["name"]: float(a["scale"]) for a in axes}
    scale = np.array([by_name[n] for n in names], dtype=float)
    if not np.allclose(scale, gt_scale, rtol=1e-6, atol=0.0):
        echo(
            f"NOTE: the channel ground truths declare spatial scale "
            f"{[float(s) for s in gt_scale]}, which their positions are not in. "
            f"Using the merged raw's grid scale {list(scale)} for every voxel "
            f"lookup and for the combined GT's axes."
        )
    return scale


def map_nodes_to_labels(graph, names, scale, seg):
    """(t, label) -> node by position, plus a report of the mapping."""
    by_time = {}
    for n, d in graph.nodes(data=True):
        by_time.setdefault(int(d["time"]), []).append(n)
    label_node = {}
    report = dict.fromkeys(
        (
            "center",
            "neighborhood",
            "miss",
            "label_differs_from_id",
            "label_shared",
            "labels_without_node",
        ),
        0,
    )
    for t in range(seg.shape[0]):
        frame = np.asarray(seg[t])
        for n in by_time.get(t, ()):
            pos = [float(graph.nodes[n][k]) for k in names]
            lab, how = label_at_position(frame, pos, scale)
            report[how] += 1
            if not lab:
                continue
            report["label_differs_from_id"] += lab != n
            if (t, lab) in label_node:
                report["label_shared"] += 1
                continue
            label_node[(t, lab)] = n
        labs = np.unique(frame[frame != 0]).tolist()
        report["labels_without_node"] += sum((t, lab) not in label_node for lab in labs)
    return label_node, report


def _contributions(raws, fit, bg, t):
    return {c: fit[c] * (np.asarray(raws[c][t, 0], float) - bg[c]) for c in CHANNELS}


def find_pairs(segs, raws, fit, bg, label_node):
    """Every overlapping green-red node pair."""
    pairs = []
    for t in range(segs["green"].shape[0]):
        a, b = np.asarray(segs["green"][t]), np.asarray(segs["red"][t])
        both = (a != 0) & (b != 0)
        if not both.any():
            continue
        con = _contributions(raws, fit, bg, t)
        sizes = {}
        for c, frame in (("green", a), ("red", b)):
            labs, counts = np.unique(frame[frame != 0], return_counts=True)
            sizes[c] = dict(zip(labs.tolist(), counts.tolist(), strict=True))
        idx = np.nonzero(both)
        ab = np.stack([a[idx], b[idx]])
        pq, cnt = np.unique(ab, axis=1, return_counts=True)
        for (p, q), n in zip(pq.T.tolist(), cnt.tolist(), strict=True):
            gn, rn = label_node["green"].get((t, p)), label_node["red"].get((t, q))
            if gn is None or rn is None:
                continue  # a label without a node is not part of the GT
            iou = n / (sizes["green"][p] + sizes["red"][q] - n)
            g_sig = float(con["green"][a == p].mean())
            r_sig = float(con["red"][b == q].mean())
            here = (ab[0] == p) & (ab[1] == q)
            pairs.append(
                {
                    "t": t,
                    "green_node": gn,
                    "red_node": rn,
                    "overlap_voxels": n,
                    "iou": float(iou),
                    "green_size": sizes["green"][p],
                    "red_size": sizes["red"][q],
                    "center_voxel": [round(float(i[here].mean())) for i in idx],
                    "green_contribution": g_sig,
                    "red_contribution": r_sig,
                }
            )
    return pairs


def assign_ids(graphs, pairs):
    """New ids 1..N, green nodes first."""
    new_id = {}
    for c in CHANNELS:
        for n in sorted(graphs[c].nodes):
            new_id[(c, n)] = len(new_id) + 1
    for p in pairs:
        p["green_id"] = new_id[("green", p["green_node"])]
        p["red_id"] = new_id[("red", p["red_node"])]
    return new_id


def collision_nodes(pairs, graphs):
    """Per colliding (channel, node): its main pair (largest overlap); and the
    context nodes, the other ends of their edges."""
    collision = {}
    for p in sorted(pairs, key=lambda p: -p["overlap_voxels"]):
        for c, other in (("green", "red"), ("red", "green")):
            collision.setdefault(
                (c, p[f"{c}_node"]),
                {
                    "partner_id": p[f"{other}_id"],
                    "overlap_voxels": p["overlap_voxels"],
                    "iou": p["iou"],
                    "contribution": p[f"{c}_contribution"],
                    "partner_contribution": p[f"{other}_contribution"],
                },
            )
    context = set()
    for c, n in collision:
        context.update((c, m) for m in graphs[c].predecessors(n))
        context.update((c, m) for m in graphs[c].successors(n))
    return collision, context - set(collision)


def _new_labels(path, shape):
    return zarr.open(
        str(path), mode="w", shape=shape, chunks=(1, *shape[1:]), dtype=np.uint32
    )


def _final_mask(mask, scale):
    """(voxels, voxels off the largest piece, world centroid or None) of one mask."""
    idx = np.nonzero(mask)
    kept = idx[0].size
    if not kept:
        return 0, 0, None
    box = tuple(slice(i.min(), i.max() + 1) for i in idx)
    lab, pieces = ndimage.label(mask[box])
    stray = kept - int(np.bincount(lab[lab != 0]).max()) if pieces > 1 else 0
    return kept, stray, np.array([i.mean() for i in idx]) * scale


def write_segs(
    segs, raws, fit, bg, label_node, new_id, collided, shown, scale, out_dir, echo
):
    """The combined seg (contested voxels resolved) and the two unresolved collision
    segs (only the ``shown`` nodes). Returns the number of contested voxels and, per
    ``collided`` (channel, node), what it kept: ``_final_mask``'s tuple."""
    shape = segs["green"].shape
    out = _new_labels(out_dir / "correct_seg.zarr", shape)
    coll = {
        c: _new_labels(out_dir / "collisions" / f"collisions_seg_{c}.zarr", shape)
        for c in CHANNELS
    }
    by_time = {c: {} for c in CHANNELS}
    for c in CHANNELS:
        for (t, lab), n in label_node[c].items():
            by_time[c].setdefault(t, []).append((lab, n))
    contested, final = 0, {}
    for t in range(shape[0]):
        frames = {c: np.asarray(segs[c][t]) for c in CHANNELS}
        luts = {}
        for c in CHANNELS:
            luts[c] = np.zeros(int(frames[c].max()) + 1, np.uint32)
            coll_lut = np.zeros_like(luts[c])
            for lab, n in by_time[c].get(t, ()):
                luts[c][lab] = new_id[(c, n)]
                if (c, n) in shown:
                    coll_lut[lab] = new_id[(c, n)]
            coll[c][t] = coll_lut[frames[c]]
        a, b = frames["green"], frames["red"]
        new, rv = luts["green"][a], luts["red"][b]
        both = (a != 0) & (b != 0)
        contested += int(both.sum())
        red_wins = np.zeros_like(both)
        if both.any():
            con = _contributions(raws, fit, bg, t)
            red_wins = both & (con["red"] > con["green"])
        take_red = (rv != 0) & ((new == 0) | red_wins)
        new[take_red] = rv[take_red]
        out[t] = new
        final |= {
            (c, n): _final_mask(new == new_id[(c, n)], scale)
            for c in CHANNELS
            for _, n in by_time[c].get(t, ())
            if (c, n) in collided
        }
        echo(f"frame {t}: {len(np.unique(new)) - 1} objects")
    return contested, final


def _node_attrs(graphs, names, key, i):
    c, n = key
    d = graphs[c].nodes[n]
    attrs = {k: float(d[k]) for k in names}
    return {
        "time": int(d["time"]),
        **attrs,
        "seg_id": i,
        "channel": c,
        "source_node_id": int(n),
    }


def combined_graph(graphs, names, new_id, final):
    """The combined graph; a collided node that kept voxels sits at their centroid."""
    g = nx.DiGraph()
    for c in CHANNELS:
        for n in graphs[c].nodes:
            i = new_id[(c, n)]
            attrs = _node_attrs(graphs, names, (c, n), i)
            centroid = final.get((c, n), (0, 0, None))[2]
            if centroid is not None:
                attrs.update(zip(names, centroid.tolist(), strict=True))
            g.add_node(i, **attrs)
        for u, v in graphs[c].edges():
            g.add_edge(new_id[(c, u)], new_id[(c, v)])
    g, _, _ = assign_tracklet_ids(g)
    return g


def collisions_graph(graphs, names, new_id, collision, context):
    g = nx.DiGraph()
    for key in sorted(collision) + sorted(context):
        i = new_id[key]
        g.add_node(
            i,
            **_node_attrs(graphs, names, key, i),
            role="collision" if key in collision else "context",
            **collision.get(key, NO_COLLISION),
        )
    for c, n in collision:
        for u, v in [*graphs[c].in_edges(n), *graphs[c].out_edges(n)]:
            g.add_edge(new_id[(c, u)], new_id[(c, v)])
    return g


def _review_reasons(p, final):
    """(reasons, whether a node lost its whole mask, overlap / smaller mask)."""
    reasons, lost = [], False
    for c in CHANNELS:
        kept, stray, _ = final[(c, p[f"{c}_node"])]
        size = p[f"{c}_size"]
        if kept == 0:
            reasons.append(f"{c} lost its whole mask")
            lost = True
        elif kept / size < REVIEW_KEPT:
            reasons.append(f"{c} keeps {kept / size:.0%}")
        if stray / size >= REVIEW_STRAY:
            reasons.append(f"{c} split")
    of_smaller = p["overlap_voxels"] / min(p["green_size"], p["red_size"])
    if of_smaller >= REVIEW_OVERLAP:
        reasons.append("large overlap")
    return reasons, lost, of_smaller


def write_review(path, pairs, final, names, scale):
    """The contested pairs worth curating (thresholds ``REVIEW_*``), nodes that lost
    their whole mask first, then by overlap / smaller mask. Positions are the center
    of the overlap in voxels; ``z_napari`` is z on napari's slider when its step is
    1 world unit (a layer with unit z scale is open), ``z_voxel`` the slice index.
    Returns the number of rows."""
    rows = []
    for p in pairs:
        reasons, lost, of_smaller = _review_reasons(p, final)
        if not reasons:
            continue
        center = dict(zip(names, p["center_voxel"], strict=True))
        row = {"reason": "; ".join(reasons), "t": p["t"]}
        if "z" in center:
            row["z_napari"] = round(center["z"] * scale[names.index("z")])
        row |= {f"{k}_px": center[k] for k in names if k != "z"}
        row |= {
            "green_id": p["green_id"],
            "red_id": p["red_id"],
            "iou": round(p["iou"], 4),
            "overlap_voxels": p["overlap_voxels"],
            "overlap_of_smaller": round(of_smaller, 4),
        }
        for c in CHANNELS:
            kept, stray, _ = final[(c, p[f"{c}_node"])]
            row |= {
                f"{c}_size": p[f"{c}_size"],
                f"{c}_kept": round(kept / p[f"{c}_size"], 4),
                f"{c}_stray": stray,
            }
        if "z" in center:
            row["z_voxel"] = center["z"]
        rows.append((not lost, -of_smaller, row))
    rows.sort(key=lambda r: r[:2])
    with open(path, "w", newline="") as f:
        if rows:
            w = csv.DictWriter(f, list(rows[0][2]))
            w.writeheader()
            w.writerows(r[2] for r in rows)
    return len(rows)


def _write_geff(graph, path, label_paths, axis_kwargs):
    labels = [{"type": "labels", "path": p, "node_prop": "seg_id"} for p in label_paths]
    metadata = geff.GeffMetadata(
        directed=True,
        related_objects=labels,
        node_props_metadata={},
        edge_props_metadata={},
    )
    geff.write(graph, path, metadata=metadata, overwrite=True, **axis_kwargs)


def _load_channels(gt_dirs, merged):
    """Each channel's graph and seg. A channel GT is a bare ``correct_tracks.zarr``
    geff beside ``correct_seg.zarr``, or a motile-tracker export holding both. The
    segs are read into memory whole: they are read frame by frame several times, and
    an export's chunks can span many frames."""
    graphs, segs, tracks, names, scale = {}, {}, {}, None, None
    for c in CHANNELS:
        store = resolve_geff_store(gt_dirs[c] / "correct_tracks.zarr")
        g, nm, sc = read_tracks(store.tracks)
        if names is not None and (nm != names or not np.allclose(sc, scale)):
            raise ValueError(
                f"the channel GTs disagree on axes: {names} {scale} vs {nm} {sc}"
            )
        graphs[c], tracks[c], names, scale = g, store.tracks, nm, sc
        seg_path = store.seg or gt_dirs[c] / "correct_seg.zarr"
        segs[c] = zarr.open(str(seg_path), mode="r")[:]
    shape = segs["green"].shape
    raw_shape = (merged.shape[0], *merged.shape[2:])
    if segs["red"].shape != shape or tuple(raw_shape) != tuple(shape):
        raise ValueError(
            f"shapes disagree: segs {shape} / {segs['red'].shape}, raw {merged.shape}"
        )
    return graphs, segs, tracks, names, scale


def combine_channel_gt(
    green_gt,
    red_gt,
    green_raw,
    red_raw,
    merged_raw,
    out_dir,
    overwrite=False,
    echo=print,
):
    """Write the combined GT and the collisions to ``out_dir``; return the summary."""
    gt_dirs = {"green": Path(green_gt), "red": Path(red_gt)}
    out_dir = Path(out_dir)
    if out_dir.resolve() in {p.resolve() for p in gt_dirs.values()}:
        raise ValueError("out_dir must differ from both channel GTs (never modified)")
    if (out_dir / "correct_tracks.zarr").exists() and not overwrite:
        raise FileExistsError(f"{out_dir} already holds a GT (pass overwrite=True)")

    raws = {
        "green": zarr.open(str(green_raw), mode="r"),
        "red": zarr.open(str(red_raw), mode="r"),
    }
    merged = zarr.open(str(merged_raw), mode="r")
    graphs, segs, tracks, names, gt_declared_scale = _load_channels(gt_dirs, merged)
    scale = grid_scale(merged, names, gt_declared_scale, echo)

    fit = fit_merge(raws["green"], raws["red"], merged)
    echo(
        f"merged ~ {fit['green']:.4f} green + {fit['red']:.4f} red "
        f"+ {fit['offset']:.1f} (residual std {fit['residual_std']:.2f})"
    )
    outside = (np.asarray(segs["green"][0]) == 0) & (np.asarray(segs["red"][0]) == 0)
    bg = {c: float(np.median(np.asarray(raws[c][0, 0])[outside])) for c in CHANNELS}

    label_node, reports = {}, {}
    for c in CHANNELS:
        label_node[c], reports[c] = map_nodes_to_labels(
            graphs[c], names, scale, segs[c]
        )
        echo(f"{c}: {graphs[c].number_of_nodes()} nodes, mapping {reports[c]}")

    pairs = find_pairs(segs, raws, fit, bg, label_node)
    new_id = assign_ids(graphs, pairs)
    collision, context = collision_nodes(pairs, graphs)

    coll_dir = out_dir / "collisions"
    coll_dir.mkdir(parents=True, exist_ok=True)
    stores = [out_dir / "correct_tracks.zarr", out_dir / "correct_seg.zarr"]
    stores += [
        coll_dir / f"collisions_{s}.zarr" for s in ("tracks", "seg_green", "seg_red")
    ]
    for store in stores:
        if store.exists():
            shutil.rmtree(store)
    contested, final = write_segs(
        segs,
        raws,
        fit,
        bg,
        label_node,
        new_id,
        set(collision),
        set(collision) | context,
        scale,
        out_dir,
        echo,
    )
    emptied = [
        (c, n, int(graphs[c].nodes[n]["time"]))
        for (c, n), (kept, _, _) in sorted(final.items())
        if kept == 0
    ]
    for c, n, t in emptied:
        echo(
            f"WARNING: {c} node {n} (t {t}, id {new_id[(c, n)]}) lost its whole mask "
            f"to the other channel"
        )
    n_review = write_review(
        coll_dir / "collision_review.csv", pairs, final, names, scale
    )

    # The combined GT declares the grid its positions were measured on. Only the
    # time entry is carried over from the channel GTs: in this repo a GT's time
    # axis records the frame index (scale 1.0) while the raw records seconds per
    # frame, and nothing compares the two.
    time_scale = next(
        (
            a.scale if a.scale is not None else 1.0
            for a in geff.GeffMetadata.read(tracks["green"]).axes
            if a.type == "time"
        ),
        1.0,
    )
    full_scale = [time_scale, *(float(s) for s in scale)]
    axis_kwargs = source_axis_kwargs(tracks["green"], full_scale)
    combined = combined_graph(graphs, names, new_id, final)
    _write_geff(
        combined, out_dir / "correct_tracks.zarr", ["../correct_seg.zarr"], axis_kwargs
    )
    _write_geff(
        collisions_graph(graphs, names, new_id, collision, context),
        coll_dir / "collisions_tracks.zarr",
        ["../collisions_seg_green.zarr", "../collisions_seg_red.zarr"],
        axis_kwargs,
    )

    summary = {
        "inputs": {
            "green_gt": str(gt_dirs["green"]),
            "red_gt": str(gt_dirs["red"]),
            "green_raw": str(green_raw),
            "red_raw": str(red_raw),
            "merged_raw": str(merged_raw),
        },
        "merge_fit": fit,
        "background": bg,
        "scale": [float(x) for x in scale],
        "gt_declared_scale": [float(x) for x in gt_declared_scale],
        "mapping": reports,
        "nodes_in": {c: graphs[c].number_of_nodes() for c in CHANNELS},
        "nodes_out": combined.number_of_nodes(),
        "edges_out": combined.number_of_edges(),
        "nodes_without_mask": [
            {"channel": c, "source_node_id": int(n), "id": new_id[(c, n)], "t": t}
            for c, n, t in emptied
        ],
        "contested_voxels": contested,
        "collision_nodes": len(collision),
        "context_nodes": len(context),
        "review_pairs": n_review,
        "pairs": pairs,
    }
    (out_dir / "combine_summary.json").write_text(json.dumps(summary, indent=2))
    return summary
