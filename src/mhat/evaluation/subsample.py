"""Temporal subsampling of a raw movie and of a segmentation run.

Simulates a slower acquisition from data recorded at the full frame rate: keep frames
offset, offset + k, ..., renumber them to 0, 1, ... and multiply the time axis scale by
k. The ground truth half lives in ``gt_subsample``; this is the image half, and the two
must always be given the same frame list.

WHY A SEGMENTATION MAY BE REUSED RATHER THAN RECOMPUTED. Segmentation here is per
frame: cellpose produces fragments frame by frame and waterz agglomerates frame by
frame (``merge_history`` carries a ``timepoint`` column). The one whole-movie step is
the affinity min/max normalization in ``create_seg_hypotheses``, and offset 0 keeps
frame 0, whose stored maximum of exactly 1.0 proves ``min_val`` is attained inside it.
``max_val`` could in principle live in a dropped frame, which would rescale every
affinity by an affine map -- but ``create_multihypo_graph.normalize_costs`` is itself a
min-max over the retained merge-history rows, so an affine change in the costs cancels
exactly, and the only non-cancelling consumer is waterz's ``merge_threshold`` cut,
which on TRIC sits at 1.0 against costs running to 0.1835. So a subsampled segmentation
is the segmentation a fresh run on the subsampled movie would produce, up to a rescale
the pipeline removes. Record the kept rows' raw cost range so this stays auditable.

Note that ``normalize_costs`` runs over the KEPT history, so the normalized merge costs
of a stride-k run are deliberately not the full run's restricted to those frames. That
is what a fresh run would do too.
"""

from __future__ import annotations

import csv
import json
import shutil
from collections.abc import Sequence
from copy import deepcopy
from itertools import pairwise
from pathlib import Path

import toml
import zarr

from mhat.dataset import mark_complete, require_complete, start_run
from mhat.evaluation.gt_subsample import kept_frames

__all__ = [
    "DEFAULT_SEG_ARRAYS",
    "SEG_ARRAYS",
    "kept_frames",
    "scale_time_axis",
    "subsample_array",
    "subsample_merge_history",
    "subsample_segmentation_run",
]

SEG_ARRAYS = ("fragments", "segmentations", "affinities")
#: ``affinities`` is omitted by default: nothing outside ``scripts/02_segmentation``
#: reads it, and it is 77 of the 85 GB of a TRIC segmentation run.
DEFAULT_SEG_ARRAYS = ("fragments", "segmentations")

MERGE_HISTORY_REQUIRED = ("a", "b", "c", "timepoint")
#: ``csv``'s own default, which is what create_seg_hypotheses and run_tracking write.
MERGE_HISTORY_LINETERMINATOR = "\r\n"


def _check_frames(frames: Sequence[int], n_source_frames: int) -> list[int]:
    frames = [int(f) for f in frames]
    if not frames:
        raise ValueError("no frames to keep")
    if any(b <= a for a, b in pairwise(frames)):
        raise ValueError("frames must be strictly increasing and unique")
    if frames[0] < 0 or frames[-1] >= n_source_frames:
        raise ValueError(
            f"frames {frames[0]}..{frames[-1]} fall outside the source's "
            f"0..{n_source_frames - 1}"
        )
    return frames


def scale_time_axis(axes: list[dict], factor: float) -> list[dict]:
    """``axes`` with the time axis' scale multiplied by ``factor``.

    The time axis is found by ``type == "time"`` (falling back to ``name``), never by
    position: a raw movie's axes carry a ``channel`` entry that the segmentation's do
    not, so an index would be right for one and wrong for the other.
    """
    axes = deepcopy(list(axes))
    hits = [a for a in axes if a.get("type") == "time"]
    if not hits:
        hits = [a for a in axes if a.get("name") == "time"]
    if len(hits) != 1:
        raise ValueError(
            f"expected exactly one time axis, found {len(hits)} in "
            f"{[a.get('name') for a in axes]}"
        )
    hits[0]["scale"] = float(hits[0].get("scale") or 1.0) * float(factor)
    return axes


