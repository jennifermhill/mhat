import warnings

import cv2
import dask.array as da
import numpy as np
from scipy.ndimage import gaussian_filter
from tqdm import tqdm

from mhat.opticalflow.utils import enhance_contrast_AHE

# opticalflow3D is imported inside compute_farneback_flow_3d, not here. It is an
# optional dependency (the `flow3d` extra) that pulls in torch, and the 2D path
# below is pure OpenCV — importing it at module scope would make torch a hard
# requirement of the whole core install.


def _import_farneback_3d():
    try:
        from opticalflow3D.helpers.farneback_functions import farneback_3d
    except ImportError as exc:  # pragma: no cover - depends on optional install
        raise ImportError(
            "3D Farneback optical flow requires the 'flow3d' extra, which is not "
            "installed. Install it with:\n"
            '    pip install -e ".[flow3d]"\n'
            "Note this is the PyTorch fork at "
            "https://github.com/jennifermhill/opticalflow3d, not the cupy/CUDA "
            "package of the same name on PyPI. The 2D Farneback path "
            "(compute_farneback_flow_2d) needs none of this."
        ) from exc
    return farneback_3d


def upsample_linear(arr, factors, out_shape):
    """Linearly interpolate a field computed on ``[::factor]`` back to full size.

    Sample ``k`` of the downsampled field sits at original index ``k * factor``,
    so output index ``j`` reads position ``j / factor``; positions past the last
    sample hold its value. (``scipy.ndimage.zoom`` aligns the first and last
    samples instead, which agrees at index 0 and drifts by up to ``factor - 1``
    original pixels at the far end.)

    Args:
        arr: The downsampled field. Its first ``len(factors)`` axes are the
            subsampled spatial ones; any trailing axes (flow components) are
            carried through.
        factors: The subsampling factor of each of those axes.
        out_shape: The full-size length of each of those axes.

    Returns:
        A float32 array of the original size along the spatial axes.
    """
    out = np.asarray(arr, dtype=np.float32)
    for axis, (factor, size) in enumerate(zip(factors, out_shape, strict=True)):
        if factor == 1:
            continue
        n = out.shape[axis]
        pos = np.arange(size, dtype=np.float32) / factor
        lo = np.minimum(pos.astype(int), n - 1)
        hi = np.minimum(lo + 1, n - 1)
        frac = np.clip(pos - lo, 0.0, 1.0).astype(np.float32)
        shape = [1] * out.ndim
        shape[axis] = size
        frac = frac.reshape(shape)
        near, far = np.take(out, lo, axis=axis), np.take(out, hi, axis=axis)
        out = near * (1 - frac) + far * frac
    return out


def downsample_antialiased(frames, factors):
    """Subsample the trailing axes of a dask movie after a low-pass blur.

    ``factors`` gives the step for the last ``len(factors)`` axes; leading axes
    (time, and z when flow is computed per plane) are untouched. Each
    subsampled axis is first smoothed with a Gaussian of sigma ``factor / 2``,
    so detail finer than the coarse grid is averaged out instead of aliasing
    into false structure the flow then tracks. Axes with factor 1 are neither
    blurred nor sliced. The blur is done per leading index on whole planes or
    volumes (the trailing axes are rechunked to one chunk), so it needs no
    overlap between chunks and the volume edge uses ``mode="nearest"``.
    """
    factors = tuple(int(f) for f in factors)
    if all(f == 1 for f in factors):
        return frames
    n_lead = frames.ndim - len(factors)
    sigma = (0.0,) * n_lead + tuple(f / 2 if f > 1 else 0.0 for f in factors)
    frames = frames.rechunk(dict.fromkeys(range(n_lead, frames.ndim), -1))
    blurred = frames.map_blocks(
        lambda block: gaussian_filter(
            block.astype(np.float32), sigma=sigma, mode="nearest"
        ),
        dtype=np.float32,
    )
    keep = (slice(None),) * n_lead + tuple(slice(None, None, f) for f in factors)
    return blurred[keep]


def normalize_to_uint8(frames):
    """Scale a dask movie to 0-255 ``uint8`` by its global minimum and maximum.

    The two scalars are computed once, here, in a single pass. Left lazy they
    would sit inside the graph of ``frames``, and every later
    ``frames[i].compute()`` would redo the reductions over the whole movie.
    A constant movie has no range to scale (0/0), and a flow on it is
    meaningless, so it raises.
    """
    min_val, max_val = da.compute(frames.min(), frames.max())
    if max_val == min_val:
        raise ValueError(
            f"Cannot normalize a constant movie (every value is {min_val}); "
            "optical flow on it is undefined."
        )
    return ((frames - min_val) / (max_val - min_val) * 255).astype(np.uint8)


