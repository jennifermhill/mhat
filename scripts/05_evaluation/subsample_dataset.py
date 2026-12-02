"""Build a temporally subsampled copy of a dataset: raw movie, GT and segmentation.

Simulates a slower acquisition. Keeps frames offset, offset + k, ..., renumbers them to
0, 1, ... and multiplies every time axis scale by k, so the new dataset is what the same
experiment would have produced at a k-times coarser cadence.

    python scripts/05_evaluation/subsample_dataset.py \
        --raw     .../data/Fluo-N3DL-TRIC/02_cells.zarr \
        --dataset .../experiments/Fluo-N3DL-TRIC/02_cells \
        --stride 3

Defaults put the results beside their sources, named ``<name>_dt<k>``. Build every
stride with a shell loop::

    for k in 2 3 4 5 6 7 8 9 10; do
        python scripts/05_evaluation/subsample_dataset.py --raw ... --dataset ... \
            --stride $k || break
    done

THE SEGMENTATION IS REUSED, NOT RECOMPUTED -- see ``mhat.evaluation.subsample`` for why
that is sound (per-frame segmentation; the one global step cancels downstream).

OPTICAL FLOW IS NOT CARRIED OVER, and cannot be: ``flow_raw[t]`` is the displacement
from frame t to t+1 of the SOURCE movie, not to t+k. Flow has to be recomputed on the
subsampled raw, and the Farneback pyramid has to reach the larger displacement.
"""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import zarr

from mhat.dataset import Dataset
from mhat.evaluation.gt_subsample import kept_frames, subsample_gt
from mhat.evaluation.subsample import (
    DEFAULT_SEG_ARRAYS,
    subsample_array,
    subsample_segmentation_run,
)
from mhat.utils import axes_mismatch, get_axes_metadata


def parse_args():
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("--raw", type=Path, required=True, help="source raw zarr")
    p.add_argument("--dataset", type=Path, required=True, help="source output_dir")
    p.add_argument("--stride", type=int, required=True)
    p.add_argument("--offset", type=int, default=0)
    p.add_argument("--out-raw", type=Path, default=None)
    p.add_argument("--out-dataset", type=Path, default=None)
    p.add_argument("--seg-uid", default="cpm2")
    p.add_argument("--gt-label", default="ctc")
    p.add_argument(
        "--arrays",
        default=",".join(DEFAULT_SEG_ARRAYS),
        help="comma-separated segmentation arrays (affinities is off by default)",
    )
    p.add_argument("--spot-check", type=int, default=3)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--overwrite", action="store_true")
    return p.parse_args()


def default_out(path: Path, stride: int) -> Path:
    """``02_cells.zarr`` -> ``02_cells_dt3.zarr``; ``02_cells`` -> ``02_cells_dt3``."""
    stem = path.name[: -len(path.suffix)] if path.suffix else path.name
    return path.with_name(f"{stem}_dt{stride}{path.suffix}")


