"""The guards in the output-directory layout that would otherwise fail silently.

- Flow selection: on 3D data a 2D flow, when present, supplies the in-plane
  drift components. Dropping it changes every drift cost without any error.
- Raw binding: tracking reads segmentation runs by uid, so runs made from
  another movie in the same output directory would be used without complaint
  whenever the shapes match.
- Existing runs: tracking into one would leave its evaluations (and any plots
  saved there) attributed to a result they did not come from.
- Grouped runs: a viewer anchored on the wrong folder would show another
  movie's raw; a uid with ``..`` or nested in a run would put results where
  they are attributed to something else.
"""

import numpy as np
import pytest
import zarr

from mhat.dataset import Dataset, mark_complete, require_complete, start_run

SEG_UID = "seg"
FLOW_UID = "flow"


def make_dataset(tmp_path, ndim, flow_kinds):
    ds = Dataset(output_dir=tmp_path)
    root = zarr.open(ds.seg_dir(SEG_UID) / "data.zarr", mode="w")
    root.create_dataset("fragments", data=np.zeros((2,) + (4,) * ndim, np.uint32))
    for kind in flow_kinds:
        ds.flow_dir(FLOW_UID, kind).mkdir(parents=True)
    return ds


@pytest.mark.parametrize(
    "ndim, present, expected",
    [
        (3, ["2d", "3d"], {"2d": True, "3d": True}),
        (3, ["3d"], {"2d": False, "3d": True}),
        # A 3D flow on disk is ignored for 2D data.
        (2, ["2d", "3d"], {"2d": True, "3d": False}),
    ],
)
def test_flow_selection(tmp_path, ndim, present, expected):
    ds = make_dataset(tmp_path, ndim, present)
    dirs = ds.flow_dirs(FLOW_UID, SEG_UID)
    for kind, used in expected.items():
        assert dirs[kind] == (ds.flow_dir(FLOW_UID, kind) if used else None)


@pytest.mark.parametrize("ndim, present", [(3, ["2d"]), (2, ["3d"])])
def test_missing_required_flow_raises(tmp_path, ndim, present):
    ds = make_dataset(tmp_path, ndim, present)
    with pytest.raises(FileNotFoundError):
        ds.flow_dirs(FLOW_UID, SEG_UID)


def test_output_dir_is_bound_to_one_raw_movie(tmp_path):
    raw_a, raw_b = tmp_path / "a.zarr", tmp_path / "b.zarr"
    for raw in (raw_a, raw_b):
        zarr.open(raw, mode="w", shape=(2, 1, 4, 4), dtype=np.uint8)
    output_dir = tmp_path / "out"

    Dataset(output_dir, raw_a).bind_raw()  # first stage records movie a
    Dataset(output_dir, raw_a).bind_raw()  # same movie: fine
    with pytest.raises(ValueError, match="raw movie"):
        Dataset(output_dir, raw_b).bind_raw()


def test_existing_tracking_run_is_never_reused(tmp_path):
    ds = Dataset(output_dir=tmp_path)
    track_dir = ds.prepare_run_dir("tracking", "run")
    (track_dir / "pred_tracks.zarr").mkdir()
    ds.new_eval_dir("run", "official", ["ctc"])

    with pytest.raises(FileExistsError):
        ds.prepare_run_dir("tracking", "run")
    assert len(ds.evals("run")) == 1  # refused, and nothing removed


# A group named like a stage would fool an anchor that looks for the stage name.
@pytest.mark.parametrize("uid", ["run", "sweeps/tracking/runs/a"])
def test_run_dir_finds_its_output_dir(tmp_path, uid):
    raw = tmp_path / "raw.zarr"
    zarr.open(raw, mode="w", shape=(2, 1, 4, 4), dtype=np.uint8)
    ds = Dataset(tmp_path / "out", raw)
    ds.bind_raw()
    run_dir = ds.prepare_run_dir("tracking", uid)

    found = Dataset.from_run_dir(run_dir, ("tracking", "ssvm"))
    assert found.output_dir == ds.output_dir
    assert found.raw_path == raw


@pytest.mark.parametrize("uid", ["../run", "a/../../run", "/run", r"a\b", "a//b"])
def test_uid_outside_stage_dir_is_refused(tmp_path, uid):
    with pytest.raises(ValueError, match="uid"):
        Dataset(output_dir=tmp_path).prepare_run_dir("tracking", uid)


def test_run_inside_a_run_is_refused(tmp_path):
    ds = Dataset(output_dir=tmp_path)
    (ds.prepare_run_dir("tracking", "run") / "config.toml").touch()
    with pytest.raises(FileExistsError, match="inside the run"):
        ds.prepare_run_dir("tracking", "run/inner")


def test_unfinished_run_is_refused_and_unlisted(tmp_path):
    """A run killed partway has a config.toml but partial outputs (an unfilled
    flow store reads as zero flow), so downstream stages must not take it. Runs
    from before the marker have no `completed` key and must still count.
    """
    ds = Dataset(output_dir=tmp_path)
    started = ds.prepare_run_dir("tracking", "started")
    start_run(started, {"max_edge_distance": 50})
    finished = ds.prepare_run_dir("tracking", "finished")
    start_run(finished, {"max_edge_distance": 50})
    mark_complete(finished)
    legacy = ds.prepare_run_dir("tracking", "legacy")
    (legacy / "config.toml").write_text("max_edge_distance = 50\n")
    # An external result converted to geff (TrackMate, Ultrack) has no config.
    external = ds.prepare_run_dir("tracking", "external")

    with pytest.raises(RuntimeError, match="did not finish"):
        require_complete(started, "Tracking run")
    require_complete(finished, "Tracking run")
    require_complete(legacy, "Tracking run")
    require_complete(external, "Tracking run")
    assert ds.runs("tracking") == ["finished", "legacy"]
