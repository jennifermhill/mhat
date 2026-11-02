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
- Duplicate: a green and a red object in the same frame with IoU >= ``dup_iou``, i.e.
  one nucleus annotated in both channels. The copy contributing less to the merged
  image (mean over its own mask) is dropped together with its edges.
- Contested voxel: inside both a green and a red object. It goes to the channel that
  contributes more at that voxel.
- Nodes are mapped to their channel's labels by position, never by id.

Output, in ``out_dir``: ``correct_tracks.zarr`` + ``correct_seg.zarr`` (the combined
GT), ``combine_summary.json``, and ``collisions/``: ``collisions_tracks.zarr`` holding
every node involved in a duplicate or contested pair (the dropped copy included,
``kept`` = False), their in- and out-edges and the nodes at the other end of those
edges (``role`` = "context"), with ids equal to the combined GT's (a dropped copy gets
an id above the combined maximum), plus ``collisions_seg_green.zarr`` /
``collisions_seg_red.zarr``, the original, unresolved channel masks of those nodes
labeled with the same ids.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import geff
import networkx as nx
import numpy as np
import zarr
from motile_toolbox.visualization.napari_utils import assign_tracklet_ids

from mhat.evaluation.dataset_descriptors import label_at_position, read_tracks
from mhat.tracking.gt_subsets import source_axis_kwargs

CHANNELS = ("green", "red")
NO_COLLISION = {
    "collision": "",
    "partner_id": 0,
    "overlap_voxels": 0,
    "iou": 0.0,
    "contribution": np.nan,
    "partner_contribution": np.nan,
}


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


def find_pairs(segs, raws, fit, bg, label_node, dup_iou):
    """Every overlapping green-red node pair, and the (channel, node) copies to drop."""
    pairs, dropped = [], set()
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
        pq, cnt = np.unique(np.stack([a[both], b[both]]), axis=1, return_counts=True)
        for (p, q), n in zip(pq.T.tolist(), cnt.tolist(), strict=True):
            gn, rn = label_node["green"].get((t, p)), label_node["red"].get((t, q))
            if gn is None or rn is None:
                continue  # a label without a node is not part of the GT
            iou = n / (sizes["green"][p] + sizes["red"][q] - n)
            g_sig = float(con["green"][a == p].mean())
            r_sig = float(con["red"][b == q].mean())
            kind = "duplicate" if iou >= dup_iou else "contested"
            if kind == "duplicate":
                dropped.add(("red", rn) if r_sig < g_sig else ("green", gn))
            pairs.append(
                {
                    "t": t,
                    "green_node": gn,
                    "red_node": rn,
                    "kind": kind,
                    "overlap_voxels": n,
                    "iou": float(iou),
                    "green_contribution": g_sig,
                    "red_contribution": r_sig,
                }
            )
    return pairs, dropped


def assign_ids(graphs, dropped, pairs):
    """New ids: kept nodes 1..N (green first), dropped copies above; (ids, N)."""
    new_id = {}
    for c in CHANNELS:
        for n in sorted(graphs[c].nodes):
            if (c, n) not in dropped:
                new_id[(c, n)] = len(new_id) + 1
    n_kept = len(new_id)
    for key in sorted(dropped):
        new_id[key] = len(new_id) + 1
    for p in pairs:
        p["green_id"] = new_id[("green", p["green_node"])]
        p["red_id"] = new_id[("red", p["red_node"])]
        lost = [c for c in CHANNELS if (c, p[f"{c}_node"]) in dropped]
        p["dropped"] = lost[0] if lost else None
    return new_id, n_kept


