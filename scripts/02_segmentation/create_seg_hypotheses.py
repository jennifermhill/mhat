import argparse
import csv
from pathlib import Path

import numpy as np
import toml
import zarr
from skimage.filters import gaussian

# from scipy.ndimage.filters import maximum_filter
# from scipy.ndimage.morphology import distance_transform_edt
from skimage.segmentation import relabel_sequential

from mhat.dataset import Dataset, mark_complete, start_run
from mhat.segmentation.affinities import (
    compute_fluorescent_affinities,
    unwritten_mask,
)
from mhat.segmentation.agglomerate import (
    WATERZ_CONVENTION,
    agglomerate_frame,
    check_waterz_neighborhood,
)
from mhat.segmentation.labels import offset_labels
from mhat.segmentation.threshold_labeling import threshold_labeling
from mhat.utils import get_axes_metadata, seg_chunks


def generate_fragments(data_zarr: Path, output_root, config):
    zarr_root = zarr.open(data_zarr, "r+")
    axes = get_axes_metadata(zarr_root)

    raw_data = zarr_root

    # Raw is (t, c, *spatial) -- (t, c, z, y, x) for a 3D movie, (t, c, y, x)
    # for a 2D one. The channel axis is selected off when each frame is read,
    # so everything written below is (t, *spatial).
    T = raw_data.shape[0]
    spatial_shape = raw_data.shape[2:]

    output_root.create_dataset(
        "fragments",
        shape=(T, *spatial_shape),
        chunks=seg_chunks(spatial_shape),
        dtype=np.uint32,
        overwrite=True,
    )
    output_root["fragments"].attrs["axes"] = axes

    seg_method = config["seg_method"]
    if seg_method == "file":
        # Fragments made elsewhere: any (t, *spatial) integer label array the
        # same shape as the raw movie. They are relabeled below like every
        # other method's, so per-frame numbering (1..n each frame) is fine.
        fragments_path = config["fragments_path"]
        print(f"Using fragments from {fragments_path}.")
        external = zarr.open(fragments_path, mode="r")
        if not isinstance(external, zarr.Array):
            raise ValueError(
                f"fragments_path {fragments_path} must be a zarr array, not a group"
            )
        if external.shape != (T, *spatial_shape):
            raise ValueError(
                f"Fragments at {fragments_path} have shape {external.shape}, but "
                f"the raw movie needs (t, *spatial) = {(T, *spatial_shape)}"
            )
        if not np.issubdtype(external.dtype, np.integer):
            raise ValueError(
                f"Fragments at {fragments_path} must be integer labels, "
                f"got {external.dtype}"
            )
    elif seg_method == "cellpose":
        # torch and cellpose are the [segmentation] extra, so the core install
        # imports them only when this backend is used.
        import torch

        from mhat.segmentation.cellpose import segment_with_cellpose

        # Check for cuda availability
        print("Using Cellpose for segmentation.")
        if torch.cuda.is_available():
            print("CUDA is available. Using GPU for Cellpose.")
            gpu = True
        else:
            print("CUDA is not available. Using CPU for Cellpose.")
            gpu = False
        cellpose_kwargs = config.get("cellpose_params", {})
    else:
        print(f"Using '{seg_method}' threshold segmentation method.")

    max_node_id = 0
    for tp in range(T):
        print(f"Processing frame {tp}")
        frame = raw_data[tp, 0]
        if seg_method == "file":
            # Numbered 1..n before the offset below, whatever the source's
            # numbering: already-unique ids (e.g. fragments from an earlier
            # run) would otherwise be shifted again on every frame and grow
            # without bound. MHAT's own fragments come back with the same ids.
            labels, _, _ = relabel_sequential(np.asarray(external[tp]))
        elif seg_method == "cellpose":
            labels = segment_with_cellpose(frame, gpu=gpu, **cellpose_kwargs)
        else:
            labels = threshold_labeling(
                frame,
                method=seg_method,
                spot_sigma=config["spot_sigma"],
                outline_sigma=config["outline_sigma"],
                threshold=config.get("threshold"),
                mad_k=config.get("mad_k", 9.0),
            )

        labels, max_node_id = offset_labels(
            labels, max_node_id, dtype=output_root["fragments"].dtype
        )
        output_root["fragments"][tp] = labels


