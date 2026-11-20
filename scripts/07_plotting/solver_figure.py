"""Unified solver addition / ablation plot.

Reads each condition's run and eval (see plot_spec.py), condition order, colors,
and metric specs from a solver experiment TOML (solver_ablation.toml or
solver_addition.toml), loads each condition's track_metrics.json, and renders a
bar chart per metric. A placeholder condition is skipped; a named eval that is
missing raises. The same
script drives both experiment types -- the only difference lives in the TOML.

Unlike merge_ablation_figure.py, the condition set varies per dataset, so the
order, labels, and per-bar colors are read from the TOML rather than hardcoded.

Optional per-metric keys (defaults reproduce the original 0-1 score panels):
``json_paths`` (summed, in place of ``json_path``), ``unit_interval = false``
(own y range, labeled "Count"), ``fmt`` (value label format), and
``higher_is_better`` (appends an up/down arrow to the panel title). A table's
``reference`` may also name a condition, to draw the line at that bar.

``--metrics`` plots only the named metric keys (e.g. ``TE``) and, without
``--output``, appends them to the output file name (``..._TE.png``), so the
full figure is kept. ``--no-title`` drops the suptitle. ``--font-scale``
multiplies every font size.

Usage:
    python scripts/07_plotting/solver_figure.py \
        configs/evaluation/solver_ablation.toml --dataset mda231
    python scripts/07_plotting/solver_figure.py \
        configs/evaluation/solver_addition.toml --dataset nc281 --output foo.png
    python scripts/07_plotting/solver_figure.py \
        configs/evaluation/solver_ablation.toml --dataset mda231 \
        --metrics TE --no-title --font-scale 1.5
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
        if isinstance(value, list):
            return float(np.mean(value))
        return float(value)
    raise ValueError(f"unknown reduction: {reduction!r}")


def load_condition_metrics(cond_cfg, dataset_cfg, metric_specs):
    # Each condition names its own eval, so one whose run scored a different
    # metrics file (e.g. point-matched metrics split off as their own eval) just
    # names that eval.
    track_metrics = plot_spec.load_metrics(dataset_cfg, cond_cfg)
    if track_metrics is None:
        return None
    return {
        key: sum(
            reduce_value(walk_json_path(track_metrics, path), spec["reduction"])
            for path in spec.get("json_paths", [spec.get("json_path")])
        )
        for key, spec in metric_specs.items()
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "config", help="Path to solver_ablation.toml or solver_addition.toml"
    )
    parser.add_argument(
        "--dataset",
        required=True,
        help="Top-level dataset key in the TOML (e.g., mda231, nc281)",
    )
    parser.add_argument("--output", default=None, help="Override output_png from TOML")
    parser.add_argument(
        "--metrics",
        nargs="+",
        default=None,
        help="Plot only these metric keys (e.g. TE); default every metric in the TOML",
    )
    parser.add_argument(
        "--no-title", action="store_true", help="Drop the figure suptitle"
    )
    parser.add_argument(
        "--font-scale",
        type=float,
        default=1.0,
        help="Multiply every font size (e.g. 1.5 for a single-panel figure)",
    )
    args = parser.parse_args()

    config = toml.load(args.config)
    if args.dataset not in config:
        raise KeyError(
            f"dataset {args.dataset!r} not in {args.config}; "
            f"available: {list(config.keys())}"
        )
    dataset_cfg = config[args.dataset]

    metric_specs = dataset_cfg["metrics"]
    if args.metrics:
        unknown = [key for key in args.metrics if key not in metric_specs]
        if unknown:
            raise KeyError(
                f"metrics {unknown} not in [{args.dataset}.metrics]; "
                f"available: {list(metric_specs)}"
            )
        metric_specs = {key: metric_specs[key] for key in args.metrics}
    conditions = dataset_cfg["conditions"]
    condition_order = dataset_cfg["condition_order"]
    rotation = dataset_cfg.get("xtick_rotation", 0)
    reference = dataset_cfg.get("reference", "first")  # "first" | "last" | "none"

    # Collect per-condition values in the TOML-specified order.
    labels = []
    colors = []
    plotted = []
    metric_values = {key: [] for key in metric_specs}
    for cond_name in condition_order:
        if cond_name not in conditions:
            print(
                f"warning: condition {cond_name!r} in condition_order but "
                "missing from TOML, skipping"
            )
            continue
        cond_cfg = conditions[cond_name]
        values = load_condition_metrics(cond_cfg, dataset_cfg, metric_specs)
        if values is None:
            print(f"warning: {cond_name!r} is still a placeholder, skipping")
            continue
        labels.append(cond_cfg["label"])
        colors.append(cond_cfg["color"])
        plotted.append(cond_name)
        for key, val in values.items():
            metric_values[key].append(val)

    if not labels:
        raise RuntimeError("every condition is still a placeholder; nothing to plot")

    n_metrics = len(metric_specs)
    fig, axes = plt.subplots(1, n_metrics, figsize=(5 * n_metrics + 1, 5))
    if n_metrics == 1:
        axes = [axes]

    for ax, (key, spec) in zip(axes, metric_specs.items()):
        values = metric_values[key]
        x = np.arange(len(labels))
        bars = ax.bar(x, values, color=colors, edgecolor="black", linewidth=0.5)
        title = spec["display_name"]
        if "higher_is_better" in spec:
            title += " (↑)" if spec["higher_is_better"] else " (↓)"
        ax.set_title(title, fontsize=17 * args.font_scale, fontweight="bold")
        ax.set_xticks(x)
        if rotation:
            ax.set_xticklabels(
                labels, fontsize=14 * args.font_scale, rotation=rotation, ha="right"
            )
        else:
            ax.set_xticklabels(labels, fontsize=14 * args.font_scale)
        ax.tick_params(axis="y", labelsize=13 * args.font_scale)
        unit_interval = spec.get("unit_interval", True)
        top = 1.0 if unit_interval else 1.15 * max(values)
        ax.set_ylim(0, top)
        ax.set_ylabel(
            "Score" if unit_interval else "Count", fontsize=15 * args.font_scale
        )
        if reference == "first":
            ax.axhline(
                y=values[0], color="gray", linestyle="--", linewidth=0.8, alpha=0.5
            )
        elif reference == "last":
            ax.axhline(
                y=values[-1], color="gray", linestyle="--", linewidth=0.8, alpha=0.5
            )
        elif reference in plotted:
            ax.axhline(
                y=values[plotted.index(reference)],
                color="gray",
                linestyle="--",
                linewidth=0.8,
                alpha=0.5,
            )
        fmt = spec.get("fmt", "{:.3f}")
        for bar, val in zip(bars, values):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 0.01 * top,
                fmt.format(val),
                ha="center",
                va="bottom",
                fontsize=13 * args.font_scale,
            )

    if not args.no_title:
        fig.suptitle(
            dataset_cfg["suptitle"], fontsize=19 * args.font_scale, fontweight="bold"
        )
    plt.tight_layout()

    output_path = plot_spec.figure_path(
        dataset_cfg, f"{Path(args.config).stem}_results_{args.dataset}.png", args.output
    )
    if args.metrics and not args.output:
        output_path = output_path.with_name(
            f"{output_path.stem}_{'_'.join(args.metrics)}{output_path.suffix}"
        )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    print(f"Saved {output_path}")


if __name__ == "__main__":
    main()