def subsample_array(
    src: zarr.Array,
    frames: Sequence[int],
    *,
    group: zarr.Group | None = None,
    name: str | None = None,
    path: str | Path | None = None,
    time_scale_factor: float = 1.0,
    overwrite: bool = False,
) -> dict:
    """Write ``src``'s kept frames to a new array, frame by frame.

    Pass either ``group`` + ``name`` (an array inside a zarr group) or ``path`` (a
    standalone array). Chunking, dtype, compressor, filters, order and fill value are
    taken from ``src``; every attribute is copied verbatim except ``axes``, whose time
    scale is multiplied by ``time_scale_factor``.

    Raises:
        ValueError: On a bad frame list, or when ``time_scale_factor`` is not 1 and the
            source has no ``axes`` attribute (there would be nowhere to record the new
            cadence, and tracking compares raw and fragment axes for equality).
    """
    if (group is None) == (path is None):
        raise ValueError("pass exactly one of group+name or path")
    frames = _check_frames(frames, src.shape[0])

    attrs = dict(src.attrs)
    if time_scale_factor != 1.0:
        if "axes" not in attrs:
            raise ValueError(
                "cannot record a changed cadence: the source array has no `axes` "
                "attribute. Tracking compares the raw's axes to the fragments' and "
                "raises on a mismatch, so both must carry the scaled time axis."
            )
        attrs["axes"] = scale_time_axis(attrs["axes"], time_scale_factor)

    shape = (len(frames), *src.shape[1:])
    create = {
        "shape": shape,
        "chunks": src.chunks,
        "dtype": src.dtype,
        "compressor": src.compressor,
        "filters": src.filters,
        "fill_value": src.fill_value,
        "order": src.order,
    }
    if group is not None:
        dst = group.create_dataset(name, overwrite=overwrite, **create)
    else:
        path = Path(path)
        if path.exists():
            if not overwrite:
                raise FileExistsError(f"{path} already exists (pass overwrite=True)")
            shutil.rmtree(path)
        dst = zarr.open(str(path), mode="w", **create)

    for i, f in enumerate(frames):
        dst[i] = src[f]
    dst.attrs.update(attrs)

    return {
        "n_frames": len(frames),
        "shape": list(shape),
        "chunks": list(src.chunks),
        "dtype": str(src.dtype),
        "time_scale_factor": float(time_scale_factor),
    }


def subsample_merge_history(
    src_csv: str | Path, out_csv: str | Path, frames: Sequence[int]
) -> dict:
    """Keep the kept frames' merges, renumbering ``timepoint`` to the kept index.

    Rows are written in source order and never sorted or deduplicated:
    ``renumber_merge_history`` substitutes ids *forward* through the array, so the
    order carries meaning. ``a``/``b``/``c``/``timepoint`` are written as integers
    because ``load_merge_history`` does ``int(row["a"])`` and raises on ``"12345.0"``;
    ``cost`` is passed through as the original text so no float round-trip can shift it.
    """
    src_csv, out_csv = Path(src_csv), Path(out_csv)
    new_t = {f: i for i, f in enumerate(int(f) for f in frames)}
    rows_in = 0
    per_frame: dict[int, int] = {}
    cost_min: float | None = None
    cost_max: float | None = None

    with (
        open(src_csv, newline="") as src,
        open(out_csv, "w", newline="") as out,
    ):
        reader = csv.DictReader(src)
        fields = reader.fieldnames or []
        missing = [k for k in MERGE_HISTORY_REQUIRED if k not in fields]
        if missing:
            raise ValueError(f"{src_csv} has no {missing} column(s); found {fields}")
        writer = csv.DictWriter(
            out, fieldnames=fields, lineterminator=MERGE_HISTORY_LINETERMINATOR
        )
        writer.writeheader()
        for row in reader:
            rows_in += 1
            t = int(row["timepoint"])
            if t not in new_t:
                continue
            row["timepoint"] = str(new_t[t])
            for key in ("a", "b", "c"):
                row[key] = str(int(row[key]))
            if "cost" in row and row["cost"] not in (None, ""):
                cost = float(row["cost"])
                cost_min = cost if cost_min is None else min(cost_min, cost)
                cost_max = cost if cost_max is None else max(cost_max, cost)
            per_frame[new_t[t]] = per_frame.get(new_t[t], 0) + 1
            writer.writerow(row)

    return {
        "rows_in": rows_in,
        "rows_out": sum(per_frame.values()),
        "rows_per_kept_frame": {str(k): v for k, v in sorted(per_frame.items())},
        "max_new_timepoint": max(per_frame) if per_frame else None,
        "cost_min": cost_min,
        "cost_max": cost_max,
    }


