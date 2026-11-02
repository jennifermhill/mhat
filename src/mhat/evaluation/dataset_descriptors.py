"""Cell Tracking Challenge dataset descriptors (Maška et al. 2023, Fig. 2), plus Disp.

Re-implements the measures of github.com/CellTrackingChallenge/measures (Vladimír
Ulman; ``ImgQualityDataCache`` and the ``SNR``, ``CR``, ``HETI``, ``HETB``, ``RES``,
``SHA``, ``SPA``, ``CHA``, ``OVE``, ``MIT`` classes, ``util/BgMaskCreator`` with the CTC
defaults, ``TrackDataCache.DetectForks``), first defined in Ulman et al. 2017. For one
video, from a raw movie, a label volume and a track graph:

- BG mask: complement of the union of every label over all frames, eroded by a ball of
  radius 2 voxels; out-of-image counts as BG, so the image border is not eroded. One
  mask per video; per frame, the mean and population std of the raw over it.
- SNR = mean over objects of |avgFG - avgBG| / stdBG; CR = mean of avgFG / avgBG;
  Heti = mean of stdFG / |avgFG - avgBG| (where that exceeds 0.01); Hetb = population
  std over all objects of (avgFG - avgBG) / (that frame's mean |avgFG - avgBG|).
- Res = mean voxel count; Sha = mean sphericity pi^(1/3) (6V)^(2/3) / A of a
  marching-cubes mesh with the voxel size applied (objects with a bounding box under 2
  voxels on any axis are skipped).
- Spa = mean surface-to-surface distance, in voxels (voxel size ignored, as in CTC),
  to the nearest other object of the frame.
- Ove = mean |M_t ∩ M_{t-1}| / |M_t| over track links between consecutive frames
  whose source has one child (CTC: a label that persists along a track; daughters get
  new labels).
- Cha = |mean avgFG over the last two frames - over the first two| / (T - 1).
- Mit = number of parents with two or more children / time span of the tracks.

Disp is ours, not a CTC measure: mean over the same links as Ove of the
center-to-center distance (world units, z included) divided by the median cell
diameter, an object's diameter being the equivalent-circle diameter sqrt(4A/pi) of its
largest xy cross-section (a 2D object: its area). Disp ~ 1 means a cell moves about
its own width per frame, which is where Ove reaches 0 and stops changing.

Track nodes are mapped to labels by position (``label_at_position``), never by id.
"""

from __future__ import annotations

from pathlib import Path

import geff
import numpy as np
import tifffile
from scipy import ndimage
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes, mesh_surface_area


def read_tracks(path):
    """A geff track store: (graph, spatial axis names, spatial scale)."""
    graph, metadata = geff.read(Path(path))
    axes = metadata.axes or []
    names = [a.name for a in axes if getattr(a, "type", None) != "time"] or [
        "z",
        "y",
        "x",
    ]
    scale = [a.scale if a.scale is not None else 1.0 for a in axes] or [1.0] * (
        len(names) + 1
    )
    return graph, names, np.array(scale[-len(names) :], dtype=float)


def node_positions(graph, names):
    """Node id -> world position in spatial-axis order."""
    return {
        n: np.array([float(d[k]) for k in names]) for n, d in graph.nodes(data=True)
    }


def ball(radius, ndim):
    r = np.arange(-radius, radius + 1)
    grids = np.meshgrid(*([r] * ndim), indexing="ij")
    return sum(g * g for g in grids) <= radius * radius


def background_mask(seg, erosion=2):
    """BgMaskCreator: complement of the union of all labels over all frames, eroded."""
    union = np.zeros(seg.shape[1:], bool)
    for t in range(seg.shape[0]):
        union |= np.asarray(seg[t]) != 0
    bg = ~union
    if erosion > 0:
        bg = ndimage.binary_erosion(
            bg, structure=ball(erosion, bg.ndim), border_value=1
        )
    return bg


def sphericity(mask, scale):
    """pi^(1/3) (6V)^(2/3) / A of the marching-cubes mesh of a binary object."""
    padded = np.pad(mask.astype(np.float32), 1)
    verts, faces, _, _ = marching_cubes(padded, level=0.5, spacing=tuple(scale))
    area = mesh_surface_area(verts, faces)
    a, b, c = verts[faces[:, 0]], verts[faces[:, 1]], verts[faces[:, 2]]
    vol = abs(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0)
    return np.pi ** (1 / 3) * (6 * vol) ** (2 / 3) / area