def generate_fluorescent_affinities(data_zarr: Path, output_root, config):
    zarr_root = zarr.open(data_zarr, "r+")
    axes = get_axes_metadata(zarr_root)

    raw_data = zarr_root

    T = raw_data.shape[0]
    spatial_shape = raw_data.shape[2:]
    ndim = len(spatial_shape)

    neighborhood = config["neighborhood"]
    # One affinity channel per neighborhood offset, rather than a literal 3, so
    # a 2D dataset's two-offset neighborhood produces two channels.
    n_edges = len(neighborhood)
    assert all(len(offset) == ndim for offset in neighborhood), (
        f"every neighborhood offset must have {ndim} components for this "
        f"{ndim}D dataset: {neighborhood}"
    )

    affinity_shape = (T, n_edges, *spatial_shape)
    output_root.create_dataset(
        "affinities",
        shape=affinity_shape,
        chunks=seg_chunks((n_edges, *spatial_shape)),
        dtype=np.float32,
        overwrite=True,
    )
    output_root["affinities"].attrs["axes"] = axes
    output_root["affinities"].attrs["neighborhood"] = [
        list(offset) for offset in neighborhood
    ]

    affinities = np.zeros(affinity_shape, dtype=np.float32)
    for tp in range(T):
        print(f"Processing frame {tp}")
        frame = raw_data[tp, 0]
        if config["smoothing"] != 0:
            smoothing_sigma = config["smoothing"]
            if not np.isscalar(smoothing_sigma):
                smoothing_sigma = tuple(smoothing_sigma)
                assert len(smoothing_sigma) == ndim, (
                    f"smoothing has {len(smoothing_sigma)} sigmas but this "
                    f"dataset is {ndim}D: {config['smoothing']}"
                )
            frame = gaussian(frame, sigma=smoothing_sigma)
        affinities[tp] = compute_fluorescent_affinities(frame, neighborhood)

    # Normalize affinities to [0, 1] and invert
    max_val = np.max(affinities)
    min_val = np.min(affinities)
    if max_val > 0:
        affinities = (affinities - min_val) / (max_val - min_val)

    affinities = 1.0 - affinities

    # Planes with no voxel one neighborhood step back were never computed.
    # Planes with no voxel one neighborhood step back were never computed.
    # They came out of the inversion as perfect affinity; make them perfect
    # dissimilarity instead.
    affinities[:, unwritten_mask(spatial_shape, neighborhood)] = 0.0

    output_root["affinities"][:] = affinities


# def watershed_from_boundary_distance(
#     boundary_distances, boundary_mask, id_offset=0, min_seed_distance=50
# ):
#     max_filtered = maximum_filter(boundary_distances, min_seed_distance)
#     maxima = max_filtered == boundary_distances
#     seeds, n = label(maxima)

#     print(f"Found {n} fragments")

#     if n == 0:
#         return np.zeros(boundary_distances.shape, dtype=np.uint64), id_offset

#     seeds[seeds != 0] += id_offset

#     fragments = watershed(
#         boundary_distances.max() - boundary_distances, seeds, mask=boundary_mask
#     )

#     ret = (fragments.astype(np.uint64), n + id_offset)

#     return ret


# def watershed_from_affinities(
#     affs, max_affinity_value=1.0, id_offset=0, min_seed_distance=3
# ):
#     mean_affs = 0.33 * (affs[:, 0] + affs[:, 1] + affs[:, 2])

#     boundary_mask = mean_affs > 0.5 * max_affinity_value

#     fragments = np.zeros(mean_affs.shape, dtype=np.uint64)

#     for time in range(0, affs.shape[0]):
#         boundary_distances = distance_transform_edt(boundary_mask[time])

#         frags, id_offset = watershed_from_boundary_distance(
#             boundary_distances,
#             boundary_mask[time],
#             id_offset=id_offset,
#             min_seed_distance=min_seed_distance,
#         )
#         fragments[time] = frags

#     return fragments

# waterz scoring functions selectable by name in the config's [waterz_params]
# table. Anything else is refused: an unknown name used to fall back to the
# default score silently, so a misspelled or custom scoring function produced a
# plausible segmentation from the wrong criterion.
SCORING_FUNCTIONS = {
    None: "OneMinus<MeanAffinity<RegionGraphType, ScoreValue>>",
    "random": "Random<RegionGraphType>",
    "symmetric": (
        "Divide<"
        "Subtract<MaxSize<RegionGraphType>, MinSize<RegionGraphType>>,"
        "Add<MaxSize<RegionGraphType>, MinSize<RegionGraphType>>"
        ">"
    ),
}


def scoring_function_expr(waterz_params):
    """The waterz expression for the config's ``scoring_function``.

    Omitted means the default mean-affinity score.

    Raises:
        ValueError: If ``scoring_function`` names anything else.
    """
    name = dict(waterz_params or {}).get("scoring_function")
    if name not in SCORING_FUNCTIONS:
        known = sorted(k for k in SCORING_FUNCTIONS if k is not None)
        raise ValueError(
            f"Unknown waterz scoring_function {name!r}. Supported: {known}, or "
            f"omit it for the default mean-affinity score."
        )
    return SCORING_FUNCTIONS[name]