def subsample_segmentation_run(
    seg_dir: str | Path,
    out_seg_dir: str | Path,
    frames: Sequence[int],
    *,
    stride: int,
    offset: int = 0,
    arrays: Sequence[str] = DEFAULT_SEG_ARRAYS,
    raw_path: str | Path,
    output_dir: str | Path,
    overwrite: bool = False,
) -> dict:
    """Subsample a completed segmentation run into ``out_seg_dir``.

    ``raw_path`` and ``output_dir`` are the SUBSAMPLED dataset's, and overwrite the
    copied config's: a run that claimed to belong to the original movie would make
    ``Dataset.from_run_dir`` point at the wrong data. ``exp_uid`` is kept, so a tracking
    config's ``seg_result`` carries over unchanged.

    The run is written through ``start_run``/``mark_complete``, so a build killed
    partway leaves ``completed = false`` and every downstream stage refuses it.
    """
    seg_dir, out_seg_dir = Path(seg_dir), Path(out_seg_dir)
    require_complete(seg_dir, "source segmentation run")
    src_root = zarr.open(str(seg_dir / "data.zarr"), mode="r")
    unknown = [a for a in arrays if a not in SEG_ARRAYS]
    if unknown:
        raise ValueError(
            f"unknown segmentation array(s) {unknown}; expected {SEG_ARRAYS}"
        )
    missing = [a for a in arrays if a not in src_root]
    if missing:
        raise ValueError(f"{seg_dir}/data.zarr has no {missing}")

    frames = _check_frames(frames, src_root["fragments"].shape[0])

    config = dict(toml.load(seg_dir / "config.toml"))
    config.pop("completed", None)
    config["raw_path"] = str(raw_path)
    config["output_dir"] = str(output_dir)
    config["subsample"] = {
        "source_run": str(seg_dir),
        "stride": int(stride),
        "offset": int(offset),
        "n_frames": len(frames),
        "n_source_frames": int(src_root["fragments"].shape[0]),
        "arrays": list(arrays),
    }
    if out_seg_dir.exists() and overwrite:
        shutil.rmtree(out_seg_dir)
    out_seg_dir.mkdir(parents=True, exist_ok=True)
    start_run(out_seg_dir, config)

    out_root = zarr.open_group(str(out_seg_dir / "data.zarr"), mode="a")
    info: dict = {"arrays": {}, "stride": int(stride), "offset": int(offset)}
    for name in arrays:
        print(f"  {name} ...", flush=True)
        info["arrays"][name] = subsample_array(
            src_root[name],
            frames,
            group=out_root,
            name=name,
            time_scale_factor=stride,
            overwrite=overwrite,
        )

    print("  merge_history.csv ...", flush=True)
    info["merge_history"] = subsample_merge_history(
        seg_dir / "merge_history.csv", out_seg_dir / "merge_history.csv", frames
    )
    info["frames"] = frames
    info["source_run"] = str(seg_dir)
    (out_seg_dir / "subsample.json").write_text(json.dumps(info, indent=2))
    mark_complete(out_seg_dir)
    return info
