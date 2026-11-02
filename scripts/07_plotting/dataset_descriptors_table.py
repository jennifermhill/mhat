"""Fig. 2-style table of dataset descriptors: the 20 CTC datasets plus ours.

Reads the spec of ``scripts/05_evaluation/compute_dataset_descriptors.py`` (run that
first): the CTC values come from the paper's Source Data Fig. 2 sheet
(``ctc_source_xlsx``, MaÅ¡ka et al. 2023), ours and the CTC rows' Disp from the JSONs in
``cache_dir``. Our rows are ``row_order``; a row whose inputs are still ``"<fill in>"``
is skipped.

Coloring is the sheet's conditional formatting: per column, red #FF3838 -> yellow
#FFFF38 -> green #3FAF46 (linear RGB) over the min..max of the CTC values left inside
the Tukey fences (Q1/Q3 at p = (n/4)/(n-1) and 1 - p, fences 1.5 IQR); values outside
the fences are dark green #127622 (good side) or dark red #C9211E (bad side); Y red,
N green; NA white. Higher is better for SNR, CR, Res, Sha, Spa, Ove, lower for Heti,
Hetb, Cha, Disp, Mit. The scale is set by the CTC rows only, so our rows never recolor
a CTC cell; a value of ours past the CTC min/max but inside the fences takes the end
color. The rule is checked against the hand-set outlier fills of the sheet on every
run, and a mismatch raises.

Disp is ours (``mhat.evaluation.dataset_descriptors``), not a CTC measure: its CTC
values come from the CTC training videos, NA where no ``ctc_disp`` entry exists.

Usage: python dataset_descriptors_table.py <spec.toml> [--output out.png]
"""

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import openpyxl
import pandas as pd
import toml
from plot_spec import PLACEHOLDER

CTC_NUMERIC = ["SNR", "CR", "Heti", "Hetb", "Res", "Sha", "Spa", "Cha", "Ove", "Mit"]
NUMERIC = [*CTC_NUMERIC[:9], "Disp", *CTC_NUMERIC[9:]]
QUAL = ["Syn", "Ent/Leav", "Apo", "Deb"]
HIGHER_BETTER = {"SNR", "CR", "Res", "Sha", "Spa", "Ove"}
RED, YELLOW, GREEN = (
    np.array([255, 56, 56]),
    np.array([255, 255, 56]),
    np.array([63, 175, 70]),
)
DARK_GREEN, DARK_RED = "#127622", "#C9211E"
# Layout of the source sheet: values in rows 3-22 (header row 2), the hand-filled copy
# of the table from row 47.
CTC_ROWS, FILL_ROW0 = slice(2, 22), 47


def hexcolor(rgb):
    return "#" + "".join(f"{round(c):02X}" for c in rgb)


def column_scale(values):
    v = np.array([x for x in values if x is not None and np.isfinite(x)], float)
    p = (len(v) / 4) / (len(v) - 1)
    q1, q3 = np.percentile(v, 100 * p), np.percentile(v, 100 * (1 - p))
    lo, hi = q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)
    kept = v[(v >= lo) & (v <= hi)]
    return {"fence_lo": lo, "fence_hi": hi, "min": kept.min(), "max": kept.max()}


def cell_color(x, col, sc):
    if x is None or not np.isfinite(x):
        return "#FFFFFF"
    good_high = col in HIGHER_BETTER
    if x < sc["fence_lo"]:
        return DARK_RED if good_high else DARK_GREEN
    if x > sc["fence_hi"]:
        return DARK_GREEN if good_high else DARK_RED
    lo_c, hi_c = (RED, GREEN) if good_high else (GREEN, RED)
    mid = (sc["min"] + sc["max"]) / 2
    x = min(max(x, sc["min"]), sc["max"])
    if x <= mid:
        f = (x - sc["min"]) / (mid - sc["min"])
        return hexcolor(lo_c + f * (YELLOW - lo_c))
    f = (x - mid) / (sc["max"] - mid)
    return hexcolor(YELLOW + f * (hi_c - YELLOW))


def fmt(x):
    if x is None or not np.isfinite(x):
        return "NA"
    if x == 0:
        return "0"
    return f"{x:.3g}" if abs(x) < 1000 else f"{x:,.0f}"


def load_ctc(xlsx, cache):
    df = pd.read_excel(xlsx, header=None)
    ctc = df.iloc[CTC_ROWS, :15].copy()
    ctc.columns = ["Name", *CTC_NUMERIC, *QUAL]
    ctc["Name"] = ctc["Name"].str.strip()
    for c in CTC_NUMERIC:
        ctc[c] = pd.to_numeric(ctc[c], errors="coerce")
    for c in QUAL:
        ctc[c] = ctc[c].astype(str).str.strip()
    disp = []
    for name in ctc["Name"]:
        path = cache / f"ctc_disp_{name}.json"
        disp.append(json.loads(path.read_text())["Disp"] if path.is_file() else np.nan)
    ctc["Disp"] = disp
    return ctc


