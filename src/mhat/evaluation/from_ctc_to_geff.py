import os
import re
import shutil
import warnings
from pathlib import Path
from typing import Literal

import geff
import numpy as np
import tifffile
import zarr
from geff.core_io import write_arrays
from geff_spec import Axis, GeffMetadata, RelatedObject
from skimage.measure import regionprops
from zarr.storage import StoreLike

from mhat.utils import seg_chunks

# Node ids run to one per object per frame, which outgrows the uint16 the CTC
# marker tifs use; uint32 also matches the dtype run_tracking writes.
SEG_DTYPE = np.uint32


def _frames_from_file_names(ctc_path: Path) -> tuple[list[Path], list[int]]:
    """The directory's tifs in frame order, with each one's frame index.

    The index is the number in the file name (``man_track012.tif`` is frame 12),
    not the file's position in a sorted list: with a tif missing, or names that
    are not zero-padded (``man_track10`` sorts before ``man_track2``), position
    would shift or reorder every later frame, and the predictions' ``time`` is
    the movie's frame index. Missing frames come out empty, with a warning.

    Names counting from 1 (``man_track001`` first) are taken as 1-based and
    start at frame 0, as before. Files whose names carry no number fall back to
    their position in the sorted list, with a warning.

    Raises:
        ValueError: If there are no tifs, or two share a frame number.
    """
    files = list(ctc_path.glob("*.tif"))
    if not files:
        raise ValueError(f"No tif files found in the CTC directory {ctc_path}")
    matches = [re.search(r"(\d+)\.tif$", f.name) for f in files]
    if not all(matches):
        warnings.warn(
            f"{ctc_path}: some tif names end in no frame number, so the "
            f"position in the sorted file list is used as the frame index. A "
            f"missing or extra tif would shift every later frame.",
            stacklevel=3,
        )
        files = sorted(files)
        return files, list(range(len(files)))

    numbered = sorted((int(m.group(1)), f) for m, f in zip(matches, files))
    numbers = [n for n, _ in numbered]
    duplicated = sorted({n for n in numbers if numbers.count(n) > 1})
    if duplicated:
        raise ValueError(f"{ctc_path} has more than one tif for frame(s) {duplicated}")
    offset = 1 if numbers[0] == 1 else 0
    indices = [n - offset for n in numbers]
    if indices[0] != 0:
        warnings.warn(
            f"{ctc_path}: the first tif is frame {indices[0]}, so frames "
            f"0-{indices[0] - 1} are left empty.",
            stacklevel=3,
        )
    missing = sorted(set(range(indices[0], indices[-1] + 1)) - set(indices))
    if missing:
        warnings.warn(
            f"{ctc_path}: no tif for frame(s) {missing}; they are left empty "
            f"and later frames keep their own numbers.",
            stacklevel=3,
        )
    return [f for _, f in numbered], indices