def main():
    args = parse_args()
    out_raw = args.out_raw or default_out(args.raw, args.stride)
    out_dataset = args.out_dataset or default_out(args.dataset, args.stride)
    arrays = [a.strip() for a in args.arrays.split(",") if a.strip()]

    src_raw = zarr.open(str(args.raw), mode="r")
    frames = kept_frames(src_raw.shape[0], args.stride, args.offset)

    # Cross-check the three stores' frame counts BEFORE anything is written: if they
    # were never aligned, subsampling would misalign them silently.
    seg_dir = args.dataset / "segmentation" / args.seg_uid
    gt_dir = args.dataset / "gt" / args.gt_label
    src_frag = zarr.open(str(seg_dir / "data.zarr"), mode="r")["fragments"]
    src_gt_seg = zarr.open(str(gt_dir / "correct_seg.zarr"), mode="r")
    counts = {
        "raw": src_raw.shape[0],
        "fragments": src_frag.shape[0],
        "correct_seg": src_gt_seg.shape[0],
    }
    if len(set(counts.values())) != 1:
        raise ValueError(
            f"the source stores disagree on the frame count: {counts}. They were never "
            f"aligned, so subsampling them with one frame list would misalign them."
        )

    print(
        f"stride {args.stride}, offset {args.offset}: "
        f"{len(frames)} of {counts['raw']} frames, {frames[:3]}...{frames[-1]}"
    )
    print(f"  raw      {args.raw}  ->  {out_raw}")
    print(f"  dataset  {args.dataset}  ->  {out_dataset}")
    print(f"  seg      {args.seg_uid}, arrays {arrays}")
    print(f"  gt       {args.gt_label}")

    flow_root = args.dataset / "opticalflow"
    if flow_root.is_dir() and any(flow_root.iterdir()):
        print(
            "  NOTE: the source has optical flow, which is NOT carried over. "
            "flow_raw[t] is the displacement t -> t+1 of the source movie; "
            "recompute it on the subsampled raw."
        )

    ds = Dataset(output_dir=out_dataset, raw_path=out_raw)
    # Refuse a pre-existing run or GT before any work, not after.
    if not args.overwrite:
        ds.check_new_run("segmentation", args.seg_uid)
        if (out_dataset / "gt" / args.gt_label).exists():
            raise FileExistsError(out_dataset / "gt" / args.gt_label)

    if args.dry_run:
        print("dry run: nothing written")
        return

    print("raw ...", flush=True)
    raw_info = subsample_array(
        src_raw,
        frames,
        path=out_raw,
        time_scale_factor=args.stride,
        overwrite=args.overwrite,
    )
    # Writes raw.toml from the live subsampled raw -- or, on a rerun, compares against
    # it, so a stride mismatch raises here rather than inside a GPU flow job.
    ds.bind_raw()

    print("segmentation ...", flush=True)
    seg_info = subsample_segmentation_run(
        seg_dir,
        out_dataset / "segmentation" / args.seg_uid,
        frames,
        stride=args.stride,
        offset=args.offset,
        arrays=arrays,
        raw_path=out_raw,
        output_dir=out_dataset,
        overwrite=args.overwrite,
    )

    print("ground truth ...", flush=True)
    gt_info = subsample_gt(
        gt_dir,
        out_dataset / "gt" / args.gt_label,
        args.stride,
        args.offset,
        overwrite=args.overwrite,
    )

    verify(args, out_raw, out_dataset, src_raw, src_frag, src_gt_seg, frames, gt_info)

    info = {
        "source_dataset": str(args.dataset),
        "source_raw": str(args.raw),
        "raw": str(out_raw),
        "stride": args.stride,
        "offset": args.offset,
        "n_frames": len(frames),
        "n_source_frames": counts["raw"],
        "frames": frames,
        "raw_array": raw_info,
        "segmentation": {args.seg_uid: seg_info},
        "gt": {args.gt_label: gt_info},
        "created": datetime.now(UTC).astimezone().isoformat(timespec="seconds"),
    }
    (out_dataset / "subsample.json").write_text(json.dumps(info, indent=2))
    print(f"\nwrote {out_dataset}/subsample.json")
    print(
        f"GT: {gt_info['nodes']} nodes / {gt_info['edges']} edges "
        f"(source {gt_info['source_nodes']} / {gt_info['source_edges']})"
    )
    print(
        f"merge history: {seg_info['merge_history']['rows_out']} of "
        f"{seg_info['merge_history']['rows_in']} rows"
    )


def time_scale(arr):
    return next(a for a in get_axes_metadata(arr) if a.get("type") == "time")["scale"]


def verify(args, out_raw, out_dataset, src_raw, src_frag, src_gt_seg, frames, gt_info):
    """Everything that can be checked without another job, before subsample.json."""
    print("verifying ...", flush=True)
    new_raw = zarr.open(str(out_raw), mode="r")
    seg_root = zarr.open(
        str(out_dataset / "segmentation" / args.seg_uid / "data.zarr"), mode="r"
    )
    new_frag = seg_root["fragments"]
    new_gt_seg = zarr.open(
        str(out_dataset / "gt" / args.gt_label / "correct_seg.zarr"), mode="r"
    )

    for name, arr in (
        ("raw", new_raw),
        ("fragments", new_frag),
        ("correct_seg", new_gt_seg),
    ):
        if arr.shape[0] != len(frames):
            raise ValueError(
                f"{name} has {arr.shape[0]} frames, expected {len(frames)}"
            )

    # The exact check run_tracking.check_seg_axes_match_raw makes, made now: a
    # mismatch here would otherwise surface only when a tracking job starts.
    diff = axes_mismatch(get_axes_metadata(new_frag), get_axes_metadata(new_raw))
    if diff:
        raise ValueError(f"subsampled fragments vs raw axes disagree: {diff}")
    t_scale = time_scale(new_raw)
    src_t = time_scale(src_raw)
    if abs(t_scale - src_t * args.stride) > 1e-9:
        raise ValueError(f"time scale {t_scale}, expected {src_t} * {args.stride}")

    if gt_info["frames"] != frames:
        raise ValueError("the GT was built from a different frame list")

    n = max(1, args.spot_check)
    idx = sorted(
        {0, len(frames) - 1, *np.linspace(0, len(frames) - 1, n).astype(int).tolist()}
    )
    for i in idx:
        f = frames[i]
        if not np.array_equal(np.asarray(new_frag[i]), np.asarray(src_frag[f])):
            raise ValueError(f"fragments[{i}] != source fragments[{f}]")
        if not np.array_equal(np.asarray(new_raw[i]), np.asarray(src_raw[f])):
            raise ValueError(f"raw[{i}] != source raw[{f}]")
        if not np.array_equal(np.asarray(new_gt_seg[i]), np.asarray(src_gt_seg[f])):
            raise ValueError(f"correct_seg[{i}] != source correct_seg[{f}]")
    print(f"  content spot check ok on kept indices {idx}")


if __name__ == "__main__":
    main()