def object_stats(raw, frame, labels, scale):
    """Per label: mean, population std, voxel count, sphericity (None if too thin)."""
    objs = ndimage.find_objects(frame)
    out = {}
    for lab in labels:
        sl = objs[lab - 1] if lab - 1 < len(objs) else None
        if sl is None:
            continue
        m = frame[sl] == lab
        vals = raw[sl][m]
        sha = None
        if (
            frame.ndim == 3 and min(s.stop - s.start for s in sl) >= 2
        ):  # isBoxLargeEnoughForSha
            sha = sphericity(m, scale)
        out[lab] = (vals.mean(), vals.std(), int(m.sum()), sha)
    return out


def surface_points(frame):
    """Coordinates and labels of surface voxels (a neighbor along any axis differs)."""
    padded = np.pad(frame, 1)
    core = tuple(slice(1, -1) for _ in range(frame.ndim))
    surf = np.zeros(frame.shape, bool)
    for ax in range(frame.ndim):
        for step in (-1, 1):
            sl = list(core)
            sl[ax] = slice(1 + step, padded.shape[ax] - 1 + step)
            surf |= padded[tuple(sl)] != frame
    surf &= frame != 0
    return np.argwhere(surf), frame[surf]


def nearest_other_distances(coords, labels, scale):
    """Per label: min Euclidean distance from its surface to any other one's surface."""
    pts = coords * np.asarray(scale, float)
    uniq = np.unique(labels)
    groups = {lab: pts[labels == lab] for lab in uniq}
    trees = {lab: cKDTree(p) for lab, p in groups.items()}
    lo = {lab: p.min(0) for lab, p in groups.items()}
    hi = {lab: p.max(0) for lab, p in groups.items()}
    out = {}
    for a in uniq:
        # The bounding-box gap bounds the surface distance below; visit in that order.
        gaps = []
        for b in uniq:
            if b == a:
                continue
            d = np.maximum(0, np.maximum(lo[b] - hi[a], lo[a] - hi[b]))
            gaps.append((float(np.sqrt((d * d).sum())), b))
        gaps.sort()
        best = np.inf
        for gap, b in gaps:
            if gap >= best:
                break
            dist, _ = trees[b].query(groups[a], k=1, distance_upper_bound=best)
            best = min(best, float(dist.min()))
        if np.isfinite(best):
            out[int(a)] = best
    return out


def label_at_position(frame, pos, scale):
    """Label under a world position: the center voxel, else the dominant label in 3^n.

    Returns (label, how), how in {"center", "neighborhood", "miss"}; label 0 on a miss.
    """
    vox = np.asarray(pos, float) / np.asarray(scale, float)
    idx = tuple(np.clip(np.round(vox).astype(int), 0, np.array(frame.shape) - 1))
    lab = int(frame[idx])
    if lab:
        return lab, "center"
    sl = tuple(slice(max(i - 1, 0), i + 2) for i in idx)
    nb = frame[sl].ravel()
    nb = nb[nb != 0]
    if nb.size:
        vals, cnt = np.unique(nb, return_counts=True)
        return int(vals[cnt.argmax()]), "neighborhood"
    return 0, "miss"


def max_cross_section_areas(labels, scale):
    """Per label: largest xy area (world units^2) over z; a 2D array is one slice."""
    if labels.ndim == 2:
        labels = labels[None]
    n = int(labels.max()) + 1
    counts = np.stack([np.bincount(s.ravel(), minlength=n) for s in labels]).max(0)
    px = scale[-1] * scale[-2]
    return {int(lab): counts[lab] * px for lab in np.flatnonzero(counts) if lab != 0}


def equivalent_diameters(areas):
    return np.sqrt(4 * np.asarray(areas, float) / np.pi)


def summarize(x):
    x = np.asarray([v for v in x if v is not None], float)
    if x.size == 0:
        return {"mean": None, "median": None, "n": 0}
    return {"mean": float(x.mean()), "median": float(np.median(x)), "n": int(x.size)}


def single_child_links(graph):
    """Links whose source has exactly one child: (links, number of division links)."""
    links, n_div = [], 0
    for u, v in graph.edges():
        if graph.out_degree(u) == 1:
            links.append((u, v))
        else:
            n_div += 1
    return links, n_div


