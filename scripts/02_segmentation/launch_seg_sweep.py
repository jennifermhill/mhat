"""Sweep segmentation parameters on LSF and score each run by GT detectability.

The tracking sweeps (``scripts/04_tracking/launch_sweep.py``) start from a fixed
segmentation and vary ILP costs. This does the opposite: it varies the
segmentation and scores the *candidate pool* it produces, without tracking at
all. That is the right loop once the diagnostics say the correct object is
missing from the segmentation -- tracking cannot recover what was never
segmented, and a full tracking run costs hours where this costs minutes.

Each run gets a GPU job for ``create_seg_hypotheses.py`` and a dependent CPU job
for ``scripts/05_evaluation/seg_detectability.py``. A final collect job, gated on
all of them, writes the comparison table.

Detection is scored with the dataset's own eval matcher. ``[eval]`` is the same
stub a tracking sweep takes (``matcher``, its threshold key, ``gt_tracks``,
``gt_seg``; ``metrics`` and the rest are ignored), validated the same way; each
run's copy goes to ``<sweep>/eval_configs/<label>.toml``. So the recall in the
table is the ceiling on the node recall a tracking of that segmentation would
get under that eval.

**A run keeps the settings it was launched with.** Every launch rebuilds each
label's seg config, eval config and ``[detectability]`` pool settings from the
spec, and refuses if that differs from what an already-launched run (queued,
running or finished) used: the run's own ``config.toml`` when it has one, else
the files and manifest record written when it was submitted. The manifest,
``seg_configs/`` and ``eval_configs/`` therefore always describe the runs they
name. To try a changed setting, give it a new label (or a new ``sweep_id``).

The sweep lives in ``<output_dir>/segmentation/sweeps/<sweep_id>/``, and so do
its runs: run ``<label>`` is the segmentation run ``sweeps/<sweep_id>/runs/<label>``
(a tracking config reads it with that ``seg_result``). As with tracking sweeps, a
selected label whose run directory exists is refused unless ``--retry``, and
each launch keeps the spec as launched in ``<sweep>/specs/<timestamp>.toml``
(``spec_copy`` in each manifest run).

Spec TOML::

    sweep_id   = "droseg1"

    [lsf]
    env = "mhat-cluster"
    seg_queue = "gpu_a100"      # cellpose needs a GPU; 12 slots is the A100 ratio
    seg_slots = 12
    seg_gpu = "num=1"
    seg_walltime = "3:00"

    [eval]                      # as in a tracking sweep spec
    gt_tracks = ".../gt/ctc/correct_tracks.zarr"
    gt_seg = ".../gt/ctc/correct_seg.zarr"
    matcher = "ctc"             # or "point" + point_threshold, "iou" + iou_threshold

    [detectability]
    baseline = "aniso_none_cp0" # run label the collect step diffs against
    size_threshold = 20         # these three must match the tracking config
    min_cost = 0.0              # (min_merge_cost)
    max_cost = 1.0              # (max_merge_cost)
    cell_volume = 1300          # ONE cell, in voxels. No default, and nothing in
                                # the GT can supply it: a CTC GT mask is a seed
                                # marker, not a cell outline. Omit it and the
                                # over-merge column reads "not measured" rather
                                # than a number scaled to the wrong object.
    over_merge_ratio = 2.0      # candidate bigger than this many cells = fused

    [base]                      # a complete seg config (raw_path, ...), minus exp_uid
                                # (generated per run) and gpu_queue (set from
                                # [lsf] seg_queue)
    ...

    [[runs]]
    label = "aniso5_cp0"
    [runs.overrides]
    "seg_params.cellpose_params.anisotropy" = 5.0

Overrides are dotted paths into ``[base]``. They can only add or replace a key,
never remove one -- so anything whose "off" state is *absent* (cellpose reads
``anisotropy = None`` as isotropic) must be left out of ``[base]`` and added
only by the runs that want it. An override the run's own settings make inert
is refused, because the run would duplicate one without it. Examples:
``waterz_params.*`` with ``skip_merges = true``, ``affinity_params.*`` under
symmetric or random scoring, and ``seg_params.*`` other than ``fragments_path``
with ``seg_method = "file"``. See ``inert_reason``.

Usage::

    conda run -n mhat-cluster python scripts/02_segmentation/launch_seg_sweep.py \\
        scripts/02_segmentation/dro_seg_sweep.toml [--dry-run] [--only LABEL ...]
"""

