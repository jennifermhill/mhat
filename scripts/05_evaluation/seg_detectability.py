"""Score a segmentation run by whether its candidate pool can detect the GT.

Answers the question the tracking diagnostics cannot: for each ground-truth
node, is there *any* hypothesis in the segmentation the tracker could have
matched it to? The matcher, its threshold and the GT come from ``--eval-config``,
an eval config written exactly as for ``evaluate_tracks.py`` (the tracking eval
config itself works; keys this does not need are ignored). So the recall here is
the ceiling on the node recall that eval would give any tracking of this
segmentation. See ``mhat.evaluation.seg_detectability`` for the criteria and for
how the three candidate pools it reports differ.

    conda run -n mhat-cluster --no-capture-output python -u \\
        scripts/05_evaluation/seg_detectability.py \\
        --seg-dir     .../Fluo-N3DL-DRO/01_nuclei_short/segmentation/<uid> \\
        --eval-config .../eval_config.toml

``--size-threshold`` / ``--min-cost`` / ``--max-cost`` must mirror the *tracking*
config the segmentation is destined for (``size_threshold``, ``min_merge_cost``,
``max_merge_cost``), since they define the pool the solver sees.

``--cell-volume`` is the volume of ONE cell in voxels, and a tight candidate
bigger than ``--over-merge-ratio`` of them is counted as fused with a neighbor.
There is no default: on every CTC-converted ground truth the GT mask is a seed
marker, not a cell outline (9 voxels against a ~1300-voxel nucleus on
Fluo-N3DL-TRIC), so nothing in the GT gives a cell's volume. Without it the
over-merge counts are reported as not measured rather than guessed. Take the
number from the dataset's ``SEG`` annotation, or from
``scripts/05_evaluation/compute_dataset_descriptors.py``; when the GT masks
themselves outline whole cells, the report prints their median volume to use.

``--baseline`` takes another run's ``detectability.json`` and adds a per-node
comparison: how many GT nodes that were undetectable before are detectable now,
and how many regressed the other way. Both must be scored under the same
criterion.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import toml

from mhat.dataset import require_complete
from mhat.evaluation.seg_detectability import (
    DEFAULT_OVER_MERGE_RATIO,
    criterion_of,
    detected_markers,
    evaluate,
    make_criterion,
    matching_settings,
    summarize,
    write_results,
)


def compare(payload, baseline_path):
    """Per-node gained/lost against a baseline run's detectability.json."""
    with open(baseline_path) as handle:
        baseline = json.load(handle)
    if criterion_of(baseline) != criterion_of(payload):
        raise SystemExit(
            f"{baseline_path} was scored under a different criterion "
            f"({criterion_of(baseline)}); rescore it with the same eval config."
        )
    now, before = detected_markers(payload), detected_markers(baseline)
    gained, lost = sorted(now - before), sorted(before - now)
    return {
        "baseline": baseline.get("label", str(baseline_path)),
        "gained": len(gained),
        "lost": len(lost),
        "net": len(gained) - len(lost),
        "gained_detail": [{"t": t, "marker": m} for t, m in gained],
        "lost_detail": [{"t": t, "marker": m} for t, m in lost],
    }


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--seg-dir",
        required=True,
        help="segmentation run dir (holds data.zarr + merge_history.csv)",
    )
    parser.add_argument(
        "--eval-config",
        required=True,
        help="eval config TOML: matcher, its threshold, gt_tracks, gt_seg",
    )
    parser.add_argument(
        "--n-frames",
        type=int,
        default=None,
        help="limit to the first N frames (default: all in the run)",
    )
    parser.add_argument("--size-threshold", type=int, default=20)
    parser.add_argument(
        "--cell-volume",
        type=float,
        default=None,
        help="volume of one cell in voxels; without it the "
        "over-merge counts are not measured",
    )
    parser.add_argument(
        "--over-merge-ratio",
        type=float,
        default=DEFAULT_OVER_MERGE_RATIO,
        help="a candidate bigger than this many cells is fused "
        f"(default {DEFAULT_OVER_MERGE_RATIO})",
    )
    parser.add_argument("--min-cost", type=float, default=0.0)
    parser.add_argument("--max-cost", type=float, default=1.0)
    parser.add_argument(
        "--out-dir", default=None, help="default: <seg-dir>/detectability"
    )
    parser.add_argument("--label", default=None, help="default: the seg dir name")
    parser.add_argument(
        "--baseline",
        default=None,
        help="another run's detectability.json, for a gained/lost diff",
    )
    args = parser.parse_args()

    settings = matching_settings(toml.load(args.eval_config))
    seg_dir = Path(args.seg_dir)
    # launch_seg_sweep.py starts this job when the seg job *ends*, whatever its
    # exit status. A killed seg run has partial fragments or no merge history
    # (read as "no merges"), so scoring it would rank it as a poor segmentation.
    require_complete(seg_dir, "Segmentation run")
    label = args.label or seg_dir.name
    out_dir = Path(args.out_dir) if args.out_dir else seg_dir / "detectability"
    criterion = make_criterion(
        settings,
        args.size_threshold,
        args.min_cost,
        args.max_cost,
        cell_volume=args.cell_volume,
        over_merge_ratio=args.over_merge_ratio,
    )

    print(f"Scoring {seg_dir}")
    per_frame = evaluate(
        seg_dir,
        settings,
        n_frames=args.n_frames,
        size_threshold=args.size_threshold,
        min_cost=args.min_cost,
        max_cost=args.max_cost,
    )
    summary = summarize(
        per_frame,
        cell_volume=args.cell_volume,
        over_merge_ratio=args.over_merge_ratio,
    )
    report = write_results(out_dir, label, per_frame, summary, criterion)
    print()
    print(report)

    if args.baseline:
        payload = {
            "criterion": criterion,
            "per_frame": [{str(k): v for k, v in f.items()} for f in per_frame],
        }
        diff = compare(payload, args.baseline)
        with open(out_dir / "detectability_vs_baseline.json", "w") as handle:
            json.dump(diff, handle)
        print()
        print(
            f"vs baseline {diff['baseline']}: "
            f"+{diff['gained']} / -{diff['lost']} = net {diff['net']:+d}"
        )

    print(f"\nWrote {out_dir}")


if __name__ == "__main__":
    main()