def effective_levels_farneback_2d(shape, pyr_scale, levels, min_size=32):
    """Pyramid levels ``cv2.calcOpticalFlowFarneback`` will actually use.

    OpenCV extends its pyramid only while both image axes stay at least
    ``min_size`` = 32 px (``optflowgf.cpp``): it stops at the first level where
    ``min(rows, cols) * pyr_scale ** k`` falls below that and then **silently
    ignores every level requested beyond it**, so a ``levels`` above the cap
    changes nothing at all. That is easy to misread as "pyramid depth does not
    matter here" -- on 512 px data at ``pyr_scale`` 0.5 the cap is 4, so 5 and
    above give bit-identical flow, and only a larger ``pyr_scale`` buys depth
    (0.8 allows 12). ``levels`` counts levels *below* full resolution, so 0 is a
    legitimate answer: the base level alone.

    ``shape`` is the (rows, cols) OpenCV is handed, i.e. **after**
    ``downsample_factor`` has been applied -- the cap is on what it sees, the
    same way the 3D pyramid minimum applies after subsampling
    (:func:`pad_to_pyramid_minimum`).

    Verified against ``cv2.calcOpticalFlowFarneback`` (2026-11-12) over 30
    combinations of shape and ``pyr_scale``, including non-square and
    cap-is-zero cases: the value returned is the smallest ``levels`` whose flow
    is bit-identical to a much larger request.
    """
    if not 0 < pyr_scale < 1:
        raise ValueError(f"pyr_scale must be in (0, 1), got {pyr_scale}")

    used, scale = 0, 1.0
    while used < int(levels):
        scale *= pyr_scale
        if min(shape) * scale < min_size:
            break
        used += 1
    return used


def compute_farneback_flow_2d(config, zarr_img, output_zarr):
    """In-plane Farneback flow, computed independently on every 2D plane.

    ``zarr_img`` is (t, *lead, y, x): ``lead`` is the z axis for a 3D movie and
    empty for a 2D one, so the plane loop below runs once per z slice in 3D and
    exactly once in 2D. Nothing else about the computation differs.
    """
    _T, *lead, Y, X = zarr_img.shape

    ds_factor = config.get("downsample_factor", 1)

    frames_ds = downsample_antialiased(zarr_img, (ds_factor, ds_factor))

    # OpenCV caps the pyramid at 32 px and ignores the rest of the requested
    # levels without saying so, which reads as "depth does not help" when the
    # deeper runs are in fact the same run (effective_levels_farneback_2d).
    plane_shape = frames_ds.shape[-2:]
    used_levels = effective_levels_farneback_2d(
        plane_shape, config["pyr_scale"], config["levels"]
    )
    if used_levels < config["levels"]:
        at_08 = effective_levels_farneback_2d(plane_shape, 0.8, config["levels"])
        if min(plane_shape) < 32:
            hint = (
                "the plane is already below the 32 px floor, so no level "
                "under full resolution is possible at any pyr_scale"
            )
        elif at_08 > used_levels:
            hint = f"raise pyr_scale (0.8 would allow {at_08} here)"
        else:
            hint = "pyr_scale is already as deep as this plane size allows"
        warnings.warn(
            f"2D Farneback: levels={config['levels']} was requested but OpenCV "
            f"will use {used_levels} -- it stops below 32 px, and the shorter "
            f"plane axis ({min(plane_shape)} px after downsampling by "
            f"{ds_factor}) at pyr_scale={config['pyr_scale']} reaches that at "
            f"level {used_levels + 1}. Levels above the cap change nothing, so "
            f"the extra depth is not being applied; {hint}.",
            stacklevel=2,
        )

    print("Normalizing all frames...")
    frames_norm = normalize_to_uint8(frames_ds)

    n_planes = int(np.prod(lead)) if lead else 1
    for plane_no, plane in enumerate(np.ndindex(*lead)):
        print(f"Computing flow for plane {plane_no}/{n_planes - 1} {plane}")
        frames_slice = frames_norm[(slice(None), *plane)]
        prev_frame = frames_slice[0].compute()
        if config["hyperparams"]["enhance_contrast"]:
            prev_frame = enhance_contrast_AHE(prev_frame)

        prev_flow = None

        for i in tqdm(range(1, frames_slice.shape[0]), desc="Computing optical flow"):
            curr_frame = frames_slice[i].compute()
            if config["hyperparams"]["enhance_contrast"]:
                curr_frame = enhance_contrast_AHE(curr_frame)

            flow = cv2.calcOpticalFlowFarneback(
                prev_frame,
                curr_frame,
                None,
                pyr_scale=config["pyr_scale"],
                levels=config["levels"],
                winsize=config["winsize"],
                iterations=config["iterations"],
                poly_n=config["poly_n"],
                poly_sigma=config["poly_sigma"],
                flags=cv2.OPTFLOW_FARNEBACK_GAUSSIAN,
            )
            # OpenCV returns (dx, dy); the store is (vy, vx), in axis order like
            # every other component vector in the repo (see utils.FLOW_CHANNEL_ORDER).
            flow = flow[..., ::-1]

            if (
                prev_flow is not None
                and config["hyperparams"]["temporal_smoothing"] is True
            ):
                alpha = config["hyperparams"]["temporal_smoothing_sigma"]
                flow = alpha * flow + (1 - alpha) * prev_flow

            prev_frame = curr_frame
            prev_flow = flow

            if ds_factor > 1:
                flow = upsample_linear(flow, (ds_factor, ds_factor), (Y, X))
                # Displacements were measured in downsampled pixels.
                flow *= ds_factor

            output_zarr["flow_raw"][(i - 1, *plane)] = flow.astype(np.float32)

    # Add empty flow for the last frame (since we compute flow between pairs of frames)
    output_zarr["flow_raw"][-1, ...] = np.zeros((*lead, Y, X, 2), dtype=np.float32)

    return output_zarr["flow_raw"]  # return the computed flow dataset


