"""Hand-tuned vs SSVM-fit comparison figure across datasets.

Renders a single grouped bar chart: one x-group per dataset, one bar per
condition in `condition_order` (default: the order of [conditions.*]). Because
the primary metric differs per dataset (TRA for a CTC-matched dataset, TE for a
point-matched one), each dataset carries its own
`json_path`, and its group label names the dataset. Bar colors encode the
condition (hand-tuned vs SSVM), shared across datasets, so a single legend reads
the whole figure. Formatting matches the MHAT-vs-other-methods figures: light
y-grid, no bar outlines, darker blue first / orange second, no title.

Config schema (TOML) -- see configs/evaluation/ssvm_vs_handtuned.toml:

    output_png   = "..."
    suptitle     = ""           # empty -> no title
    ylabel       = "Score (higher is better)"
    dataset_order = ["mda231", "nc281_train"]
    condition_order = ["ssvm", "hand_tuned"]   # optional

    [conditions.hand_tuned]  # shared style for the hand-tuned bar
    label = "Hand-tuned"
    color = "#0072B2"
    [conditions.ssvm]
    label = "SSVM-fit"
    color = "#E69F00"

    [datasets.mda231]
    name        = "MDA231"
    output_dir  = ".../experiments/Fluo-C3DL-MDA231/01_cells"
    json_path   = ["CTCMetrics", "TRA"]
    reduction   = "scalar"      # or "mean"
    [datasets.mda231.hand_tuned]
    run  = "tracking/sweeps/regenF01/runs/baseline"
    eval = "ctc_ctc_2026-09-22_16-18-15"
    [datasets.mda231.ssvm]
    run  = "ssvm/sweeps/stage1_regsweep_regen/runs/regsweep_r05"
    eval = "ctc_ctc_..."

Each condition names its run and exact eval (see plot_spec.py); a placeholder
bar is drawn hatched as "no result", a named eval that is missing raises.

Usage:
    python scripts/07_plotting/ssvm_vs_handtuned_figure.py \
        configs/evaluation/ssvm_vs_handtuned.toml [--output foo.png]
"""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import plot_spec
import toml


def walk_json_path(obj, path):
    cur = obj
    for key in path:
        if not isinstance(cur, dict) or key not in cur:
            available = (
                list(cur.keys()) if isinstance(cur, dict) else type(cur).__name__
            )
            raise KeyError(f"json_path step {key!r} not found; available: {available}")
        cur = cur[key]
    return cur


def reduce_value(value, reduction):
    if reduction == "scalar":
        return float(value)
    if reduction == "mean":
        return float(np.mean(value)) if isinstance(value, list) else float(value)
    raise ValueError(f"unknown reduction: {reduction!r}")


def load_metric(ds_cfg, cond_cfg):
    """The metric value for one (dataset, condition), or None for a placeholder."""
    track_metrics = plot_spec.load_metrics(ds_cfg, cond_cfg)
    if track_metrics is None:
        return None
    return reduce_value(
        walk_json_path(track_metrics, ds_cfg["json_path"]),
        ds_cfg.get("reduction", "scalar"),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", help="Path to ssvm_vs_handtuned.toml")
    parser.add_argument("--output", default=None, help="Override output_png from TOML")
    args = parser.parse_args()

    cfg = toml.load(args.config)
    cond_style = cfg["conditions"]  # {hand_tuned: {label,color}, ssvm: {...}}
    # Bar order within each group; defaults to the order of [conditions.*].
    cond_keys = cfg.get("condition_order", list(cond_style))
    datasets = cfg["datasets"]
    order = cfg.get("dataset_order", list(datasets.keys()))

    # values[cond_key] -> list over datasets
    values = {ck: [] for ck in cond_keys}
    group_labels = []
    for ds_key in order:
        ds_cfg = datasets[ds_key]
        group_labels.append(ds_cfg["name"])
        for ck in cond_keys:
            values[ck].append(load_metric(ds_cfg, ds_cfg[ck]))

    n_groups = len(order)
    x = np.arange(n_groups)
    width = 0.76 / len(cond_keys)

    # Same canvas, dpi and font sizes as gt_amount_curve.py's single-panel curve,
    # which this figure is set beside at the same width.
    _fig, ax = plt.subplots(figsize=(6.5, 5))
    for i, ck in enumerate(cond_keys):
        offset = (i - (len(cond_keys) - 1) / 2) * width
        vals = values[ck]
        plot_vals = [v if v is not None else 0.0 for v in vals]
        bars = ax.bar(
            x + offset,
            plot_vals,
            width,
            label=cond_style[ck]["label"],
            color=cond_style[ck]["color"],
            edgecolor="white",
            linewidth=1.0,  # 2px surface gap between touching bars, no black outline
        )
        for bar, v in zip(bars, vals):
            if v is None:
                bar.set_hatch("xxx")
                bar.set_alpha(0.35)
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    0.02,
                    "no result",
                    rotation=90,
                    ha="center",
                    va="bottom",
                    fontsize=12,
                    color="#444",
                )
            else:
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    v + 0.01,
                    f"{v:.3f}",
                    ha="center",
                    va="bottom",
                    fontsize=13,
                    color="#333333",
                )

    ax.set_xticks(x)
    # The dataset names take the place of the curve's x-axis label, so its size.
    ax.set_xticklabels(group_labels, fontsize=16)
    ax.tick_params(axis="y", labelsize=14)
    ax.set_ylim(0, 1.0)
    ax.set_ylabel(cfg.get("ylabel", "Score (higher is better)"), fontsize=16)
    if cfg.get("suptitle"):
        ax.set_title(cfg["suptitle"], fontsize=18, fontweight="bold")
    # One row above the axes, so it never sits on a bar's value label.
    ax.legend(
        frameon=False,
        fontsize=14,
        loc="lower center",
        bbox_to_anchor=(0.5, 1.0),
        ncol=len(cond_keys),
    )

    ax.spines[["top", "right"]].set_visible(False)
    ax.yaxis.grid(True, color="#e6e6e6", linewidth=0.8)
    ax.set_axisbelow(True)
    plt.tight_layout()

    output_path = Path(args.output or cfg["output_png"])
    output_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=400, bbox_inches="tight")
    print(f"Saved {output_path}")


if __name__ == "__main__":
    main()