def compute_descriptors(raw, seg, graph, names, scale, objects="all", echo=print):
    """Every descriptor for one video.

    Args:
        raw: (T, C, *spatial) array; channel 0 is measured.
        seg: (T, *spatial) label array, the same T and spatial shape as ``raw``.
        graph: track graph with ``time`` and the ``names`` position props (world units).
        names, scale: spatial axis names and voxel size, in array order.
        objects: ``"all"`` measures every label (a dense seg GT); ``"gt_points"``
            only the labels a track node lands on (point GT on a predicted seg). BG
            and Spa neighbors always use every label.
    """
    if raw.shape[0] != seg.shape[0] or tuple(raw.shape[2:]) != tuple(seg.shape[1:]):
        raise ValueError(
            f"raw {raw.shape} and seg {seg.shape} disagree (expected (T, C, *S) and "
            "(T, *S)); a subsampled raw must be paired with a GT subsampled alike"
        )
    if objects not in ("all", "gt_points"):
        raise ValueError(f"objects must be 'all' or 'gt_points', not {objects!r}")
    T = seg.shape[0]
    pos = node_positions(graph, names)
    by_time = {}
    for n, d in graph.nodes(data=True):
        by_time.setdefault(int(d["time"]), []).append(n)

    bg = background_mask(seg)
    bg_fraction = float(bg.mean())
    echo(f"BG fraction after erosion: {bg_fraction:.3f}")

    node_label, how = {}, {"center": 0, "neighborhood": 0, "miss": 0}
    snr, cr, heti, hetb_vals, res, sha, spa, areas = [], [], [], [], [], [], [], []
    frame_avg_fg, ove_inputs = {}, {}
    prev_frame = None
    for t in range(T):
        frame = np.asarray(seg[t]).astype(np.int64)
        img = np.asarray(raw[t, 0], dtype=np.float64)
        landed = set()
        for n in by_time.get(t, ()):
            lab, h = label_at_position(frame, pos[n], scale)
            how[h] += 1
            if lab:
                node_label[n] = (t, lab)
                landed.add(lab)
        all_labels = [int(v) for v in np.unique(frame) if v != 0]
        labels = all_labels if objects == "all" else sorted(landed)

        bgv = img[bg & (frame == 0)]
        avg_bg, std_bg = bgv.mean(), bgv.std()
        stats = object_stats(img, frame, labels, scale)
        sig = {lab: s[0] - avg_bg for lab, s in stats.items()}
        frame_mean_sig = np.mean([abs(v) for v in sig.values()]) if sig else None
        for lab, (a, s, n, sh) in stats.items():
            if std_bg > 0:
                snr.append(abs(a - avg_bg) / std_bg)
            if avg_bg != 0:
                cr.append(a / avg_bg)
            if abs(a - avg_bg) > 0.01:
                heti.append(s / abs(a - avg_bg))
            hetb_vals.append(sig[lab] / frame_mean_sig)
            res.append(n)
            sha.append(sh)
        frame_avg_fg[t] = [s[0] for s in stats.values()]
        frame_areas = max_cross_section_areas(frame, scale)
        areas += [frame_areas[lab] for lab in stats]

        if len(all_labels) >= 2:
            coords, labs = surface_points(frame)
            dist = nearest_other_distances(coords, labs, np.ones(frame.ndim))
            spa.extend(dist[lab] for lab in stats if lab in dist)

        if prev_frame is not None:
            m = (frame != 0) & (prev_frame != 0)
            pairs, cnt = np.unique(
                np.stack([frame[m], prev_frame[m]]), axis=1, return_counts=True
            )
            inter = {
                (int(p), int(q)): int(c)
                for (p, q), c in zip(pairs.T, cnt, strict=False)
            }
            vols = dict(
                zip(*np.unique(frame[frame != 0], return_counts=True), strict=False)
            )
            ove_inputs[t] = (inter, vols)
        prev_frame = frame
        echo(
            f"frame {t}: {len(all_labels)} objects, {len(stats)} measured, "
            f"BG {avg_bg:.1f} +- {std_bg:.1f}"
        )

    links, n_div = single_child_links(graph)
    ove, disp = [], []
    skipped = {"division": n_div, "gap": 0, "unmapped": 0}
    for u, v in links:
        tu, tv = int(graph.nodes[u]["time"]), int(graph.nodes[v]["time"])
        if tv - tu != 1:
            skipped["gap"] += 1
            continue
        disp.append(float(np.linalg.norm(pos[v] - pos[u])))
        if u not in node_label or v not in node_label:
            skipped["unmapped"] += 1
            continue
        lu, lv = node_label[u][1], node_label[v][1]
        inter, vols = ove_inputs[tv]
        ove.append(inter.get((lv, lu), 0) / vols[lv])

    first = frame_avg_fg[0] + frame_avg_fg[1]
    last = frame_avg_fg[T - 2] + frame_avg_fg[T - 1]
    cha = abs(np.mean(last) - np.mean(first)) / (T - 1)

    times = [int(d["time"]) for _, d in graph.nodes(data=True)]
    forks = sum(1 for n in graph.nodes if graph.out_degree(n) > 1)
    mit = forks / (max(times) - min(times) + 1)

    diam = equivalent_diameters(areas)
    D = float(np.median(diam))
    return {
        "objects": objects,
        "frames": T,
        "scale": [float(s) for s in scale],
        "bg_fraction": bg_fraction,
        "node_mapping": how,
        "SNR": summarize(snr),
        "CR": summarize(cr),
        "Heti": summarize(heti),
        "Hetb": float(np.std(hetb_vals)),
        "Res": summarize(res),
        "Sha": summarize(sha),
        "Spa": summarize(spa),
        "Cha": float(cha),
        "Ove": summarize(ove),
        "Ove_skipped_links": skipped,
        "Mit": float(mit),
        "forks": forks,
        "Disp": summarize(np.asarray(disp) / D),
        "displacement": summarize(disp),
        "diameter": summarize(diam),
        "frac_links_over_1_diameter": float(np.mean(np.asarray(disp) > D)),
    }


