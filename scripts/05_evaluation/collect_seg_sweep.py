"""Collect a segmentation sweep's detectability results into ``results.csv``.

Reads the manifest ``launch_seg_sweep.py`` wrote, pulls each finished run's
``detectability/detectability.json``, and writes one row per run next to the
manifest, best first. The same table is printed.

Detection is judged by the matcher in the sweep's ``[eval]`` stub (``ctc``,
``iou`` or ``point``, with its threshold), the same one the dataset's tracking
eval uses, and the criterion is printed above the table. Runs scored under
different criteria are refused rather than ranked together.

Columns:

- ``recall``: gated recall, the fraction of GT nodes some candidate in the
  tracker's pool matches. It is the ceiling on node recall for any tracking of
  that segmentation under that eval, and runs are ranked on it.
- ``misses``: GT nodes no candidate matches.
- ``gained`` / ``lost``: GT nodes detected here but not in the sweep's
  ``baseline`` run, and the reverse. Recall can stay flat while both are large,
  which means the run traded one set of cells for another.
- ``over_merge_rate``: the fraction of detected GT nodes whose smallest
  matching candidate is bigger than ``over_merge_ratio`` whole cells, i.e.
  fused with a neighbor. It breaks ties in recall. **Blank unless the sweep set
  ``[detectability] cell_volume``** — a cell's volume cannot be read off the
  ground truth, because a CTC GT mask is a seed marker, not a cell outline, so
  without it the column is not measured rather than guessed. Each run's
  ``detectability_report.txt`` says so, and its ``detectability.json`` carries
  ``tight_volume_median`` / ``tight_volume_p90`` so a finished sweep can be
  re-thresholded without re-scoring.

Everything else (collisions, size ratios, offsets, frag/ungated recall) stays in
each run's ``detectability.json``.

    conda run -n mhat-cluster --no-capture-output python -u \\
        scripts/05_evaluation/collect_seg_sweep.py <manifest.toml>
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import toml

from mhat.dataset import is_complete
from mhat.evaluation.seg_detectability import (
    criterion_of,
    describe_criterion,
    detected_markers,
)

FIELDS = ("label", "recall", "misses", "gained", "lost", "over_merge_rate")


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("manifest")
    args = parser.parse_args()

    manifest = toml.load(args.manifest)
    sweep_dir = Path(manifest["sweep_dir"])
    baseline = manifest.get("baseline", "")

    loaded, unfinished, missing = {}, [], []
    for record in manifest["runs"]:
        seg_dir = Path(record["seg_dir"])
        # A seg job that started and never finished (completed = false) left a
        # partial pool; any json scored from it is meaningless.
        if (seg_dir / "config.toml").is_file() and not is_complete(seg_dir):
            unfinished.append(record["label"])
            continue
        path = seg_dir / "detectability" / "detectability.json"
        if not path.is_file():
            missing.append(record["label"])
            continue
        with open(path) as handle:
            loaded[record["label"]] = json.load(handle)
    if not loaded:
        raise SystemExit("no detectability.json found for any finished run")

    # One table means one criterion: a run scored with another matcher,
    # threshold, GT or pool has numbers (and GT node ids) that don't compare.
    by_criterion = {}
    for label, payload in loaded.items():
        key = json.dumps(criterion_of(payload), sort_keys=True)
        by_criterion.setdefault(key, []).append(label)
    if len(by_criterion) > 1:
        groups = "\n".join(
            f"  {', '.join(labels)}: {describe_criterion(json.loads(key))}"
            for key, labels in by_criterion.items()
        )
        raise SystemExit(
            f"These runs were scored under different criteria; rescore them "
            f"with the same [eval] and [detectability]:\n{groups}"
        )
    criterion = criterion_of(next(iter(loaded.values())))

    base = detected_markers(loaded[baseline]) if baseline in loaded else None
    rows = []
    for label, payload in loaded.items():
        summary = payload["summary"]
        row = {
            "label": label,
            "recall": round(summary["recall"]["gated"], 4),
            "misses": len(summary["misses"]),
            "gained": "",
            "lost": "",
            # None under `point` or with nothing detected; absent from jsons
            # scored before the metric existed.
            "over_merge_rate": (
                round(summary["over_merge_rate"], 4)
                if summary.get("over_merge_rate") is not None
                else ""
            ),
        }
        if base is not None:
            here = detected_markers(payload)
            row["gained"] = len(here - base)
            row["lost"] = len(base - here)
        rows.append(row)

    # Recall is the constraint, so it ranks first; an empty pool sorts last.
    rows.sort(
        key=lambda row: (
            -row["recall"],
            row["over_merge_rate"] if row["over_merge_rate"] != "" else float("inf"),
        )
    )

    results_path = sweep_dir / "results.csv"
    with open(results_path, "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    print(describe_criterion(criterion))
    width = max(len("label"), *(len(row["label"]) for row in rows)) + 2
    print(f"{'label':<{width}}" + "".join(f"{f:>16}" for f in FIELDS[1:]))
    for row in rows:
        print(
            f"{row['label']:<{width}}" + "".join(f"{row[f]!s:>16}" for f in FIELDS[1:])
        )
    if baseline:
        print(f"\ngained/lost are against '{baseline}'.")
    if unfinished:
        print(
            f"Left out, seg run unfinished (rerun with --retry): "
            f"{', '.join(unfinished)}"
        )
    if missing:
        print(f"No results yet for: {', '.join(missing)}")
    print(f"Wrote {results_path}")


if __name__ == "__main__":
    main()