def from_ctc_to_geff(
    ctc_path: Path,
    geff_path: Path,
    segmentation_store: StoreLike | None = None,
    axes: list[Axis] | None = None,
    tczyx: bool = False,
    overwrite: bool = False,
    zarr_format: Literal[2, 3] = 2,
) -> None:
    """
    Convert a CTC file to a GEFF file.
    Adapted from geff but modified to save with zarr extension, use "time" as frame key,
    and track_id as the track node property.

    The exported segmentation is labeled by **graph node id**, matching
    ``pred_seg.zarr`` from ``run_tracking.py``. That is the invariant funtracks
    relies on throughout (``Tracks.get_pixels`` resolves a node's pixels with
    ``segmentation[time] == node``), so ground truth and predictions load and
    remap through exactly the same path. The CTC tracklet id is kept separately
    as the ``track_id`` node property, and ``label`` mirrors the node id so
    ``related_objects`` has a property to point at.

    Args:
        ctc_path: The path to the CTC file.
        geff_path: The path to the GEFF file.
        segmentation_store: The path or store to save the segmentation to.
                            If not provided, it won't be exported.
        axes: The axes for the GEFF file. If not provided, it will be inferred from
              the data (assuming "time" is the first axis and "y", "x" are the
              spatial axes).
        tczyx: Expand data to make it (T, C, Z, Y, X), otherwise it's
               (T,) + Frame shape.
        overwrite: Whether to overwrite the GEFF file if it already exists.
        zarr_format (Literal[2, 3]): The zarr specification to use when writing the
            zarr. Defaults to 2.
    """
    ctc_path = Path(ctc_path)
    geff_path = Path(geff_path).with_suffix(".zarr")

    if not ctc_path.exists():
        raise FileNotFoundError(f"CTC file {ctc_path} does not exist")

    for tracks_file in ["man_track.txt", "res_track.txt"]:
        tracks_file_path = ctc_path / tracks_file
        if tracks_file_path.exists():
            break
    else:
        raise FileNotFoundError(
            f"Tracks file {ctc_path}/man_track.txt or {ctc_path}/res_track.txt "
            "does not exist"
        )

    if geff_path.exists() and not overwrite:
        raise FileExistsError(f"GEFF file {geff_path} already exists")

    if geff_path.exists() and overwrite:
        shutil.rmtree(geff_path)

    tracks: dict[int, list[int]] = {}

    edges = []
    node_props: dict[str, list[int | float]] = {
        "id": [],
        "label": [],
        "track_id": [],
        "time": [],
        "x": [],
        "y": [],
    }

    segm_array = None
    node_id = 1

    sorted_files, frame_indices = _frames_from_file_names(ctc_path)
    n_frames = frame_indices[-1] + 1
    n_1_padding: tuple[int, ...] = ()
    expand_dims: tuple[None, ...] | slice = slice(None)
    frame_ndim = None

    for t, filepath in zip(frame_indices, sorted_files, strict=True):
        frame = tifffile.imread(filepath)

        # A 3D frame needs somewhere to put its z centroids. This is keyed off
        # the frame's rank alone: it used to sit inside the segmentation-store
        # branch below, so converting 3D markers without exporting a
        # segmentation raised a KeyError from the centroid loop.
        if frame_ndim is None:
            frame_ndim = frame.ndim
            if frame_ndim == 3:
                node_props["z"] = []

        if segmentation_store is not None and segm_array is None:
            # created in first iteration
            if tczyx:
                n_1_padding = (1,) * (
                    5 - frame.ndim - 1
                )  # forcing data to be (T, C, Z, Y, X)
                expand_dims = (np.newaxis,) * len(n_1_padding)

            # Warning is triggered when the zarr_format argument is ignored by zarr 2
            with warnings.catch_warnings():
                warnings.filterwarnings(
                    "ignore",
                    message=r".*ignoring keyword argument.*zarr_format.*",
                    category=UserWarning,
                )
                segm_array = zarr.open_array(
                    segmentation_store,
                    shape=(n_frames, *n_1_padding, *frame.shape),
                    chunks=seg_chunks((*n_1_padding, *frame.shape)),
                    dtype=SEG_DTYPE,
                    mode="w" if overwrite else "w-",
                    zarr_format=zarr_format,
                )

        # Maps this frame's CTC tracklet ids onto the node ids assigned below.
        # Entries left at 0 stay background.
        frame_lut = (
            np.zeros(int(frame.max()) + 1, dtype=SEG_DTYPE)
            if segm_array is not None
            else None
        )

        for obj in regionprops(frame):
            tracklet_id = obj.label  # Real seg_ids and tracklet_ids from man_track.txt
            node_props["id"].append(node_id)
            node_props["label"].append(node_id)
            node_props["track_id"].append(tracklet_id)
            node_props["time"].append(t)
            # using y,x for 2d and z,y,x for 3d
            for c, v in zip(("x", "y", "z"), obj.centroid[::-1], strict=False):
                node_props[c].append(v)

            if tracklet_id not in tracks:
                tracks[tracklet_id] = []

            tracks[tracklet_id].append(node_id)
            if frame_lut is not None:
                frame_lut[tracklet_id] = node_id
            node_id += 1

        if segm_array is not None:
            segm_array[t] = frame_lut[frame][expand_dims]

    if len(node_props["id"]) == 0:
        raise ValueError(f"No nodes found in the CTC directory {ctc_path}")

    # CTC ground truth is sometimes invalid (e.g. MDA231 02_cells has a
    # man_track.txt row that begins after it ends). Converting such a GT must
    # still work, so everything below warns about what looks wrong and carries
    # on with the same behavior as for a valid GT.
    node_time = node_props["time"]  # indexed by node_id - 1

    for track_id, _node_ids in tracks.items():
        # connect simple-paths of each track
        for i in range(len(_node_ids) - 1):
            gap = node_time[_node_ids[i + 1] - 1] - node_time[_node_ids[i] - 1]
            if gap != 1:
                warnings.warn(
                    f"{ctc_path}: track {track_id} has no object in "
                    f"{gap - 1} frame(s) between frames "
                    f"{node_time[_node_ids[i] - 1]} and "
                    f"{node_time[_node_ids[i + 1] - 1]}; its nodes are linked "
                    f"by a skip edge.",
                    stacklevel=2,
                )
            # forward in time (parent -> child)
            edges.append((_node_ids[i], _node_ids[i + 1]))

    tracks_table = np.loadtxt(tracks_file_path, dtype=int, ndmin=2)

    # man_track.txt rows are: track id, first frame, last frame, parent id.
    for track_id, begin, end, _ in tracks_table:
        if track_id not in tracks:
            warnings.warn(
                f"{tracks_file_path}: track {track_id} (frames {begin}-{end}) "
                f"has no pixels in any tif, so it is not in the converted GT.",
                stacklevel=2,
            )
            continue
        seen = (node_time[tracks[track_id][0] - 1], node_time[tracks[track_id][-1] - 1])
        if begin > end or (begin, end) != seen:
            warnings.warn(
                f"{tracks_file_path}: track {track_id} is listed as frames "
                f"{begin}-{end}, but its pixels span frames {seen[0]}-{seen[1]}.",
                stacklevel=2,
            )

    # removing orphan tracklets
    tracks_table = tracks_table[tracks_table[:, -1] > 0]

    for row in tracks_table:
        child_track_id = row[0]
        parent_track_id = row[-1]
        if child_track_id not in tracks or parent_track_id not in tracks:
            warnings.warn(
                f"{tracks_file_path}: skipping the parent link of track "
                f"{child_track_id} to track {parent_track_id}, because "
                f"{'the child' if child_track_id not in tracks else 'the parent'}"
                f" has no pixels in any tif.",
                stacklevel=2,
            )
            continue
        child_node_id = tracks[child_track_id][0]
        parent_node_id = tracks[parent_track_id][-1]
        if node_time[parent_node_id - 1] >= node_time[child_node_id - 1]:
            warnings.warn(
                f"{tracks_file_path}: track {parent_track_id} (last frame "
                f"{node_time[parent_node_id - 1]}) is the parent of track "
                f"{child_track_id} (first frame {node_time[child_node_id - 1]}), "
                f"which is not later in time.",
                stacklevel=2,
            )
        # forward in time (parent -> child)
        edges.append((parent_node_id, child_node_id))

    if len(edges) == 0:
        warnings.warn(
            f"{ctc_path}: the converted GT has no edges. A CTC ground truth "
            f"always links its objects over time, so double check that this is "
            f"the right folder (the TRA ground truth, with its man_track.txt) "
            f"and that its tifs are labeled by track id.",
            stacklevel=2,
        )

    if axes is None:
        axis_names = [
            Axis(name="time", type="time"),
            Axis(name="y", type="space"),
            Axis(name="x", type="space"),
        ]
        scale = {"time": 1.0, "y": 1.0, "x": 1.0}
        if "z" in node_props:
            axis_names.insert(1, Axis(name="z", type="space"))
            scale["z"] = 1.0
    else:
        axis_names = axes
        # An axis without a scale is in voxel units, i.e. scale 1.0. Say so
        # explicitly rather than leaving it out of the dict, which would
        # silently store it unscaled next to axes that are in world units.
        scale = {a.name: (a.scale if a.scale is not None else 1.0) for a in axes}
        written = {c for c in ("z", "y", "x") if c in node_props}
        declared = {a.name for a in axes if a.type == "space"}
        if declared != written:
            raise ValueError(
                f"The spatial axes {sorted(declared)} do not match the "
                f"coordinates of the {frame_ndim}D frames in {ctc_path}, which "
                f"are {sorted(written)}. The geff would declare axes with no "
                f"matching node property."
            )

    for coord in ("x", "y", "z"):
        if coord in node_props and coord in scale:
            node_props[coord] = [v * scale[coord] for v in node_props[coord]]

    node_ids = np.asarray(node_props.pop("id"), dtype="uint")

    rel_objs = None
    if segmentation_store is not None:
        # Record related object metadata for segmentation
        seg_path = None
        if isinstance(segmentation_store, (Path, str)):
            seg_path = segmentation_store
        else:
            try:
                if zarr.__version__.startswith("2"):
                    seg_path = segmentation_store.path  # type: ignore
                else:
                    seg_path = segmentation_store.root  # type: ignore
            except AttributeError:
                warnings.warn(
                    "Cannot determine path to segmentation_store for related "
                    "objects metadata",
                    stacklevel=2,
                )

        if seg_path is not None:
            rel_path = os.path.relpath(seg_path, geff_path)
            rel_objs = [RelatedObject(type="labels", path=rel_path, node_prop="label")]
    write_arrays(
        geff_store=geff_path,
        node_ids=node_ids,
        node_props={
            name: {"values": np.asarray(values), "missing": None}
            for name, values in node_props.items()
        },
        edge_ids=np.asarray(edges, dtype=node_ids.dtype).reshape(-1, 2),
        edge_props={},
        metadata=GeffMetadata(
            geff_version=geff.__version__,
            axes=axis_names,
            directed=True,
            node_props_metadata={},
            edge_props_metadata={},
            track_node_props={"tracklet": "track_id"},
            related_objects=rel_objs,
        ),
        zarr_format=zarr_format,
    )