from __future__ import annotations

import argparse
import copy
import sys
from pathlib import Path

import toml

REPO = Path(__file__).resolve().parents[2]

sys.path.insert(0, str(REPO / "scripts" / "04_tracking"))
from launch_sweep import (  # noqa: E402
    assign_uids,
    bsub,
    check_no_old_keys,
    check_no_windows_paths,
    read_spec,
    save_spec_copy,
)

RUN_STAGE = "segmentation"

SEG_INNER = (
    "conda run -n {env} --no-capture-output "
    "python -u scripts/02_segmentation/create_seg_hypotheses.py {cfg}"
)

DET_INNER = (
    "export OMP_NUM_THREADS={threads} MKL_NUM_THREADS={threads} "
    "OPENBLAS_NUM_THREADS={threads} && "
    "conda run -n {env} --no-capture-output "
    "python -u scripts/05_evaluation/seg_detectability.py "
    "--seg-dir {seg_dir} --eval-config {eval_config} --label {label} "
    "{pool_args}"
)

COLLECT_INNER = (
    "conda run -n {env} --no-capture-output "
    "python -u scripts/05_evaluation/collect_seg_sweep.py {manifest}"
)

# Structural keys that decide *what* is being segmented rather than how. An
# override here means the runs are no longer comparable, which is the one thing
# a sweep must guarantee.
PROTECTED = {"raw_path", "output_dir", "exp_uid", "gpu_queue"}

# The matchers seg_detectability.py scores, and the [eval] keys each one takes.
# The det job validates the stub fully with the eval's own make_matcher
# (mhat.evaluation.seg_detectability.matching_settings); this is the pre-flight,
# kept free of mhat imports like launch_sweep's.
DET_MATCHERS = {
    "ctc": (),
    "iou": ("iou_threshold", "one_to_one"),
    "point": ("point_threshold",),
}
MASK_MATCHERS = ("ctc", "iou")
MATCHER_KEYS = {"point_threshold", "iou_threshold", "one_to_one"}

# Keys create_seg_hypotheses adds to a run's config.toml on top of the config
# it was given; they are not settings the spec controls.
RUN_ADDED_KEYS = ("completed", "waterz_convention", "resolved")

# The GPU queue, recorded in every run's config as ``gpu_queue``: cellpose
# gives different fragments on different GPU architectures (CLAUDE.md), so a
# run's config.toml must say which one made it.
DEFAULT_SEG_QUEUE = "gpu_a100"

# Where a det job writes its result, relative to the seg run directory (read by
# collect_seg_sweep.py).
DET_RESULT = Path("detectability") / "detectability.json"
_ABSENT = object()


def set_dotted(config, path, value):
    keys = path.split(".")
    node = config
    for key in keys[:-1]:
        node = node.setdefault(key, {})
    node[keys[-1]] = value


def validate_spec(spec):
    for key in ("sweep_id", "base", "runs"):
        if key not in spec:
            raise SystemExit(f"spec is missing required key {key!r}")
    check_no_old_keys(spec, "the spec")
    check_no_old_keys(spec["base"], "[base]")
    for key in ("raw_path", "output_dir"):
        if key not in spec["base"]:
            raise SystemExit(f"[base] is missing {key!r}")
    if "exp_uid" in spec["base"]:
        raise SystemExit("[base] must not set exp_uid -- it is generated per run")
    check_no_windows_paths(spec["base"], "[base]")
    seg_queue = spec.get("lsf", {}).get("seg_queue", DEFAULT_SEG_QUEUE)
    if spec["base"].get("gpu_queue", seg_queue) != seg_queue:
        raise SystemExit(
            f"[base] gpu_queue = {spec['base']['gpu_queue']!r}, but the runs go to "
            f"[lsf] seg_queue = {seg_queue!r}. gpu_queue is set from seg_queue; "
            "drop it from [base]."
        )

    det = spec.get("detectability", {})
    if "gt_tra" in det:
        raise SystemExit(
            "[detectability] gt_tra was replaced by an [eval] stub (gt_tracks, "
            "gt_seg, matcher and its threshold, as in a tracking sweep), so "
            "detection is scored with the dataset's own eval matcher"
        )
    eval_stub = spec.get("eval")
    if not eval_stub:
        raise SystemExit("spec is missing the [eval] config stub")
    check_no_old_keys(eval_stub, "[eval]")
    check_no_windows_paths(eval_stub, "[eval]")
    validate_eval_stub(eval_stub)

    labels = set()
    for run in spec["runs"]:
        if "label" not in run:
            raise SystemExit("every [[runs]] entry needs a label")
        if run["label"] in labels:
            raise SystemExit(f"duplicate run label {run['label']!r}")
        labels.add(run["label"])
        overrides = run.get("overrides", {})
        for path in overrides:
            root = path.split(".")[0]
            if root in PROTECTED:
                raise SystemExit(f"[{run['label']}] may not override {root!r}")
        # Judged against the run's own settings, not [base]'s: a run may
        # override seg_method, do_3D, skip_merges or the scoring function too.
        effective = copy.deepcopy(spec["base"])
        for path, value in overrides.items():
            set_dotted(effective, path, value)
        for path in overrides:
            reason = inert_reason(path, effective)
            if reason:
                raise SystemExit(
                    f"[{run['label']}] overrides {path!r}, which this run's "
                    f"settings ignore ({reason}) -- the run would be a duplicate"
                )

    baseline = det.get("baseline")
    if baseline and baseline not in labels:
        raise SystemExit(f"[detectability] baseline {baseline!r} is not a run label")


