"""Temporal subsampling of a raw movie and a segmentation run.

Every failure here is silent. An off-by-one in the frame map gives a perfectly valid
zarr full of the wrong frames; a merge history filtered but not renumbered attaches one
frame's merges to another and still solves; a time scale left at 1.0 makes a stride-k
dataset claim the source's cadence. Tracking runs and produces metrics in all three
cases, and nothing downstream can tell.
"""

import csv

import numpy as np
import pytest
import zarr

from mhat.evaluation.subsample import (
    kept_frames,
    scale_time_axis,
    subsample_array,
    subsample_merge_history,
)

AXES = [
    {"name": "time", "type": "time", "scale": 2.0, "unit": "second"},
    {"name": "channel", "type": "channel", "scale": 1.0},
    {"name": "y", "type": "space", "scale": 0.65, "unit": "micrometer"},
    {"name": "x", "type": "space", "scale": 0.65, "unit": "micrometer"},
]


def source_array(tmp_path, n=6):
    """A movie whose frame t is filled with the value t."""
    arr = zarr.open(
        str(tmp_path / "src.zarr"),
        mode="w",
        shape=(n, 1, 4, 4),
        chunks=(1, 1, 4, 4),
        dtype="uint16",
    )
    for t in range(n):
        arr[t] = t
    arr.attrs["axes"] = AXES
    arr.attrs["waterz_convention"] = "zyx"
    return arr


def test_subsampled_array_holds_the_kept_frames_and_scales_only_time(tmp_path):
    src = source_array(tmp_path)
    info = subsample_array(
        src, kept_frames(6, 3), path=tmp_path / "out.zarr", time_scale_factor=3
    )
    out = zarr.open(str(tmp_path / "out.zarr"), mode="r")

    assert out.shape == (2, 1, 4, 4)
    assert info["n_frames"] == 2
    # Frame i of the copy is frame i*3 of the source -- the off-by-one that would
    # otherwise produce a valid array of the wrong frames.
    for i, f in enumerate([0, 3]):
        assert np.array_equal(np.asarray(out[i]), np.asarray(src[f]))
        assert np.unique(np.asarray(out[i])).tolist() == [f]

    axes = out.attrs["axes"]
    assert axes[0]["scale"] == pytest.approx(6.0)  # 2.0 source scale x stride 3
    assert [a["scale"] for a in axes[1:]] == [1.0, 0.65, 0.65]
    assert out.attrs["waterz_convention"] == "zyx"
    assert out.chunks == src.chunks and out.dtype == src.dtype


def test_time_axis_is_found_by_type_not_by_position():
    # A raw movie's axes carry a channel entry the segmentation's do not, so an index
    # would silently scale the wrong axis on one of the two.
    shuffled = [AXES[1], AXES[0], AXES[2], AXES[3]]
    out = scale_time_axis(shuffled, 5)
    assert out[1]["scale"] == pytest.approx(10.0)
    assert [a["scale"] for a in (out[0], out[2], out[3])] == [1.0, 0.65, 0.65]
    with pytest.raises(ValueError, match="exactly one time axis"):
        scale_time_axis([AXES[1], AXES[2]], 5)


def test_rescaling_time_without_axes_metadata_raises(tmp_path):
    arr = zarr.open(str(tmp_path / "bare.zarr"), mode="w", shape=(4, 2, 2), dtype="u2")
    with pytest.raises(ValueError, match="no `axes` attribute"):
        subsample_array(
            arr, kept_frames(4, 2), path=tmp_path / "o.zarr", time_scale_factor=2
        )


def write_history(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["a", "b", "c", "cost", "timepoint"])
        w.writerows(rows)


