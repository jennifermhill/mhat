"""Regression tests for the Farneback wrappers and the flow store layout.

Everything pinned here fails silently rather than loudly if it regresses:

* the Z-size guard used ``^`` (XOR) for a power; a minimum that is too *large*
  pads more replicated edge slices than necessary and quietly degrades the z
  flow (too small crashes on its own);
* the warning that padding dominates the real slices is, if it fails to fire,
  silent by definition;
* flow components are stored in axis order, ``(vz, vy, vx)`` / ``(vy, vx)``
  (switched from x-first on 2026-09-21). OpenCV hands back ``(dx, dy)`` and
  ``farneback_3d`` hands back three separate arrays, so a wrong order at either
  producer, a wrong per-axis factor when upsampling an anisotropic downsample,
  or a legacy x-first store read as-is all give finite, plausible flow fields
  with the components swapped.

The expected padding minima were established by running
``opticalflow3D.helpers.farneback_functions.farneback_3d`` on synthetic volumes
of increasing Z and recording the first size that did not raise.
"""

import warnings

import numpy as np
import pytest
import zarr

from mhat.opticalflow.farneback import (
    downsample_antialiased,
    effective_levels_farneback_2d,
    min_size_for_farneback_3d,
    pad_to_pyramid_minimum,
    upsample_linear,
)
from mhat.opticalflow.utils import (
    FLOW_CHANNEL_ORDER,
    confidence_score,
    create_flow_store,
    open_flow_raw,
)

UNIT_AXES = [{"name": n, "scale": 1.0} for n in ("time", "z", "y", "x")]


def flow_config_3d(poly_n=3, downsample_factor=(1, 1, 1)):
    return {
        "pyr_scale": [0.5, 0.5, 0.5],
        "levels": 3,
        "poly_n": poly_n,
        "poly_sigma": [0.37, 1.2, 1.2],
        "iterations": 1,
        "winsize": [5, 15, 15],
        "filter_type": "gaussian",
        "presmoothing": 0.1,
        "downsample_factor": list(downsample_factor),
        "hyperparams": {
            "enhance_contrast": False,
            "temporal_smoothing": False,
            "temporal_smoothing_sigma": 0.7,
        },
    }


def flow_config_2d(downsample_factor=1):
    return {
        "pyr_scale": 0.5,
        "levels": 3,
        "winsize": 15,
        "iterations": 1,
        "poly_n": 5,
        "poly_sigma": 1.2,
        "downsample_factor": downsample_factor,
        "hyperparams": {
            "enhance_contrast": False,
            "temporal_smoothing": False,
            "temporal_smoothing_sigma": 0.7,
        },
    }


def run_flow(compute, config, movie, tmp_path, do_3d):
    """Run a compute_farneback_flow_* on an in-memory movie via the real store."""
    import dask.array as da

    T, *spatial = movie.shape
    ndim = len(spatial)
    out = create_flow_store(
        tmp_path / "flow.zarr",
        T,
        tuple(spatial),
        (1,) * (ndim - 1) + tuple(spatial[-2:]),
        UNIT_AXES[: ndim + 1],
        do_3d=do_3d,
    )
    compute(config, da.from_array(movie, chunks=-1), out)
    return out


# --------------------------------------------------------------------------- padding


@pytest.mark.parametrize(
    "scale, levels, poly_n, expected",
    [
        (0.8, 8, 5, 14),  # primary_nk_cells 3D flow config; XOR guard said 21
        (0.5, 3, 3, 6),  # current flow_config.toml; XOR guard said 6 by luck
        (0.5, 3, 5, 11),  # same pyramid, larger kernel; XOR guard still said 6
    ],
)
def test_min_size_matches_measured_minimum(scale, levels, poly_n, expected):
    assert min_size_for_farneback_3d(scale, levels, poly_n) == expected


@pytest.mark.parametrize(
    "size, ds, min_size", [(20, 2, 14), (20, 1, 14), (30, 3, 6), (7, 4, 3)]
)
def test_pad_is_the_least_that_leaves_min_size_after_subsampling(size, ds, min_size):
    """The pyramid minimum applies to ``[::ds]``, not to the full axis."""
    pad = pad_to_pyramid_minimum(size, ds, min_size)
    assert len(range(0, size + pad, ds)) >= min_size
    if pad:
        assert len(range(0, size + pad - 1, ds)) < min_size