def inert_reason(path, config):
    """Why create_seg_hypotheses ignores the dotted key ``path`` under ``config``.

    ``config`` is the run's effective seg config (``[base]`` plus its
    overrides). Returns None when the key can change the run. Sweeping an
    ignored key produces identical runs, so the launcher refuses it rather
    than burn the GPU. ``path`` may name a whole table (``"waterz_params"``)
    or a key inside one.
    """

    def under(prefix):
        return path == prefix or path.startswith(prefix + ".")

    seg = config.get("seg_params", {})
    method = seg.get("seg_method")
    if method == "file":
        # Only the external fragments are read; generate_fragments never
        # looks at any other seg_params key, cellpose_params included.
        if path.startswith("seg_params.") and path not in (
            "seg_params.seg_method",
            "seg_params.fragments_path",
        ):
            return 'seg_method = "file" reads only fragments_path'
    elif under("seg_params.fragments_path"):
        return 'only seg_method = "file" reads fragments_path'
    elif method == "cellpose":
        for key in ("spot_sigma", "outline_sigma", "threshold", "mad_k"):
            if under(f"seg_params.{key}"):
                return f"{key} belongs to threshold_labeling, not cellpose"
        if seg.get("cellpose_params", {}).get("do_3D") and under(
            "seg_params.cellpose_params.flow_threshold"
        ):
            return "cellpose ignores flow_threshold when do_3D is set"
    else:
        # A threshold_labeling method (fixed, otsu, mad, ...).
        if under("seg_params.cellpose_params"):
            return f"seg_method = {method!r} does not run cellpose"
        if under("seg_params.threshold") and method != "fixed":
            return f'only method "fixed" reads threshold, not {method!r}'
        if under("seg_params.mad_k") and method != "mad":
            return f'only method "mad" reads mad_k, not {method!r}'

    if config.get("skip_merges", False):
        # No agglomeration: the affinities are computed and stored, but
        # nothing reads them, and the merge history is written empty.
        for key in ("merge_threshold", "waterz_params", "affinity_params"):
            if under(key):
                return "skip_merges = true runs no agglomeration"
    scoring = (config.get("waterz_params") or {}).get("scoring_function")
    if scoring in ("symmetric", "random") and under("affinity_params"):
        # Both scores are computed from region sizes (or at random), so the
        # affinity values never reach waterz's merge order. The region graph
        # (which fragments touch) comes from the fragments alone.
        return f"waterz scoring_function {scoring!r} does not read affinities"
    return None