def collision_nodes(pairs, graphs):
    """Per colliding (channel, node): its main pair (duplicate first, then largest
    overlap); and the context nodes, the other ends of their edges."""
    collision = {}
    order = sorted(
        pairs, key=lambda p: (p["kind"] != "duplicate", -p["overlap_voxels"])
    )
    for p in order:
        for c, other in (("green", "red"), ("red", "green")):
            collision.setdefault(
                (c, p[f"{c}_node"]),
                {
                    "collision": p["kind"],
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


def write_segs(segs, raws, fit, bg, label_node, new_id, dropped, shown, out_dir, echo):
    """The combined seg (contested voxels resolved) and the two unresolved collision
    segs (only the ``shown`` nodes). Returns the number of contested voxels."""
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
    contested = 0
    for t in range(shape[0]):
        frames = {c: np.asarray(segs[c][t]) for c in CHANNELS}
        luts = {}
        for c in CHANNELS:
            luts[c] = np.zeros(int(frames[c].max()) + 1, np.uint32)
            coll_lut = np.zeros_like(luts[c])
            for lab, n in by_time[c].get(t, ()):
                if (c, n) not in dropped:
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
        echo(f"frame {t}: {len(np.unique(new)) - 1} objects")
    return contested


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


def combined_graph(graphs, names, new_id, dropped):
    g = nx.DiGraph()
    for c in CHANNELS:
        for n in graphs[c].nodes:
            if (c, n) not in dropped:
                i = new_id[(c, n)]
                g.add_node(i, **_node_attrs(graphs, names, (c, n), i))
        for u, v in graphs[c].edges():
            if (c, u) not in dropped and (c, v) not in dropped:
                g.add_edge(new_id[(c, u)], new_id[(c, v)])
    g, _, _ = assign_tracklet_ids(g)
    return g


def collisions_graph(graphs, names, new_id, dropped, collision, context):
    g = nx.DiGraph()
    for key in sorted(collision) + sorted(context):
        i = new_id[key]
        g.add_node(
            i,
            **_node_attrs(graphs, names, key, i),
            role="collision" if key in collision else "context",
            kept=key not in dropped,
            **collision.get(key, NO_COLLISION),
        )
    for c, n in collision:
        for u, v in [*graphs[c].in_edges(n), *graphs[c].out_edges(n)]:
            g.add_edge(new_id[(c, u)], new_id[(c, v)])
    return g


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
    graphs, segs, names, scale = {}, {}, None, None
    for c in CHANNELS:
        g, nm, sc = read_tracks(gt_dirs[c] / "correct_tracks.zarr")
        if names is not None and (nm != names or not np.allclose(sc, scale)):
            raise ValueError(
                f"the channel GTs disagree on axes: {names} {scale} vs {nm} {sc}"
            )
        graphs[c], names, scale = g, nm, sc
        segs[c] = zarr.open(str(gt_dirs[c] / "correct_seg.zarr"), mode="r")
    shape = segs["green"].shape
    raw_shape = (merged.shape[0], *merged.shape[2:])
    if segs["red"].shape != shape or tuple(raw_shape) != tuple(shape):
        raise ValueError(
            f"shapes disagree: segs {shape} / {segs['red'].shape}, raw {merged.shape}"
        )
    return graphs, segs, names, scale


def combine_channel_gt(
    green_gt,
    red_gt,
    green_raw,
    red_raw,
    merged_raw,
    out_dir,
    dup_iou=0.5,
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
    graphs, segs, names, scale = _load_channels(gt_dirs, merged)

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

    pairs, dropped = find_pairs(segs, raws, fit, bg, label_node, dup_iou)
    new_id, n_kept = assign_ids(graphs, dropped, pairs)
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
    contested = write_segs(
        segs,
        raws,
        fit,
        bg,
        label_node,
        new_id,
        dropped,
        set(collision) | context,
        out_dir,
        echo,
    )

    green_tracks = gt_dirs["green"] / "correct_tracks.zarr"
    full_scale = [
        a.scale if a.scale is not None else 1.0
        for a in geff.GeffMetadata.read(green_tracks).axes
    ]
    axis_kwargs = source_axis_kwargs(green_tracks, full_scale)
    combined = combined_graph(graphs, names, new_id, dropped)
    _write_geff(
        combined, out_dir / "correct_tracks.zarr", ["../correct_seg.zarr"], axis_kwargs
    )
    _write_geff(
        collisions_graph(graphs, names, new_id, dropped, collision, context),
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
        "dup_iou": dup_iou,
        "mapping": reports,
        "nodes_in": {c: graphs[c].number_of_nodes() for c in CHANNELS},
        "nodes_out": n_kept,
        "edges_out": combined.number_of_edges(),
        "dropped": [
            {"channel": c, "source_node_id": int(n), "id": new_id[(c, n)]}
            for c, n in sorted(dropped)
        ],
        "contested_voxels": contested,
        "collision_nodes": len(collision),
        "context_nodes": len(context),
        "pairs": pairs,
    }
    (out_dir / "combine_summary.json").write_text(json.dumps(summary, indent=2))
    return summary