@pytest.mark.parametrize(
    "shape, pyr_scale, expected",
    [
        ((512, 512), 0.5, 4),  # NC281-high-resT: levels 5+ are a silent no-op
        ((512, 512), 0.8, 12),  # the only way to buy depth on the same data
        ((512, 512), 0.7, 7),
        ((1024, 1024), 0.5, 5),  # Fluo-C2DL-Huh7 / HeLa frame size
        ((512, 128), 0.5, 2),  # the SHORTER axis sets the cap, not the longer
        ((40, 40), 0.8, 1),
        ((32, 32), 0.5, 0),  # already at the floor: base level only
    ],
)
def test_effective_2d_levels_match_measured_cap(shape, pyr_scale, expected):
    """Measured against cv2 as the smallest `levels` giving identical flow.

    Asking for more than the cap is silently ignored, so getting this wrong
    would quietly misreport how deep a pyramid a flow run actually used.
    """
    assert effective_levels_farneback_2d(shape, pyr_scale, 14) == expected
    # Never reports more than was asked for.
    assert effective_levels_farneback_2d(shape, pyr_scale, 2) == min(expected, 2)


def test_effective_2d_levels_rejects_a_non_shrinking_pyramid():
    """pyr_scale >= 1 would never reach the floor; the loop must not spin."""
    with pytest.raises(ValueError, match="pyr_scale"):
        effective_levels_farneback_2d((512, 512), 1.0, 4)


def test_compute_2d_warns_when_opencv_caps_the_levels(tmp_path, monkeypatch):
    """A 64 px plane at pyr_scale 0.5 caps at 1 level, so levels=4 must warn.

    Also checks the no-cap case stays silent, which is the half that would make
    the warning useless if it fired on every run.
    """
    import cv2

    from mhat.opticalflow.farneback import compute_farneback_flow_2d

    monkeypatch.setattr(
        cv2,
        "calcOpticalFlowFarneback",
        lambda prev, curr, *a, **k: np.zeros((*prev.shape, 2), dtype=np.float32),
    )

    movie = np.random.default_rng(0).random((2, 64, 64), dtype=np.float32)

    config = flow_config_2d()
    config["levels"] = 4
    config["pyr_scale"] = 0.5
    with pytest.warns(UserWarning, match="OpenCV will use 1"):
        run_flow(compute_farneback_flow_2d, config, movie, tmp_path, do_3d=False)

    config["levels"] = 1
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        run_flow(
            compute_farneback_flow_2d, config, movie, tmp_path / "nocap", do_3d=False
        )
    assert not [w for w in caught if "2D Farneback" in str(w.message)]


def test_compute_3d_warns_when_padding_dominates(tmp_path):
    """4 real slices, poly_n 5 -> minimum 11 -> 7 padded slices: must warn.

    Also confirms the output is unpadded back to the real Z, which is the
    other thing that would go wrong quietly (a flow computed on the padded
    volume but sliced from the wrong end would not raise).
    """
    pytest.importorskip("opticalflow3D")
    from mhat.opticalflow.farneback import compute_farneback_flow_3d

    movie = np.random.default_rng(0).random((2, 4, 16, 16), dtype=np.float32)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        out = run_flow(
            compute_farneback_flow_3d,
            flow_config_3d(poly_n=5),
            movie,
            tmp_path,
            do_3d=True,
        )

    padding_warnings = [w for w in caught if "replicated edge slices" in str(w.message)]
    assert padding_warnings, "no padding warning with 7 padded slices on 4 real ones"
    assert "smaller poly_n" in str(padding_warnings[0].message)

    assert out["flow_raw"].shape == (2, 4, 16, 16, 3)
    assert np.isfinite(out["flow_raw"][0]).all()
    assert not out["flow_raw"][-1].any()


# ------------------------------------------------------------------- component order

# Distinct primes so any swap or mis-scaling is a different number.
VX, VY, VZ, CONF = 2.0, 3.0, 5.0, 0.25