def validate_eval_stub(stub):
    matcher = stub.get("matcher")
    if matcher is None:
        raise SystemExit('[eval] must set `matcher` explicitly (e.g. matcher = "ctc")')
    if matcher not in DET_MATCHERS:
        raise SystemExit(
            f"[eval] matcher {matcher!r}: seg detectability scores "
            f"{list(DET_MATCHERS)} (not point_to_seg)"
        )
    for key in ("match_threshold", "threshold"):
        if key in stub:
            raise SystemExit(f"[eval] {key!r} was renamed point_threshold")
    for key in sorted(MATCHER_KEYS - set(DET_MATCHERS[matcher])):
        if key in stub:
            raise SystemExit(f"[eval] {key!r} does not apply to matcher {matcher!r}")
    if matcher == "point" and "point_threshold" not in stub:
        raise SystemExit('[eval] matcher = "point" requires point_threshold')
    required = ("gt_tracks", "gt_seg") if matcher in MASK_MATCHERS else ("gt_tracks",)
    for key in required:
        if key not in stub:
            raise SystemExit(f"[eval] matcher {matcher!r} needs {key}")
    for key in ("gt_tracks", "gt_seg"):
        if key in stub and not Path(stub[key]).is_dir():
            raise SystemExit(f"[eval] {key} {stub[key]} is not a directory")


def det_pool(spec):
    """The [detectability] settings baked into each det job's command."""
    det = spec.get("detectability", {})
    pool = {
        "size_threshold": det.get("size_threshold", 20),
        "min_cost": det.get("min_cost", 0.0),
        "max_cost": det.get("max_cost", 1.0),
    }
    # Passed through only when the spec sets them, so this file does not have to
    # carry a copy of seg_detectability's default (it is kept free of mhat
    # imports), and so "never specified" and "specified at the default" stay
    # distinguishable to the relaunch check above.
    for key in ("cell_volume", "over_merge_ratio"):
        if det.get(key) is not None:
            pool[key] = det[key]
    return pool


def det_cli(pool):
    """``det_pool`` as flags for scripts/05_evaluation/seg_detectability.py."""
    args = (
        f" --size-threshold {pool['size_threshold']}"
        f" --min-cost {pool['min_cost']} --max-cost {pool['max_cost']}"
    )
    for key, flag in (
        ("cell_volume", "--cell-volume"),
        ("over_merge_ratio", "--over-merge-ratio"),
    ):
        if pool.get(key) is not None:
            args += f" {flag} {pool[key]}"
    return args


def _flat(table, prefix=""):
    out = {}
    for key, value in table.items():
        if isinstance(value, dict):
            out.update(_flat(value, f"{prefix}{key}."))
        else:
            out[f"{prefix}{key}"] = value
    return out


def config_diff(old, new):
    """``path: old -> new`` for every dotted key that differs.

    Both sides go through a TOML round trip first, so a value read back from a
    file compares equal to the same value built in memory.
    """
    old = _flat(toml.loads(toml.dumps(old)))
    new = _flat(toml.loads(toml.dumps(new)))
    return [
        f"{path}: {old.get(path, '(absent)')!r} -> {new.get(path, '(absent)')!r}"
        for path in sorted(set(old) | set(new))
        if old.get(path, _ABSENT) != new.get(path, _ABSENT)
    ]


def build_configs(spec, sweep_dir, uids, seg_queue):
    """Every label's seg config and run record, built from the spec (unwritten).

    Each config records ``gpu_queue = seg_queue``, the queue its seg job is
    submitted to.
    """
    config_dir = sweep_dir / "seg_configs"
    eval_dir = sweep_dir / "eval_configs"
    records, configs = [], {}
    for run in spec["runs"]:
        label = run["label"]
        config = copy.deepcopy(spec["base"])
        config["exp_uid"] = uids[label]
        config["gpu_queue"] = seg_queue
        for path, value in run.get("overrides", {}).items():
            set_dotted(config, path, value)
        configs[label] = config

        seg_dir = Path(spec["base"]["output_dir"]) / RUN_STAGE / config["exp_uid"]
        records.append(
            {
                "label": label,
                "exp_uid": config["exp_uid"],
                "seg_config": str(config_dir / f"{label}.toml"),
                "eval_config": str(eval_dir / f"{label}.toml"),
                "seg_dir": str(seg_dir),
                "overrides": run.get("overrides", {}),
                "detectability": det_pool(spec),
            }
        )
    return records, configs


