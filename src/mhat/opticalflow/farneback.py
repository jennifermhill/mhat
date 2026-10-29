import warnings

import cv2
import dask.array as da
import numpy as np
from tqdm import tqdm
from scipy.ndimage import zoom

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


def compute_farneback_flow_2d(config, zarr_img, output_zarr):
    """In-plane Farneback flow, computed independently on every 2D plane.

    ``zarr_img`` is (t, *lead, y, x): ``lead`` is the z axis for a 3D movie and
    empty for a 2D one, so the plane loop below runs once per z slice in 3D and
    exactly once in 2D. Nothing else about the computation differs.
    """
    T, *lead, Y, X = zarr_img.shape

    ds_factor = config.get('downsample_factor', 1)

    leading = (slice(None),) * (1 + len(lead))
    frames_ds = zarr_img[(*leading, slice(None, None, ds_factor),
                          slice(None, None, ds_factor))]

    print("Normalizing all frames...")
    max_val = frames_ds.max()
    min_val = frames_ds.min()
    frames_norm = ((frames_ds - min_val) / (max_val - min_val) * 255).astype(np.uint8)

    n_planes = int(np.prod(lead)) if lead else 1
    for plane_no, plane in enumerate(np.ndindex(*lead)):
        print(f"Computing flow for plane {plane_no}/{n_planes - 1} {plane}")
        frames_slice = frames_norm[(slice(None), *plane)]
        prev_frame = frames_slice[0].compute()
        if config['hyperparams']["enhance_contrast"]:
            prev_frame = enhance_contrast_AHE(prev_frame)

        prev_flow = None

        for i in tqdm(range(1, frames_slice.shape[0]), desc="Computing optical flow"):

            curr_frame = frames_slice[i].compute()
            if config['hyperparams']["enhance_contrast"]:
                curr_frame = enhance_contrast_AHE(curr_frame)

            flow = cv2.calcOpticalFlowFarneback(
                prev_frame,
                curr_frame,
                None,
                pyr_scale=config['pyr_scale'],
                levels=config['levels'],
                winsize=config['winsize'],
                iterations=config['iterations'],
                poly_n=config['poly_n'],
                poly_sigma=config['poly_sigma'],
                flags=cv2.OPTFLOW_FARNEBACK_GAUSSIAN
            )
            # OpenCV returns (dx, dy); the store is (vy, vx), in axis order like
            # every other component vector in the repo (see utils.FLOW_CHANNEL_ORDER).
            flow = flow[..., ::-1]

            if prev_flow is not None and config['hyperparams']['temporal_smoothing'] is True:
                alpha = config['hyperparams']['temporal_smoothing_sigma']
                flow = alpha * flow + (1 - alpha) * prev_flow

            prev_frame = curr_frame
            prev_flow = flow

            if ds_factor > 1:
                # Zoom factors for Y, X, and components
                zoom_factors = (ds_factor, ds_factor, 1)
                flow = zoom(flow, zoom_factors, order=1)  # order=1 is bilinear
                # Displacements were measured in downsampled pixels.
                flow *= ds_factor
            
            # Trim any overshoot from upsampling a size ds does not divide.
            flow = flow[:Y, :X, :]

            output_zarr['flow_raw'][(i - 1, *plane)] = flow.astype(np.float32)

    # Add empty flow for the last frame (since we compute flow between pairs of frames)
    output_zarr['flow_raw'][-1, ...] = np.zeros((*lead, Y, X, 2), dtype=np.float32)

    return output_zarr['flow_raw']  # return the computed flow dataset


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
    T, Z, Y, X = zarr_img.shape

    ds_factor = config.get('downsample_factor', [1, 1, 1])

    # Pad each axis up to the smallest length the pyramid can survive (see
    # min_size_for_farneback_3d), measured after downsampling, which is what
    # farneback_3d sees. Edge-mode padding adds replicated slices, so the more
    # of them there are relative to the real ones, the less the flow along that
    # axis says about the data. Odd sizes are fine and are left alone.
    pads = []
    for name, size, ds, scale in zip(
        "ZYX", (Z, Y, X), ds_factor, config['pyr_scale'], strict=True
    ):
        min_size = min_size_for_farneback_3d(scale, config['levels'], config['poly_n'])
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
        zarr_img = da.pad(zarr_img, ((0,0),(0,pad_z),(0,pad_y),(0,pad_x)), mode='edge')

    frames_ds = zarr_img[:, ::ds_factor[0], ::ds_factor[1], ::ds_factor[2]]

    print("Normalizing all frames...")
    max_val = frames_ds.max()
    min_val = frames_ds.min()
    frames_norm = ((frames_ds - min_val) / (max_val - min_val) * 255).astype(np.uint8)

    prev_frame = frames_norm[0].compute()
    if config['hyperparams']['enhance_contrast']:
        prev_frame = enhance_contrast_AHE(prev_frame)

    prev_flow = None

    for i in tqdm(range(1, frames_norm.shape[0]), desc="Computing optical flow"):

        curr_frame = frames_norm[i].compute()
        if config['hyperparams']['enhance_contrast']:
            curr_frame = enhance_contrast_AHE(curr_frame)

        vx, vy, vz, confidence = farneback_3d(
            prev_frame,
            curr_frame,
            iters=config['iterations'],
            num_levels=config['levels'],
            scale=config['pyr_scale'],
            spatial_size=config['poly_n'],
            sigma_k=config['poly_sigma'],
            filter_type=config['filter_type'],
            filter_size=config['winsize'],
            presmoothing=config['presmoothing']
        )

        vx_np = vx.cpu().numpy()
        vy_np = vy.cpu().numpy()
        vz_np = vz.cpu().numpy()
        confidence_np = confidence.cpu().numpy()
        # Components in axis order, (vz, vy, vx), like every other vector in
        # the repo (see utils.FLOW_CHANNEL_ORDER); farneback_3d hands them
        # back as separate arrays.
        flow = np.stack((vz_np, vy_np, vx_np), axis=-1)

        if prev_flow is not None and config['hyperparams']['temporal_smoothing'] is True:
            alpha = config['hyperparams']['temporal_smoothing_sigma']
            flow = alpha * flow + (1 - alpha) * prev_flow
        
        prev_frame = curr_frame
        prev_flow = flow

        if any(f > 1 for f in ds_factor):
            # Zoom factors follow the array axes, (Z, Y, X, components).
            zoom_factors = (*ds_factor, 1)
            flow = zoom(flow, zoom_factors, order=1)  # order=1 is bilinear
            confidence_np = zoom(confidence_np, ds_factor, order=1)
            # Displacements were measured in downsampled voxels. Components are
            # stored in axis order, so this is a plain broadcast.
            flow *= np.asarray(ds_factor, dtype=flow.dtype)
        
        # Unpad, and trim any overshoot from upsampling a size ds does not divide.
        flow = flow[:Z, :Y, :X, :]
        confidence_np = confidence_np[:Z, :Y, :X]

        output_zarr['flow_raw'][i-1] = flow.astype(np.float32)
        # Stored as opticalflow3D returns it (a residual, smaller is better);
        # readers turn it into a score with utils.confidence_score.
        output_zarr['confidence'][i-1] = confidence_np.astype(np.float32)

    # Add empty flow and confidence for the last frame (since we compute flow between pairs of frames)
    output_zarr['flow_raw'][-1] = np.zeros((Z, Y, X, 3), dtype=np.float32)
    output_zarr['confidence'][-1] = np.zeros((Z, Y, X), dtype=np.float32)

    return output_zarr['flow_raw']