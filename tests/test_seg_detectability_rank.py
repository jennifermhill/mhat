"""`seg_detectability` must derive spatial rank from the data, not assume 3D.

Regression test for the 2026-11-09 fix. `coordinate_sums` unpacked
``Z, Y, X = frag_frame.shape`` and `voxel_scale` returned a 3-tuple unless the
metadata named exactly three spatial axes, so every 2D run raised
``ValueError: not enough values to unpack``. That crash is loud, but the
centroids these feed are not: `coordinate_sums` is summed-coordinate
arithmetic whose rows are positional, so a rank or axis-order slip returns a
plausible wrong centroid and silently corrupts the `offset` metric rather than
failing. That is what earns a test under tests/TESTING_POLICY.md.

The 3D case is pinned against an independent transcription of the original
algorithm, so the fix cannot have moved any existing DRO or NC281 number.
"""

import numpy as np
import pytest

from mhat.evaluation.seg_detectability import coordinate_sums, voxel_scale


def original_3d_coordinate_sums(frag_frame, n_ids):
    """The pre-fix implementation, transcribed, as the 3D reference."""
    Z, Y, X = frag_frame.shape
    yy, xx = np.meshgrid(np.arange(Y), np.arange(X), indexing="ij")
    yy = yy.ravel().astype(np.float64)
    xx = xx.ravel().astype(np.float64)
    sums = np.zeros((3, n_ids), dtype=np.float64)
    for z in range(Z):
        plane = frag_frame[z].ravel()
        sums[0] += np.bincount(plane, minlength=n_ids)[:n_ids] * z
        sums[1] += np.bincount(plane, weights=yy, minlength=n_ids)[:n_ids]
        sums[2] += np.bincount(plane, weights=xx, minlength=n_ids)[:n_ids]
    return sums


def test_3d_coordinate_sums_unchanged_by_the_rank_fix():
    frame = np.random.default_rng(0).integers(0, 6, size=(4, 7, 5)).astype(np.int64)
    assert np.array_equal(coordinate_sums(frame, 6), original_3d_coordinate_sums(frame, 6))


def test_2d_coordinate_sums_give_y_x_centroids():
    frame = np.zeros((4, 5), dtype=np.int64)
    frame[1, 2] = 1                      # one voxel -> centroid (1, 2)
    frame[3, 0] = frame[3, 4] = 2        # two voxels -> centroid (3, 2)

    sums = coordinate_sums(frame, 3)
    assert sums.shape == (2, 3)          # one row per spatial axis, not three

    sizes = np.bincount(frame.ravel(), minlength=3)
    assert np.allclose(sums[:, 1] / sizes[1], [1.0, 2.0])
    assert np.allclose(sums[:, 2] / sizes[2], [3.0, 2.0])


def test_2d_centroid_is_not_the_transpose():
    """An axis swap would pass a symmetric fixture; this one is asymmetric."""
    frame = np.zeros((6, 6), dtype=np.int64)
    frame[0, 5] = 1                      # (y=0, x=5): distinguishes y,x from x,y
    sums = coordinate_sums(frame, 2)
    assert np.allclose(sums[:, 1], [0.0, 5.0])


class _FakeFragments:
    """Stands in for the zarr array: `(t, *spatial)` plus an `attrs` mapping."""

    def __init__(self, ndim, attrs):
        self.ndim = ndim
        self.attrs = attrs


@pytest.mark.parametrize(
    "ndim, axes, expected",
    [
        # 2D run with 2D metadata -> the real spacing, one entry per axis
        (3, [{"type": "time"}, {"type": "space", "scale": 0.3},
             {"type": "space", "scale": 0.3}], (0.3, 0.3)),
        # 3D run with 3D metadata -> unchanged behavior
        (4, [{"type": "time"}, {"type": "space", "scale": 2.0},
             {"type": "space", "scale": 0.4},
             {"type": "space", "scale": 0.4}], (2.0, 0.4, 0.4)),
        # metadata absent -> unit spacing AT THE RIGHT RANK (was always 3-long)
        (3, [], (1.0, 1.0)),
        # metadata disagrees with the array -> same fallback, still right rank
        (3, [{"type": "time"}, {"type": "space", "scale": 2.0},
             {"type": "space", "scale": 0.4},
             {"type": "space", "scale": 0.4}], (1.0, 1.0)),
    ],
)
def test_voxel_scale_rank_follows_the_array(ndim, axes, expected):
    assert voxel_scale(_FakeFragments(ndim, {"axes": axes})) == expected