def test_merge_history_renumbers_timepoints_to_the_kept_index(tmp_path):
    # Two merges per frame, ids encoding the frame, written out of timepoint order so
    # that source order is distinguishable from sorted order.
    rows = []
    for t in (0, 1, 2, 3, 4, 5):
        rows.append([100 * t + 1, 100 * t + 2, 100 * t + 1, f"0.{t}1", t])
        rows.append([100 * t + 3, 100 * t + 4, 100 * t + 3, f"0.{t}2", t])
    write_history(tmp_path / "src.csv", rows)

    info = subsample_merge_history(
        tmp_path / "src.csv", tmp_path / "out.csv", kept_frames(6, 2)
    )

    with open(tmp_path / "out.csv", newline="") as f:
        out = list(csv.DictReader(f))
    assert info["rows_in"] == 12 and info["rows_out"] == 6
    # Frames 0, 2, 4 survive and become 0, 1, 2. Filtering without renumbering would
    # leave 0, 2, 4 against a 3-frame movie, so run_tracking's
    # `merge_history[:, 4] == timepoint` would find merges for frame 0 only.
    assert [r["timepoint"] for r in out] == ["0", "0", "1", "1", "2", "2"]
    assert [r["a"] for r in out] == ["1", "3", "201", "203", "401", "403"]
    assert info["max_new_timepoint"] == 2
    # cost text passes through untouched; no float round-trip
    assert [r["cost"] for r in out] == ["0.01", "0.02", "0.21", "0.22", "0.41", "0.42"]


def test_merge_history_keeps_source_row_order(tmp_path):
    # renumber_merge_history substitutes ids FORWARD through the array, so a sort would
    # silently corrupt the merge chains while leaving a plausible-looking file.
    write_history(
        tmp_path / "src.csv",
        [[9, 8, 9, "0.3", 0], [1, 2, 1, "0.1", 0], [5, 4, 5, "0.2", 2]],
    )
    subsample_merge_history(
        tmp_path / "src.csv", tmp_path / "out.csv", kept_frames(3, 2)
    )
    with open(tmp_path / "out.csv", newline="") as f:
        assert [r["a"] for r in csv.DictReader(f)] == ["9", "1", "5"]


def test_merge_history_writes_ids_load_merge_history_can_parse(tmp_path):
    # load_merge_history does int(row["a"]), which raises on "12345.0", so the ids must
    # never pick up a float formatting on the way through. Large enough to be past
    # float32 and to trip any accidental scientific notation.
    write_history(tmp_path / "src.csv", [[12345678901, 2, 12345678901, "1e-07", 0]])
    subsample_merge_history(tmp_path / "src.csv", tmp_path / "out.csv", [0])
    with open(tmp_path / "out.csv", newline="") as f:
        row = next(csv.DictReader(f))
    assert [int(row[k]) for k in ("a", "b", "c", "timepoint")] == [
        12345678901,
        2,
        12345678901,
        0,
    ]


def test_merge_history_refuses_a_float_formatted_source(tmp_path):
    # A float-formatted id means the source was not written by the pipeline; passing it
    # through would blow up later inside load_merge_history instead of here.
    write_history(tmp_path / "src.csv", [[1.0, 2.0, 1.0, "0.1", 0]])
    with pytest.raises(ValueError, match="invalid literal"):
        subsample_merge_history(tmp_path / "src.csv", tmp_path / "out.csv", [0])


def test_merge_history_keeps_the_crlf_the_pipeline_writes(tmp_path):
    write_history(tmp_path / "src.csv", [[1, 2, 1, "0.1", 0]])
    subsample_merge_history(tmp_path / "src.csv", tmp_path / "out.csv", [0])
    assert (tmp_path / "out.csv").read_bytes().endswith(b"1,2,1,0.1,0\r\n")


def test_merge_history_without_a_timepoint_column_raises(tmp_path):
    with open(tmp_path / "src.csv", "w", newline="") as f:
        csv.writer(f).writerows([["a", "b", "c", "cost"], [1, 2, 1, 0.1]])
    with pytest.raises(ValueError, match="timepoint"):
        subsample_merge_history(tmp_path / "src.csv", tmp_path / "out.csv", [0])
