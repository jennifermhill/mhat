"""The TRIC frame-removal curve as a line graph: ours against Ultrack.

Reads the collector's CSV (`collect_dt_curve.py --csv`) and draws TRA against
Delta-t for four conditions. Writes PNG (400 dpi) and PDF.

    python scripts/07_plotting/frame_removal_curve_tric.py
    python scripts/07_plotting/frame_removal_curve_tric.py \
        --csv <path> --output-dir <dir>

Unlike the other figures here it takes no `configs/evaluation/` spec: its input is
the collector's CSV, as `gt_amount_curve.py` reads a `csv_path`. The defaults below
are CLUSTER paths. **From Windows the same tree is `Y:/jennifer/mhat/...`, so pass
`--csv` and `--output-dir` explicitly there** -- a bare run would create literal
`groups/` directories.

House style, matching `scripts/07_plotting/`: Wong colorblind-safe palette, ours
in color and the competitor in gray (as in `ultrack_vs_mhat_nk_cells.toml`),
label/axis 16 pt, ticks and legend 14 pt, top and right spines dropped, y grid
#e6e6e6 behind the data, 400 dpi.

**Line style encodes the motion-correction axis, color encodes the method**, so
the two comparable pairs read off the figure directly: solid = flow-corrected
(ours) / registered (theirs), dashed = neither.

Ultrack has only the three points quoted in Bragantini et al. 2025 (Extended
Data Fig. 2d); the other seven strides are plotted in their figure but not
given numerically, so their lines are drawn through three markers. **That
provenance is no longer stated on the figure itself -- it belongs in the
caption.**
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

REPO = Path(__file__).resolve().parents[2]
# Written by `collect_dt_curve.py --csv`; `logs/` is git-ignored, so this input is
# regenerated rather than tracked.
DEFAULT_CSV = REPO / "logs/tric_dt_sweep/curve.csv"
DEFAULT_OUT = Path(
    "/groups/sgro/sgrolab/jennifer/mhat/experiments/Fluo-N3DL-TRIC/figures"
)

# Bragantini et al. 2025, Extended Data Fig. 2d, as quoted in the main text.
ULTRACK = {
    "registered": {1: 0.929, 5: 0.756, 10: 0.623},
    "unregistered": {1: 0.927, 5: 0.571, 10: 0.443},
}

MHAT_COLOR = "#0072B2"  # Wong blue
ULTRACK_COLOR = "#8C8C8C"  # gray: the competitor, as in ultrack_vs_mhat_nk_cells


def read_curve(path: Path) -> dict[str, dict[int, float]]:
    """{arm: {dt: TRA}} from the collector's CSV."""
    out: dict[str, dict[int, float]] = {}
    with open(path, newline="") as handle:
        for row in csv.DictReader(handle):
            out.setdefault(row["arm"], {})[int(row["dt"])] = float(row["TRA"])
    missing = [a for a in ("flow", "noflow") if len(out.get(a, {})) != 10]
    if missing:
        raise SystemExit(
            f"{path} does not hold all ten strides for {missing}; "
            "re-run collect_dt_curve.py --csv after every eval has landed"
        )
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    ap.add_argument("--output-dir", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--name", default="tric_frame_removal_curve")
    args = ap.parse_args()

    curve = read_curve(args.csv)
    strides = list(range(1, 11))

    fig, ax = plt.subplots(figsize=(7.6, 5.4))

    series = [
        ("Ours (flow)", curve["flow"], MHAT_COLOR, "-", "o", 3.0),
        ("Ours (no flow)", curve["noflow"], MHAT_COLOR, "--", "o", 2.9),
        ("Ultrack (registered)", ULTRACK["registered"], ULTRACK_COLOR, "-", "s", 2.0),
        (
            "Ultrack (unregistered)",
            ULTRACK["unregistered"],
            ULTRACK_COLOR,
            "--",
            "s",
            1.9,
        ),
    ]
    for label, data, color, linestyle, marker, zorder in series:
        xs = sorted(data)
        ax.plot(
            xs,
            [data[x] for x in xs],
            label=label,
            color=color,
            linestyle=linestyle,
            linewidth=2,
            marker=marker,
            markersize=7,
            markerfacecolor=color if linestyle == "-" else "white",
            markeredgecolor=color,
            markeredgewidth=1.8,
            zorder=zorder,
        )

    ax.set_xlabel("Frame interval Δt", fontsize=16)
    ax.set_ylabel("TRA", fontsize=16)
    ax.set_xticks(strides)
    ax.set_xticklabels([str(k) for k in strides])
    ax.set_xlim(0.6, 10.4)
    ax.set_ylim(0, 1.0)
    ax.tick_params(axis="both", labelsize=14)
    ax.spines[["top", "right"]].set_visible(False)
    ax.yaxis.grid(True, color="#e6e6e6", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=14, loc="lower left")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    for suffix in ("png", "pdf"):
        path = args.output_dir / f"{args.name}.{suffix}"
        fig.savefig(path, dpi=400, bbox_inches="tight")
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