def min_size_for_farneback_3d(scale, levels, poly_n):
    """Smallest axis length for which every pyramid level survives opticalflow3D.

    ``farneback_3d`` builds its pyramid by repeated ``int(round(size * scale))``
    (``gaussian_pyramid_3d``), so level sizes are not ``size * scale**k`` -- they
    round half-to-even and get stuck at fixed points (at scale 0.8 a length of 2
    maps to 2 forever; at 0.5 a length of 1 rounds to 0). At every level the
    polynomial expansion (``make_abc_fast``) pads each axis by ``(poly_n - 1) // 2``
    with ``mode="reflect"``, and torch requires a reflect pad to be strictly
    smaller than the axis it pads. The presmoothing and ``winsize`` filters use
    replicate padding and impose nothing. So the binding constraint is that the
    coarsest level exceeds ``(poly_n - 1) // 2``, and the only reliable way to
    find the smallest length that satisfies it is to replay the pyramid.

    Verified against ``farneback_3d`` on synthetic volumes (2026-09-21): the
    predicted minimum matches the first non-failing Z for (0.8, 8 levels,
    poly_n 5) -> 14, (0.5, 3, 3) -> 6 and (0.5, 3, 5) -> 11.
    """
    pad = (int(poly_n) - 1) // 2

    def coarsest(size):
        for _ in range(int(levels) - 1):
            size = round(size * scale)
        return size

    size = pad + 1
    while coarsest(size) <= pad:
        size += 1
    return size


def pad_to_pyramid_minimum(size, ds, min_size):
    """Edge slices to add to an axis so its subsampled length is ``min_size``.

    The volume is subsampled ``[::ds]`` before it reaches ``farneback_3d``, and
    the pyramid minimum (:func:`min_size_for_farneback_3d`) applies to what that
    function sees, so the check is on ``ceil(size / ds)``, not on ``size``.
    """
    return max(0, ds * (min_size - 1) + 1 - size)