def tra_centroids(labels, scale):
    """Per label: centroid in world units."""
    idx = np.nonzero(labels)
    labs = labels[idx]
    cnt = np.bincount(labs)
    present = np.flatnonzero(cnt)
    present = present[present != 0]
    cs = np.stack(
        [np.bincount(labs, weights=i)[present] / cnt[present] for i in idx], 1
    )
    return dict(zip(present.tolist(), cs * np.asarray(scale), strict=False))


def ctc_displacement(gt_dir, mask_dir, scale, max_mask_files=0, echo=print):
    """Disp of one CTC video from its ground-truth folders.

    Links: a TRA label present at t-1 and t (CTC semantics: daughters get new labels),
    center-to-center distance of the TRA markers. Diameters: every ``man_seg*.tif`` in
    ``mask_dir`` (gold ``<seq>_GT/SEG`` or silver ``<seq>_ST/SEG``; a single annotated
    slice counts as that slice), evenly thinned to ``max_mask_files`` if given.
    """
    tra = sorted(Path(gt_dir, "TRA").glob("man_track*.tif"))
    if not tra:
        raise FileNotFoundError(f"no man_track*.tif in {Path(gt_dir, 'TRA')}")
    disp, prev = [], None
    for f in tra:
        cur = tra_centroids(tifffile.imread(f), scale)
        if prev is not None:
            disp += [
                float(np.linalg.norm(c - prev[lab]))
                for lab, c in cur.items()
                if lab in prev
            ]
        prev = cur
        echo(f"TRA {f.name}: {len(cur)} markers")
    masks = sorted(Path(mask_dir).glob("man_seg*.tif"))
    if not masks:
        raise FileNotFoundError(f"no man_seg*.tif in {mask_dir}")
    if max_mask_files and len(masks) > max_mask_files:
        pick = np.linspace(0, len(masks) - 1, max_mask_files).round().astype(int)
        masks = [masks[i] for i in pick]
    areas = []
    for f in masks:
        areas += list(max_cross_section_areas(tifffile.imread(f), scale).values())
    diam = equivalent_diameters(areas)
    D = float(np.median(diam))
    return {
        "gt_dir": str(gt_dir),
        "mask_dir": str(mask_dir),
        "scale": [float(s) for s in scale],
        "tra_frames": len(tra),
        "mask_files": [m.name for m in masks],
        "Disp": summarize(np.asarray(disp) / D),
        "displacement": summarize(disp),
        "diameter": summarize(diam),
        "frac_links_over_1_diameter": float(np.mean(np.asarray(disp) > D)),
    }