def check_launched_runs(spec, records, configs, previous_runs, submitting):
    """Refuse a spec that no longer describes the runs already launched.

    A label not being submitted now keeps its run. Its seg config must match the
    run's own ``config.toml`` (what it actually used), or, while its seg job is
    still queued, the ``seg_configs`` file that job will read. Once a det job was
    submitted, the eval config and pool settings must match the ones recorded
    then. Runs launched before eval configs existed have none to compare; they
    are returned so that none is written for them after the fact.

    Returns:
        The labels whose det job was launched without an eval config.
    """
    problems, no_eval_config = [], set()
    for record in records:
        label = record["label"]
        if label in submitting:
            continue
        old = previous_runs.get(label, {})
        same_run = old.get("exp_uid") == record["exp_uid"]

        run_config = Path(record["seg_dir"]) / "config.toml"
        if run_config.is_file():
            used = {
                k: v
                for k, v in toml.load(run_config).items()
                if k not in RUN_ADDED_KEYS
            }
            source = run_config
        elif (
            same_run and old.get("seg_job_id") and Path(record["seg_config"]).is_file()
        ):
            used, source = toml.load(record["seg_config"]), Path(record["seg_config"])
        else:
            used = None
        if used is not None:
            expected = configs[label]
            if "gpu_queue" not in used:
                # Launched before the sweep recorded its queue: nothing to
                # compare. A run that has one must keep it, since a different
                # GPU gives different fragments.
                expected = {k: v for k, v in expected.items() if k != "gpu_queue"}
            diff = config_diff(used, expected)
            if diff:
                problems.append((label, f"seg config (vs {source})", diff))

        if not (same_run and old.get("det_job_id")):
            continue
        if old.get("eval_config") and Path(old["eval_config"]).is_file():
            diff = config_diff(toml.load(old["eval_config"]), spec["eval"])
            if diff:
                problems.append((label, f"[eval] (vs {old['eval_config']})", diff))
        else:
            no_eval_config.add(label)
        if "detectability" in old:
            diff = config_diff(old["detectability"], det_pool(spec))
            if diff:
                problems.append((label, "[detectability] (vs the manifest)", diff))

    if problems:
        lines = []
        for label, what, diff in problems:
            lines.append(f"  [{label}] {what}:")
            lines += [f"      {change}" for change in diff]
        raise SystemExit(
            "The spec no longer matches runs it already launched:\n"
            + "\n".join(lines)
            + "\nA launched run keeps the settings it was launched with. Restore "
            "them, or put the changed settings under a new label (or a new "
            "sweep_id for a changed [base], [eval] or [detectability])."
        )
    return no_eval_config


def collect_gate(records, det_jobs):
    """The det job ids the collect job waits on.

    The collect must not run before every run's det job has ended. A `--only`
    round would otherwise submit a collect that fires as soon as its own runs
    land, and overwrite results.csv with a table missing every run still on
    the GPU. Hence this invocation's det jobs (``det_jobs``), plus the
    manifest's det job of every earlier run that has no ``detectability.json``
    yet.

    An earlier run that already has one is left out. Its job may be long gone
    from LSF (mbatchd forgets finished jobs after CLEAN_PERIOD), and
    ``bsub -w "ended(<id>)"`` on a forgotten id is refused, which would leave
    the round with no collect job.
    """
    gate = list(det_jobs)
    for record in records:
        job = record.get("det_job_id")
        if not job or job in gate:
            continue
        if not (Path(record["seg_dir"]) / DET_RESULT).is_file():
            gate.append(job)
    return gate