def get_segmentation(output_root, threshold, outfile, waterz_params, neighborhood=None):
    """Agglomerate the fragments frame by frame and record the merge history.

    The affinities are handed to waterz as stored, so ``neighborhood`` must be
    waterz's own channel order (``agglomerate_frame`` checks it). It falls
    back to the neighborhood recorded on the affinities array by
    ``generate_fluorescent_affinities``. ``waterz_params`` is the config's
    ``[waterz_params]`` table; only its ``scoring_function`` is read (see
    ``scoring_function_expr``, which refuses unknown names).
    """
    affinities = output_root["affinities"][:].astype(np.float32)
    fragments = output_root["fragments"][:]

    axes = get_axes_metadata(output_root["fragments"])

    T = fragments.shape[0]
    spatial_shape = fragments.shape[1:]
    if neighborhood is None:
        neighborhood = output_root["affinities"].attrs.get("neighborhood")
    score_func = scoring_function_expr(waterz_params)

    output_root.create_dataset(
        "segmentations",
        shape=(T, *spatial_shape),
        chunks=seg_chunks(spatial_shape),
        dtype=np.uint32,
        overwrite=True,
    )
    output_root["segmentations"].attrs["axes"] = axes
    output_root["segmentations"].attrs["waterz_convention"] = WATERZ_CONVENTION

    # Process each timepoint and channel separately
    all_merge_history = []

    for t in range(T):
        print(f"Processing timepoint {t}")

        segmentation, merge_history = agglomerate_frame(
            affs=affinities[t],
            fragments=fragments[t],
            threshold=threshold,
            neighborhood=neighborhood,
            scoring_function=score_func,
        )

        output_root["segmentations"][t] = segmentation

        for row in merge_history:
            row["cost"] = row.pop("score")  # Rename 'score' to 'cost'
            row["timepoint"] = t
            all_merge_history.append(row)

    # Write all merge history to file
    fields = ["a", "b", "c", "cost", "timepoint"]

    with open(outfile, "w") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in all_merge_history:
            writer.writerow(row)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    args = parser.parse_args()
    config = toml.load(args.config)

    ds = Dataset.from_config(config)
    data_dir = ds.require_raw_path()
    print(f"Loading data from {data_dir}")

    # Fail on a pre-2026-09-17 (x-first) neighborhood before any work is done.
    ndim = zarr.open(data_dir, "r").ndim - 2  # raw is (t, c, *spatial)
    check_waterz_neighborhood(config["affinity_params"]["neighborhood"], ndim)
    # Same for the scoring function, so a bad name fails before fragments.
    scoring_function_expr(config.get("waterz_params"))
    # Same for the agglomeration threshold: it is used only after cellpose and
    # the affinities, so a missing one would burn the GPU job and leave a
    # `completed = false` stub behind.
    if not config.get("skip_merges", False):
        if "merge_threshold" not in config:
            if "merge_thresholds" in config:
                raise ValueError(
                    "`merge_thresholds` was renamed `merge_threshold` (a scalar): "
                    f"replace merge_thresholds = {config['merge_thresholds']!r} "
                    "with a single value."
                )
            raise ValueError("The config is missing `merge_threshold`.")
        threshold = config["merge_threshold"]
        if isinstance(threshold, bool) or not isinstance(threshold, (int, float)):
            raise ValueError(
                f"`merge_threshold` must be a single number, got {threshold!r}."
            )

    ds.bind_raw()

    exp_uid = config.get("exp_uid") or ds.new_uid()
    config["exp_uid"] = exp_uid
    # Segmentations from before 2026-09-17 fed waterz the affinity channels in
    # the wrong order and one voxel off; this key marks a run as post-fix.
    config["waterz_convention"] = WATERZ_CONVENTION

    output_dir = ds.prepare_run_dir("segmentation", exp_uid)
    print(f"Saving results to {output_dir}")

    start_run(output_dir, config)

    output_root = zarr.open(output_dir / "data.zarr", "a")
    generate_fragments(data_dir, output_root, config["seg_params"])
    generate_fluorescent_affinities(data_dir, output_root, config["affinity_params"])

    merge_history_file = output_dir / "merge_history.csv"

    if config.get("skip_merges", False):
        print(
            "Skipping waterz agglomeration (skip_merges=True). "
            "Writing empty merge history."
        )
        fields = ["a", "b", "c", "cost", "timepoint"]
        with open(merge_history_file, "w") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
    else:
        get_segmentation(
            output_root,
            threshold,
            merge_history_file,
            config.get("waterz_params"),
            neighborhood=config["affinity_params"]["neighborhood"],
        )
    mark_complete(output_dir)