def test_3d_components_are_axis_ordered_and_rescaled_per_axis(tmp_path, monkeypatch):
    """(vz, vy, vx) in the store, each times its own axis' downsample factor.

    ``farneback_3d`` is replaced by a fake returning constant components on
    the downsampled grid, so this pins MHAT's stacking and upsampling
    arithmetic and nothing about opticalflow3D's estimate. The factor is
    anisotropic because an isotropic one hides a swapped pairing.
    """
    torch = pytest.importorskip("torch")
    farneback_functions = pytest.importorskip(
        "opticalflow3D.helpers.farneback_functions"
    )
    from mhat.opticalflow.farneback import compute_farneback_flow_3d

    ds_z, ds_y, ds_x = 1, 2, 4
    T, Z, Y, X = 2, 6, 16, 32  # Z = 6 clears the poly_n 3 pyramid minimum
    seen = []

    def fake_farneback_3d(prev, curr, **kwargs):
        seen.append(tuple(prev.shape))
        const = lambda v: torch.full(tuple(prev.shape), v, dtype=torch.float32)  # noqa: E731
        return const(VX), const(VY), const(VZ), const(CONF)  # opticalflow3D's order

    monkeypatch.setattr(farneback_functions, "farneback_3d", fake_farneback_3d)

    movie = np.random.default_rng(0).random((T, Z, Y, X), dtype=np.float32)
    out = run_flow(
        compute_farneback_flow_3d,
        flow_config_3d(downsample_factor=(ds_z, ds_y, ds_x)),
        movie,
        tmp_path,
        do_3d=True,
    )

    # The fake must have been fed the downsampled grid, or the test is vacuous.
    assert seen == [(Z // ds_z, Y // ds_y, X // ds_x)]

    assert out["flow_raw"].attrs["channel_order"] == ["z", "y", "x"]
    flow = out["flow_raw"][0]
    assert flow.shape == (Z, Y, X, 3)
    np.testing.assert_allclose(flow[..., 0], VZ * ds_z, err_msg="vz (component 0)")
    np.testing.assert_allclose(flow[..., 1], VY * ds_y, err_msg="vy (component 1)")
    np.testing.assert_allclose(flow[..., 2], VX * ds_x, err_msg="vx (component 2)")
    np.testing.assert_allclose(out["confidence"][0], CONF)

    # And the reader hands the same thing back, unreversed.
    np.testing.assert_array_equal(open_flow_raw(out)[0], flow)


def test_2d_components_are_axis_ordered(tmp_path, monkeypatch):
    """OpenCV returns (dx, dy); the store must hold (vy, vx)."""
    import cv2

    from mhat.opticalflow.farneback import compute_farneback_flow_2d

    def fake_calc(prev, curr, *args, **kwargs):
        out = np.empty((*prev.shape, 2), dtype=np.float32)
        out[..., 0], out[..., 1] = VX, VY  # OpenCV's (dx, dy)
        return out

    monkeypatch.setattr(cv2, "calcOpticalFlowFarneback", fake_calc)

    movie = np.random.default_rng(0).random((2, 16, 16), dtype=np.float32)
    out = run_flow(
        compute_farneback_flow_2d, flow_config_2d(), movie, tmp_path, do_3d=False
    )

    assert out["flow_raw"].attrs["channel_order"] == ["y", "x"]
    flow = out["flow_raw"][0]
    np.testing.assert_allclose(flow[..., 0], VY, err_msg="vy (component 0)")
    np.testing.assert_allclose(flow[..., 1], VX, err_msg="vx (component 1)")


@pytest.mark.parametrize("ds, n, size", [(2, 5, 10), (4, 6, 22), (3, 5, 14)])
def test_upsample_puts_sample_k_at_original_index_k_times_ds(ds, n, size):
    """A field holding its own original position must come back as that position.

    ``scipy.ndimage.zoom`` stretches first-to-last sample and so reads the flow
    from up to ``ds - 1`` pixels away at the far edge: finite, smooth, and wrong
    by an amount that grows with distance, which nothing downstream notices.
    """
    ramp = (np.arange(n) * ds).astype(np.float32)
    field = ramp[:, None] * np.ones((1, 3), np.float32)
    up = upsample_linear(field[..., None], (ds, 1), (size, 3))

    want = np.minimum(np.arange(size), (n - 1) * ds)  # past the last sample: held
    np.testing.assert_allclose(up[:, 0, 0], want, atol=1e-5)
    assert up.shape == (size, 3, 1)


def test_confidence_score_is_high_for_small_residuals():
    """opticalflow3D's confidence is a signed residual, smaller |c| = better.

    Gating on the raw value (|c| above a threshold) kept the *least* confident
    voxels, and nothing failed. The score must rank by |c|, ignore sign, give
    tied zeros the top score together, and zero out a placeholder frame.
    """
    conf = np.array([[0.0, 0.0, 0.5], [-0.1, 0.1, -2.0]], dtype=np.float32)
    score = confidence_score(conf)

    assert score.shape == conf.shape and score.dtype == np.float32
    np.testing.assert_allclose(score[0, :2], 1.0)  # tied zeros share the best rank
    assert score[1, 0] == score[1, 1]  # sign does not matter
    assert score[0, 0] > score[1, 0] > score[0, 2] > score[1, 2]  # |c| ordering
    np.testing.assert_allclose(score[1, 2], 1 / conf.size)  # worst: 1/n, not 0

    np.testing.assert_array_equal(confidence_score(np.zeros((2, 3))), 0.0)


def test_confidence_score_mask_ranks_only_inside_it():
    """Background residuals are tiny; ranked against them, every object voxel
    with a nonzero residual would score near 0 and one gate fits all thresholds.
    """
    conf = np.array([1e-12, 2e-12, 3e-12, 0.0, 1e-3, 2e-3, 3e-3, 0.0])
    inside = np.array([False] * 3 + [True] * 5)

    whole = confidence_score(conf)
    masked = confidence_score(conf, mask=inside)

    assert whole[4:7].max() < 0.5  # object voxels crushed to the bottom
    np.testing.assert_allclose(masked[:3], 0.0)  # outside the mask: never passes
    np.testing.assert_allclose(masked[[3, 7]], 1.0)  # tied zeros, best rank
    np.testing.assert_allclose(masked[4:7], [0.6, 0.4, 0.2])  # 1 - rank / 5


# TODO(publish): delete along with the legacy read path in
# mhat.opticalflow.utils once every flow store has been regenerated.
@pytest.mark.parametrize("ndim", [2, 3], ids=["2d", "3d"])
def test_legacy_store_is_reversed_on_read(tmp_path, ndim):
    """A store with no ``channel_order`` marker is x-first and comes back
    reversed, eagerly and as dask, so that x and z are not silently swapped.
    """
    spatial = (4, 8, 8)[-ndim:]
    legacy = np.empty((2, *spatial, ndim), dtype=np.float32)
    xfirst = (VX, VY, VZ)[:ndim]
    for c, v in enumerate(xfirst):
        legacy[..., c] = v

    root = zarr.open(str(tmp_path / "legacy.zarr"), mode="w")
    root.create_dataset("flow_raw", data=legacy)  # no marker: pre-2026-09-21

    with pytest.warns(UserWarning, match="legacy x-first"):
        eager = open_flow_raw(root)
    with pytest.warns(UserWarning, match="legacy x-first"):
        lazy = open_flow_raw(root, dask=True)

    expected = np.empty_like(legacy)
    for c, v in enumerate(reversed(xfirst)):  # axis order
        expected[..., c] = v
    assert eager.shape == legacy.shape
    np.testing.assert_array_equal(eager[0], expected[0])
    np.testing.assert_array_equal(np.asarray(lazy), expected)
    assert FLOW_CHANNEL_ORDER[ndim] == (["y", "x"] if ndim == 2 else ["z", "y", "x"])

    # Selecting a component in the same subscript would defeat the reversal.
    with pytest.raises(IndexError):
        eager[0, ..., 0]


def test_downsample_blurs_detail_finer_than_the_coarse_grid():
    """Alternating columns carry no coarse structure: plain ``[::2]`` keeps one
    phase of them (all 0 or all 255), a blurred subsample averages to the middle."""
    import dask.array as da

    cols = np.tile(np.array([0.0, 255.0], dtype=np.float32), 16)
    movie = np.broadcast_to(cols, (2, 32, 32)).copy()  # (t, y, x), stripes along x

    out = downsample_antialiased(da.from_array(movie, chunks=(1, 32, 32)), (2, 2))
    out = out.compute()

    assert out.shape == (2, 16, 16)
    interior = out[:, 2:-2, 2:-2]
    assert np.all(np.abs(interior - 127.5) < 30)  # plain slicing gives 0 or 255


def test_normalize_scales_by_global_range_and_rejects_a_constant_movie():
    import dask.array as da

    from mhat.opticalflow.farneback import normalize_to_uint8

    movie = np.array([[[10.0, 20.0]], [[30.0, 50.0]]], dtype=np.float32)  # (t, y, x)
    out = normalize_to_uint8(da.from_array(movie, chunks=(1, 1, 2))).compute()
    assert out.dtype == np.uint8
    assert out.min() == 0 and out.max() == 255
    assert out[0, 0, 1] == int((20 - 10) / 40 * 255)  # range spans both frames

    with pytest.raises(ValueError, match="constant"):
        normalize_to_uint8(da.from_array(np.full((2, 1, 2), 7.0), chunks=-1))