def write_configs(spec, records, configs, no_eval_config):
    """Write every label's seg and eval config, now that they are checked."""
    for record in records:
        path = Path(record["seg_config"])
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w") as handle:
            toml.dump(configs[record["label"]], handle)
        if record["label"] in no_eval_config:
            # Scored before eval configs existed: leave it without one rather
            # than write a record of settings it was never scored with.
            record["eval_config"] = ""
            del record["detectability"]
            continue
        path = Path(record["eval_config"])
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w") as handle:
            toml.dump(spec["eval"], handle)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("spec")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--only", nargs="+", default=None)
    parser.add_argument(
        "--retry",
        action="store_true",
        help="give selected labels whose run directory holds a crashed run a new run "
        "name (runs/<label>_r2, ...) instead of refusing; finished runs are skipped",
    )
    args = parser.parse_args()

    raw_spec, spec = read_spec(args.spec)
    validate_spec(spec)

    lsf = spec.get("lsf", {})
    env = lsf.get("env", "mhat-cluster")
    seg_queue = lsf.get("seg_queue", DEFAULT_SEG_QUEUE)
    seg_slots = lsf.get("seg_slots", 12)
    seg_gpu = lsf.get("seg_gpu", "num=1")
    seg_walltime = lsf.get("seg_walltime", "3:00")
    det_queue = lsf.get("det_queue", "local")
    det_slots = lsf.get("det_slots", 4)
    det_walltime = lsf.get("det_walltime", "1:00")

    det = spec["detectability"]
    sweep_dir = (
        Path(spec["base"]["output_dir"]) / RUN_STAGE / "sweeps" / spec["sweep_id"]
    )
    manifest_path = sweep_dir / "manifest.toml"
    previous_runs = (
        {r["label"]: r for r in toml.load(manifest_path).get("runs", [])}
        if manifest_path.is_file()
        else {}
    )
    labels = [run["label"] for run in spec["runs"]]
    if args.only:
        unknown = [label for label in args.only if label not in labels]
        if unknown:
            raise SystemExit(f"unknown labels: {unknown}")
    selected_labels = set(args.only) if args.only else set(labels)
    uids, done = assign_uids(
        spec,
        selected_labels,
        {label: run.get("exp_uid") for label, run in previous_runs.items()},
        args.retry,
        stage=RUN_STAGE,
    )
    selected_labels -= done

    log_dir = sweep_dir / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    records, configs = build_configs(spec, sweep_dir, uids, seg_queue)
    no_eval_config = check_launched_runs(
        spec, records, configs, previous_runs, selected_labels
    )
    write_configs(spec, records, configs, no_eval_config)
    print(f"Wrote {len(records)} seg and eval configs to {sweep_dir}")
    selected = [record for record in records if record["label"] in selected_labels]
    if not args.dry_run:
        spec_copy = save_spec_copy(raw_spec, sweep_dir)
        print(f"Kept the spec as {sweep_dir / spec_copy}")
        for record in selected:
            record["spec_copy"] = spec_copy

    det_jobs = []  # this invocation's det jobs, for the collect gate
    for record in selected:
        label = record["label"]
        print(f"[{label}]")
        seg_job = bsub(
            f"{spec['sweep_id']}_seg_{label}",
            seg_slots,
            seg_walltime,
            seg_queue,
            str(log_dir / f"seg_{label}"),
            SEG_INNER.format(env=env, cfg=record["seg_config"]),
            dry_run=args.dry_run,
            gpu=seg_gpu,
        )
        record["seg_job_id"] = seg_job or ""
        det_job = bsub(
            f"{spec['sweep_id']}_det_{label}",
            det_slots,
            det_walltime,
            det_queue,
            str(log_dir / f"det_{label}"),
            DET_INNER.format(
                threads=det_slots,
                env=env,
                seg_dir=record["seg_dir"],
                eval_config=record["eval_config"],
                label=label,
                pool_args=det_cli(record["detectability"]),
            ),
            # ended(), not done(): create_seg_hypotheses has the same
            # exit-after-writing quirk the tracking jobs do.
            dep_job=seg_job or None,
            dry_run=args.dry_run,
        )
        record["det_job_id"] = det_job or ""
        if det_job:
            det_jobs.append(det_job)

    if args.dry_run:
        print(f"\n(dry run) {len(selected)} runs; nothing submitted, no manifest.")
        return

    # Preserve job ids and spec copies from earlier partial submissions
    # (repeated --only), unless the label was retried under a new run name since.
    for record in records:
        old = previous_runs.get(record["label"], {})
        for key in ("seg_job_id", "det_job_id", "spec_copy"):
            if not record.get(key):
                same_run = old.get("exp_uid") == record["exp_uid"]
                record[key] = old.get(key, "") if same_run else ""

    manifest = {
        "sweep_id": spec["sweep_id"],
        "output_dir": spec["base"]["output_dir"],
        "stage": RUN_STAGE,
        "spec": str(Path(args.spec).resolve()),
        "sweep_dir": str(sweep_dir),
        "baseline": det.get("baseline", ""),
        "runs": records,
    }
    with open(manifest_path, "w") as handle:
        toml.dump(manifest, handle)

    gate = collect_gate(records, det_jobs)
    if gate:
        bsub(
            f"{spec['sweep_id']}_collect",
            1,
            "0:20",
            det_queue,
            str(log_dir / "collect"),
            COLLECT_INNER.format(env=env, manifest=manifest_path),
            dep_job=" && ".join(f"ended({job})" for job in gate),
            dry_run=False,
            raw_dep=True,
        )

    print(f"\nSubmitted {len(selected)} runs.")
    print(f"Manifest: {manifest_path}")


if __name__ == "__main__":
    main()