def compute_farneback_flow_3d(config, zarr_img, output_zarr):
    """Volumetric Farneback flow. 3D data only -- there is no 2D analogue.

    2D datasets use compute_farneback_flow_2d alone; opticalflow.py refuses to
    ask for a 3D flow on a 2D movie rather than reaching here.
    """
    farneback_3d = _import_farneback_3d()

    assert zarr_img.ndim == 4, (
        f"3D optical flow needs a (t, z, y, x) movie, got shape {zarr_img.shape}"
    )
    _T, Z, Y, X = zarr_img.shape

    ds_factor = config.get("downsample_factor", [1, 1, 1])

    # Pad each axis up to the smallest length the pyramid can survive (see
    # min_size_for_farneback_3d), measured after downsampling, which is what
    # farneback_3d sees. Edge-mode padding adds replicated slices, so the more
    # of them there are relative to the real ones, the less the flow along that
    # axis says about the data. Odd sizes are fine and are left alone.
    pads = []
    for name, size, ds, scale in zip(
        "ZYX", (Z, Y, X), ds_factor, config["pyr_scale"], strict=True
    ):
        min_size = min_size_for_farneback_3d(scale, config["levels"], config["poly_n"])
        pad = pad_to_pyramid_minimum(size, ds, min_size)
        n_real = -(-size // ds)
        n_padded = -(-(size + pad) // ds) - n_real
        if n_padded >= n_real:
            warnings.warn(
                f"3D Farneback: the volume has {size} {name} voxels ({n_real} "
                f"after downsampling by {ds}) but pyr_scale in {name} = {scale}, "
                f"levels={config['levels']}, poly_n={config['poly_n']} need at "
                f"least {min_size}, so {n_padded} replicated edge slices are "
                f"being added -- at least as many as the real ones. The {name} "
                f"component of the flow will be dominated by padding; consider a "
                f"larger pyr_scale in {name}, fewer levels, a smaller poly_n, or "
                f"a smaller downsample_factor.",
                stacklevel=2,
            )
        pads.append(pad)
    pad_z, pad_y, pad_x = pads
    if pad_z != 0 or pad_y != 0 or pad_x != 0:
        zarr_img = da.pad(
            zarr_img, ((0, 0), (0, pad_z), (0, pad_y), (0, pad_x)), mode="edge"
        )

    frames_ds = downsample_antialiased(zarr_img, ds_factor)

    print("Normalizing all frames...")
    frames_norm = normalize_to_uint8(frames_ds)

    prev_frame = frames_norm[0].compute()
    if config["hyperparams"]["enhance_contrast"]:
        prev_frame = enhance_contrast_AHE(prev_frame)

    prev_flow = None

    for i in tqdm(range(1, frames_norm.shape[0]), desc="Computing optical flow"):
        curr_frame = frames_norm[i].compute()
        if config["hyperparams"]["enhance_contrast"]:
            curr_frame = enhance_contrast_AHE(curr_frame)

        vx, vy, vz, confidence = farneback_3d(
            prev_frame,
            curr_frame,
            iters=config["iterations"],
            num_levels=config["levels"],
            scale=config["pyr_scale"],
            spatial_size=config["poly_n"],
            sigma_k=config["poly_sigma"],
            filter_type=config["filter_type"],
            filter_size=config["winsize"],
            presmoothing=config["presmoothing"],
        )

        vx_np = vx.cpu().numpy()
        vy_np = vy.cpu().numpy()
        vz_np = vz.cpu().numpy()
        confidence_np = confidence.cpu().numpy()
        # Components in axis order, (vz, vy, vx), like every other vector in
        # the repo (see utils.FLOW_CHANNEL_ORDER); farneback_3d hands them
        # back as separate arrays.
        flow = np.stack((vz_np, vy_np, vx_np), axis=-1)

        if (
            prev_flow is not None
            and config["hyperparams"]["temporal_smoothing"] is True
        ):
            alpha = config["hyperparams"]["temporal_smoothing_sigma"]
            flow = alpha * flow + (1 - alpha) * prev_flow

        prev_frame = curr_frame
        prev_flow = flow

        if any(f > 1 for f in ds_factor):
            # Back to the original size, not the padded one: the padding is
            # only there to give the pyramid enough slices.
            flow = upsample_linear(flow, ds_factor, (Z, Y, X))
            confidence_np = upsample_linear(confidence_np, ds_factor, (Z, Y, X))
            # Displacements were measured in downsampled voxels. Components are
            # stored in axis order, so this is a plain broadcast.
            flow *= np.asarray(ds_factor, dtype=flow.dtype)

        # Unpad (only needed when nothing was upsampled).
        flow = flow[:Z, :Y, :X, :]
        confidence_np = confidence_np[:Z, :Y, :X]

        output_zarr["flow_raw"][i - 1] = flow.astype(np.float32)
        # Stored as opticalflow3D returns it (a residual, smaller is better);
        # readers turn it into a score with utils.confidence_score.
        output_zarr["confidence"][i - 1] = confidence_np.astype(np.float32)

    # Add empty flow and confidence for the last frame (flow is computed
    # between pairs of frames)
    output_zarr["flow_raw"][-1] = np.zeros((Z, Y, X, 3), dtype=np.float32)
    output_zarr["confidence"][-1] = np.zeros((Z, Y, X), dtype=np.float32)

    return output_zarr["flow_raw"]
