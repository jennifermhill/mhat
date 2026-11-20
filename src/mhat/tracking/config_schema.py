"""The keys a tracking config may hold, and the checks that catch typos.

Every key the tracking code reads with ``config.get(key, default)`` falls back
silently when it is misspelled, so a typo such as ``flow_reslt`` or
``max_merge_cots`` runs a different experiment than the config says.
``validate_tracking_config`` rejects unknown keys (suggesting the near miss),
missing required ones, and a cost with only one of its weight and constant.
"""

import difflib

# Keys with no default: the code indexes them directly.
REQUIRED_KEYS = (
    "seg_result",
    "flow_result",
    "max_edge_distance",
    "size_threshold",
    "max_children",
    "divisions",
    "appear_constant",
    "disappear_constant",
)

# (weight, constant) of each optional cost. A cost is on when either is
# nonzero, and then the solver indexes both.
COST_PAIRS = (
    ("drift_weight", "drift_constant"),
    ("area_weight", "area_constant"),
    ("intensity_weight", "intensity_constant"),
    ("curvature_weight", "curvature_constant"),
    ("cohesion_weight", "cohesion_constant"),
    ("adhesion_weight", "adhesion_constant"),
)

OPTIONAL_KEYS = (
    "raw_path",
    "output_dir",
    "exp_uid",
    "verbose",
    "max_timepoints",
    "drift_distance",
    "base_edge_constant",
    "division_weight",
    "min_merge_cost",
    "max_merge_cost",
    "min_merge_score",  # old names of the two above
    "max_merge_score",
    "z_flow_min_confidence",
    "z_flow_min_pass_pixels",
    "z_flow_conf_within_fragments",
    # Written into a run's config.toml by the pipeline, so a saved config can be
    # rerun as it is.
    "completed",
    "resolved",
)

# Branches that add config keys (e.g. weight fitting, graph caching) list them
# here rather than loosening the check.
BRANCH_KEYS: tuple[str, ...] = (
    "graph_cache",  # reuse a cached candidate graph (run_tracking.py)
    "normalize_features",  # "zscore": z-score the cost features before solving
    "weights_from",  # provenance only: the SSVM fit the weights came from
    # SSVM fits: leave a feature out of the fit (add_costs' force_all path).
    # Ignored at runtime, but a fit's learned_weights.toml copies them from
    # the fit config, so the solves that read it must accept them.
    "ablate_drift",
    "ablate_area",
    "ablate_intensity",
    "ablate_curvature",
    "ablate_cohesion_adhesion",
)

# Keys that were removed, with what to do instead.
RETIRED_KEYS = {
    "z_flow_conf_threshold": (
        "it gated on |confidence| above a raw value, which kept the least "
        "confident voxels. Use z_flow_min_confidence, a score in [0, 1] (0.9 "
        "keeps about the most confident 10% of each timepoint's voxels); the "
        "old values do not carry over"
    ),
}


def known_keys() -> set[str]:
    cost_keys = {key for pair in COST_PAIRS for key in pair}
    return set(REQUIRED_KEYS) | cost_keys | set(OPTIONAL_KEYS) | set(BRANCH_KEYS)


def _retired_key_problems(config: dict) -> list[str]:
    return [
        f"`{key}` is gone: {advice}"
        for key, advice in RETIRED_KEYS.items()
        if key in config
    ]


def _unknown_key_problems(config: dict) -> list[str]:
    known = known_keys()
    problems = []
    for key in config:
        if key in RETIRED_KEYS or key in known:
            continue
        near = difflib.get_close_matches(key, sorted(known), n=1, cutoff=0.7)
        hint = f" (did you mean `{near[0]}`?)" if near else ""
        problems.append(f"unknown key `{key}`{hint}")
    return problems


def _missing_key_problems(config: dict) -> list[str]:
    problems = []
    for key in REQUIRED_KEYS:
        if key not in config:
            note = (
                ' (use `flow_result = ""` to run without optical flow)'
                if key == "flow_result"
                else ""
            )
            problems.append(f"missing required key `{key}`{note}")
    return problems


def _half_set_cost_problems(config: dict) -> list[str]:
    """A cost that is on (either value nonzero) but lacks the other key."""
    problems = []
    for weight, constant in COST_PAIRS:
        on = config.get(weight, 0) != 0 or config.get(constant, 0) != 0
        for key in (weight, constant):
            if on and key not in config:
                problems.append(
                    f"`{key}` is missing, but its cost is on through "
                    f"`{constant if key == weight else weight}`; set both"
                )
    return problems


def validate_tracking_config(config: dict, source: str = "the tracking config"):
    """Raise ``ValueError`` listing every problem with the config's keys.

    ``flow_result`` is required so that running without optical flow is a
    decision: set ``flow_result = ""`` for that. A missing or misspelled key
    would otherwise drop the flow without a word.
    """
    problems = (
        _retired_key_problems(config)
        + _unknown_key_problems(config)
        + _missing_key_problems(config)
        + _half_set_cost_problems(config)
    )
    if problems:
        raise ValueError(f"Problems in {source}:\n  - " + "\n  - ".join(problems))