def check_outlier_fills(xlsx, ctc, scales):
    ws = openpyxl.load_workbook(xlsx).active
    mismatches = []
    for i in range(len(ctc)):
        for j, c in enumerate(CTC_NUMERIC):
            fill = ws.cell(FILL_ROW0 + i, 2 + j).fill.fgColor.rgb
            ours = cell_color(ctc[c].iloc[i], c, scales[c])
            outlier = fill in ("FF127622", "FFC9211E") or ours in (DARK_GREEN, DARK_RED)
            if outlier and ("#" + fill[2:]) != ours:
                mismatches.append((ctc["Name"].iloc[i], c, fill, ours))
    if mismatches:
        raise RuntimeError(
            f"coloring rule disagrees with the sheet's outlier fills: {mismatches}"
        )


def our_rows(spec, cache):
    rows = []
    for name in spec.get("row_order", []):
        ds = spec["datasets"][name]
        if PLACEHOLDER in ds.values():
            print(f"{name}: inputs are still {PLACEHOLDER!r}, row skipped")
            continue
        path = cache / f"{name}.json"
        if not path.is_file():
            raise FileNotFoundError(
                f"{path} is missing; run compute_dataset_descriptors.py first"
            )
        m = json.loads(path.read_text())
        vals = {c: (m[c]["mean"] if isinstance(m[c], dict) else m[c]) for c in NUMERIC}
        rows.append(
            (
                ds.get("label", name),
                [vals[c] for c in NUMERIC],
                [ds["qualitative"][c] for c in QUAL],
            )
        )
    return rows


def render(rows, n_ctc, scales, out):
    widths = [2.6] + [0.85] * len(NUMERIC) + [0.75] * len(QUAL)
    x0 = np.concatenate([[0], np.cumsum(widths)])
    nrows = len(rows)
    fig, ax = plt.subplots(figsize=(sum(widths) * 0.95, (nrows + 1.6) * 0.3))
    ax.set_xlim(0, x0[-1])
    ax.set_ylim(nrows + 0.35, -1.5)
    ax.axis("off")
    for k, h in enumerate(["Dataset", *NUMERIC, *QUAL]):
        ax.text(
            x0[k] + (0.08 if k == 0 else widths[k] / 2),
            -0.95,
            h,
            ha="left" if k == 0 else "center",
            va="center",
            fontsize=8.5,
            fontweight="bold",
            color="#1A1A1A",
        )
    for r, (name, nums, quals) in enumerate(rows):
        ours = r >= n_ctc
        y = r + (0.35 if ours else 0)
        ax.text(
            x0[0] + 0.08,
            y,
            name,
            ha="left",
            va="center",
            fontsize=8,
            color="#1A1A1A",
            fontweight="bold" if ours else "normal",
        )
        cells = [
            (c, v, cell_color(v, c, scales[c]))
            for c, v in zip(NUMERIC, nums, strict=False)
        ]
        cells += [
            (c, q, "#FF3838" if q == "Y" else "#3FAF46" if q == "N" else "#FFFFFF")
            for c, q in zip(QUAL, quals, strict=False)
        ]
        for k, (c, v, color) in enumerate(cells, start=1):
            ax.add_patch(
                plt.Rectangle(
                    (x0[k] + 0.02, y - 0.46),
                    widths[k] - 0.04,
                    0.92,
                    facecolor=color,
                    edgecolor="none",
                )
            )
            ink = "#FFFFFF" if color in (DARK_GREEN, DARK_RED) else "#1A1A1A"
            ax.text(
                x0[k] + widths[k] / 2,
                y,
                v if c in QUAL else fmt(v),
                ha="center",
                va="center",
                fontsize=7.5,
                color=ink,
            )
    ax.plot([0, x0[-1]], [n_ctc - 0.5 + 0.17] * 2, color="#555555", lw=1)
    fig.tight_layout(pad=0.3)
    out.parent.mkdir(parents=True, exist_ok=True)
    for ext in (".png", ".svg"):
        fig.savefig(out.with_suffix(ext), dpi=200)
    print(f"wrote {out.with_suffix('.png')} and .svg")


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("spec")
    parser.add_argument("--output", help="overrides the spec's output_png")
    args = parser.parse_args()
    spec = toml.load(args.spec)
    cache = Path(spec["cache_dir"])
    xlsx = spec["ctc_source_xlsx"]

    ctc = load_ctc(xlsx, cache)
    scales = {c: column_scale(ctc[c].tolist()) for c in NUMERIC}
    check_outlier_fills(xlsx, ctc, scales)
    rows = [
        (r["Name"], [r[c] for c in NUMERIC], [r[c] for c in QUAL])
        for _, r in ctc.iterrows()
    ]
    rows += our_rows(spec, cache)
    render(rows, len(ctc), scales, Path(args.output or spec["output_png"]))


if __name__ == "__main__":
    main()
