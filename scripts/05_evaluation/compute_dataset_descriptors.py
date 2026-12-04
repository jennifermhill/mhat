"""Compute the CTC dataset descriptors (+ Disp) for every dataset of a spec.

Writes one JSON per dataset to the spec's ``cache_dir`` (``<name>.json``), and one per
CTC dataset whose Disp is computed from its CTC ground truth
(``ctc_disp_<dataset>.json``). ``scripts/07_plotting/dataset_descriptors_table.py``
renders the table from them. Existing JSONs are kept unless ``--overwrite``.

Ground truth only. A dataset needs ``raw_path``, ``gt_tracks`` and ``gt_seg``; both GT
paths must lie in a ``gt`` directory and in no ``tracking`` / ``ssvm`` one. The single
exception is a dataset without segmentation GT (primary NK cells): ``pred_seg`` plus
``seg_exception = "<why>"`` in place of ``gt_seg``. Per-object statistics then use only
the predicted masks that GT points land on, and the JSON records the exception. A
dataset whose inputs are still ``"<fill in>"`` is skipped.

The voxel size is the raw zarr's (``mhat.utils.get_axes_metadata``); GT positions are
world units in the same frame. A GT geff declaring a different scale is reported in
the JSON (``gt_declared_scale`` / ``gt_scale_matches_raw``); primary_nk_cells' GT
declared unit scale while storing micrometers until that was corrected 2026-12-04.

Spec (TOML):
  ctc_source_xlsx = ".../maska2023_fig2_source_data.xlsx"   # read by the table script
  cache_dir = ".../dataset_descriptors"
  output_png = ".../dataset_descriptors.png"
  row_order = ["nc281_sparse_test", "nk_cells"]             # our rows, top to bottom

  [ctc_disp."Fluo-C3DL-MDA231"]     # CTC row name, as in the source sheet
  videos = [{gt_dir = ".../01_GT", mask_dir = ".../01_ST/SEG",
             scale = [6.0, 1.242, 1.242]}]
  # optional per video: max_mask_files = 10 (evenly thin large ST folders)

  [datasets.nc281_sparse_test]
  label = "NC281-sparse (test)"
  raw_path = ".../02_nuclei_denoised_test.zarr"
  gt_tracks = ".../gt/manual/correct_tracks.zarr"
  gt_seg = ".../gt/manual/correct_seg.zarr"
  qualitative = {Syn = "N", "Ent/Leav" = "Y", Apo = "N", Deb = "N"}

Usage: python compute_dataset_descriptors.py <spec.toml> [--only NAME ...] [--overwrite]
"""

import argparse
import json
from pathlib import Path

import numpy as np
import toml
import zarr

from mhat.evaluation.dataset_descriptors import (
    compute_descriptors,
    ctc_displacement,
    read_tracks,
)
from mhat.utils import get_axes_metadata

PLACEHOLDER = "<fill in>"  # same marker as scripts/07_plotting/plot_spec.py
FORBIDDEN_GT_PARTS = {"tracking", "ssvm"}


def check_gt_path(path, key):
    parts = {p.lower() for p in Path(path).parts}
    if "gt" not in parts or parts & FORBIDDEN_GT_PARTS:
        raise ValueError(
            f"{key} = {path} is not a ground truth: it must lie in a 'gt' directory "
            "and in no 'tracking'/'ssvm' one. Only a missing segmentation GT may be "
            "replaced, by pred_seg + seg_exception."
        )


def dataset_inputs(name, ds):
    """(raw_path, tracks, seg, objects, exception), or None while a placeholder."""
    keys = ["raw_path", "gt_tracks", "gt_seg" if "gt_seg" in ds else "pred_seg"]
    missing = [k for k in ("raw_path", "gt_tracks") if k not in ds]
    if missing:
        raise KeyError(f"dataset {name} needs {missing}")
    if PLACEHOLDER in [ds.get(k) for k in keys]:
        return None
    check_gt_path(ds["gt_tracks"], "gt_tracks")
    if "gt_seg" in ds:
        if "pred_seg" in ds or "seg_exception" in ds:
            raise ValueError(
                f"dataset {name}: give gt_seg or pred_seg + seg_exception, not both"
            )
        check_gt_path(ds["gt_seg"], "gt_seg")
        return ds["raw_path"], ds["gt_tracks"], ds["gt_seg"], "all", None
    if "pred_seg" not in ds or not ds.get("seg_exception"):
        raise ValueError(
            f"dataset {name}: without gt_seg it needs pred_seg and seg_exception"
        )
    return (
        ds["raw_path"],
        ds["gt_tracks"],
        ds["pred_seg"],
        "gt_points",
        ds["seg_exception"],
    )


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("spec")
    parser.add_argument(
        "--only", nargs="+", help="dataset / CTC row names to (re)compute"
    )
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    spec = toml.load(args.spec)
    cache = Path(spec["cache_dir"])
    cache.mkdir(parents=True, exist_ok=True)

    def wanted(name, out):
        if args.only and name not in args.only:
            return False
        if out.exists() and not args.overwrite:
            print(f"{name}: {out} exists, kept (pass --overwrite to recompute)")
            return False
        return True

    for row, entry in spec.get("ctc_disp", {}).items():
        out = cache / f"ctc_disp_{row}.json"
        if not wanted(row, out):
            continue
        videos = [
            ctc_displacement(
                v["gt_dir"],
                v["mask_dir"],
                v["scale"],
                v.get("max_mask_files", 0),
                echo=lambda s: None,
            )
            for v in entry["videos"]
        ]
        result = {
            "row": row,
            "videos": videos,
            "Disp": float(np.mean([v["Disp"]["mean"] for v in videos])),
        }
        out.write_text(json.dumps(result, indent=2))
        print(f"{row}: Disp {result['Disp']:.3f} over {len(videos)} video(s) -> {out}")

    for name, ds in spec.get("datasets", {}).items():
        out = cache / f"{name}.json"
        if not wanted(name, out):
            continue
        inputs = dataset_inputs(name, ds)
        if inputs is None:
            print(f"{name}: inputs are still {PLACEHOLDER!r}, skipped")
            continue
        raw_path, tracks_path, seg_path, objects, exception = inputs
        raw = zarr.open(raw_path, mode="r")
        seg = zarr.open(seg_path, mode="r")
        axes = get_axes_metadata(raw)
        scale = np.array([float(a["scale"]) for a in axes if a.get("type") == "space"])
        graph, names, gt_scale = read_tracks(tracks_path)
        if len(names) != len(scale):
            raise ValueError(f"{name}: GT axes {names} vs raw spatial scale {scale}")
        result = compute_descriptors(
            raw,
            seg,
            graph,
            names,
            scale,
            objects=objects,
            echo=lambda s: print(f"  {s}", flush=True),
        )
        result.update(
            {
                "name": name,
                "label": ds.get("label", name),
                "raw_path": raw_path,
                "tracks": tracks_path,
                "seg": seg_path,
                "seg_exception": exception,
                "gt_declared_scale": gt_scale.tolist(),
                "gt_scale_matches_raw": bool(np.allclose(gt_scale, scale)),
            }
        )
        out.write_text(json.dumps(result, indent=2))
        snr, ove, disp = (result[k]["mean"] for k in ("SNR", "Ove", "Disp"))
        print(f"{name}: SNR {snr:.3g}, Ove {ove:.3g}, Disp {disp:.3g} -> {out}")


if __name__ == "__main__":
    main()
