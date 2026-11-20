import csv
import warnings
from pathlib import Path
from typing import Any

import networkx as nx
import numpy as np
import skimage

from .utils import nodes_from_segmentation, set_position_attrs


def load_merge_history(merge_path: Path) -> np.ndarray:
    """Load the merge history from a csv

    Args:
        merge_path (Path): Path to csv containing the merge history

    Returns:
        np.ndarray: The merge history as a nparray with shape (4, N) where
            N is the number of merges. The columns are a, b, c, cost.
    """
    merge_history = []
    with open(merge_path) as f:
        reader = csv.DictReader(f)
        for row in reader:
            a = int(row["a"])
            b = int(row["b"])
            c = int(row["c"])
            # Support both "cost" (new) and "score" (old) column names
            cost = float(row.get("cost", row.get("score", 0.0)))
            timepoint = int(row["timepoint"])
            merge_history.append([a, b, c, cost, timepoint])

    if len(merge_history) == 0:
        # np.array([]) is 1-D, and every consumer indexes column-wise
        # (merge_history[:, 4] == timepoint). A segmentation run with no
        # agglomeration at all writes a header-only csv, so keep the second
        # axis rather than making each caller special-case the shape.
        merge_history = np.empty((0, 5))
    else:
        merge_history = np.array(merge_history)
    return merge_history


def normalize_costs(merge_history: np.ndarray) -> np.ndarray:
    """Normalize the costs in the merge history to be between 0 and 1.

    The range is that of the merges in the history given, so what a normalized
    cost (and ``min_cost`` / ``max_cost`` on it) means depends on how many
    merges the segmentation recorded (its ``merge_threshold``) and on how many
    frames are included. This is intended: ``merge_threshold`` and
    ``max_merge_cost`` are two handles on the upper limit of merging.

    Args:
        merge_history (np.ndarray): The merge history array with shape (4, N)
            where N is the number of merges. The columns are a, b, c, cost.

    Returns:
        np.ndarray: The merge history with normalized costs.
    """
    if len(merge_history) == 0:
        # Nothing to normalize; np.min would raise on the empty slice.
        return merge_history
    costs = merge_history[:, 3]
    min_cost = np.min(costs)
    max_cost = np.max(costs)
    if max_cost == min_cost:
        # A single merge, or merges that all cost the same: (c - min) / 0 would
        # give NaN, and every `cost >= min_cost` test would then be False, so
        # every merge would silently stop being a candidate. With no spread
        # there is nothing to rank, so call them all the cheapest.
        if len(costs) > 1:
            warnings.warn(
                f"All {len(costs)} merge costs are equal ({min_cost}); "
                "normalized costs are set to 0.",
                stacklevel=2,
            )
        merge_history[:, 3] = 0.0
        return merge_history
    normalized_costs = (costs - min_cost) / (max_cost - min_cost)
    merge_history[:, 3] = normalized_costs

    return merge_history


def renumber_merge_history(merge_history: np.ndarray, max_node_id: int) -> np.ndarray:
    """Renumber the merge history to produce a new id from each merge,
    instead of reusing ids.

    Args:
        merge_history (np.ndarray): The merge history array with shape (4, N)
            where N is the number of merges. The columns are a, b, c, cost.
        max_node_id (int): The maximum node id from the fragments used to
            generate the merge_history. This is not necessarily the max
            of the first three columns if there is an un-merged fragment with
            high ID.

    Returns:
        np.ndarray: The merge history, but updated so that each merge produces
            a unique ID that is greater than max_node_id
    """
    # renumber all the merges to be new ids
    for idx in range(merge_history.shape[0]):
        max_node_id += 1
        row = merge_history[idx]
        c = row[2]
        merge_history[idx][2] = max_node_id
        # replace all instances of c after this row and later with new node id
        if idx < merge_history.shape[0]:
            merge_history[idx + 1 :, :3][merge_history[idx + 1 :, :3] == c] = (
                max_node_id
            )

    return merge_history


def compute_conflicts(
    conflict_sets: dict[int, list[list[int]]], a: int, b: int, c: int
):
    """Keep track of which segmentations conflict with each other through
    the merge history.

    Args:
        conflict_sets (dict[int, list[list[int]]]): a map from
            parent node (largest node in the merge history) to conflict sets
            with that node
        a (int): One child id of the merge
        b (int): Another child id of the merge
        c (int): The resulting "parent" node id of a merge

    Returns:
        dict[int, list[list[int]]]: The updated conflict sets dictionary
    """
    conflicts: list[list[Any]] = []
    for child in [a, b]:
        if child in conflict_sets:
            # child is already a result of a merge
            for cs in conflict_sets[child]:
                # parent node is also conflicting with all children of child
                cs.append(c)
                conflicts.append(cs)
            # remove the child from the parent -> conflicts mapping
            del conflict_sets[child]
        else:
            # child is not a result of a merge
            conflicts.append([child, c])

    if len(conflicts) > 0:
        conflict_sets[c] = conflicts

    return conflict_sets


def _union_slice(s1, s2):
    """Smallest bounding box containing both inputs (either may be None)."""
    if s1 is None or s2 is None:
        return s1 if s2 is None else s2
    return tuple(
        slice(min(a.start, b.start), max(a.stop, b.stop)) for a, b in zip(s1, s2)
    )


def nodes_from_fragments(
    fragments: np.ndarray,
    merge_history: np.ndarray,
    min_cost: float = 0.0,
    max_cost: float = 0.5,
    raw_img: np.ndarray | None = None,
    flow_2d: np.ndarray | None = None,
    flow_3d: np.ndarray | None = None,
    confidence_3d: np.ndarray | None = None,
    z_flow_min_confidence: float | None = None,
    z_flow_min_pass_pixels: int = 10,
    size_threshold: int | None = None,
    timepoint: int | None = None,
    scale: list[float] | None = None,
) -> tuple[nx.DiGraph, list[tuple]]:
    """Compute the nodes of a candidate graph from a set of fragments and a
    merge history.
    Also defines two scores on each node:
        "cohesion": 1 - LC, where LC is the normalized cost of the last merge
            used to create this node. Low previous merge cost → high cohesion.
            Fragments (no merge) get cohesion = 1. (Higher is more favorable)
        "adhesion": NC, where NC is the normalized cost of the next merge with
            this node as a child. High next merge cost → high adhesion.
            Top-level merges (no next merge) get adhesion = 1. (Higher is more
            favorable)
    Also calculates average flow in segment for each node if flow is provided.
        If both 2D and 3D flow are provided, uses 2D flow for XY motion and
        3D flow for Z motion.

    Args:
        fragments (np.ndarray): An array of fragment labels to use to generate
            candidate detections.
        merge_history (np.ndarray): The merge history array with shape (4, N)
            where N is the number of merges. The columns are a, b, c, cost.
            It must already be renumbered so all cs are unique, and must also
            be sorted from lowest to highest cost. The cost window
            (min_cost, max_cost) assumes a merge's cost is never lower than
            the costs of the merges below it in the tree, so that the rows
            outside the window form a prefix and a suffix of the history.
            Mean-affinity scoring guarantees this. Non-monotone scoring (e.g.
            size-based) breaks it: a kept node can then have a child outside
            the window, and its exclusion sets miss that child's descendants,
            letting overlapping nodes be selected together.
        min_cost (float, optional): Excludes candidates that are merged with a
            cost lower than min_cost from the graph. Defaults to 0.0.
        max_cost (float, optional): Exclude candidates that are merged with a
            cost higher than max_cost from the graph (inclusive). The cost is
            normalized over the stored merge history (see ``normalize_costs``),
            so this is relative to that range by design. Defaults to 0.5.
        flow_2d (np.ndarray, optional): 2D optical flow array for the timepoint
            of the fragments. Defaults to None.
        flow_3d (np.ndarray, optional): 3D optical flow array for the timepoint
            of the fragments. Defaults to None.
        size_threshold (int, optional): Exclude candidates with area less than
            size_threshold pixels from the graph. Leaves excluded this way are
            also left out of each merged node's ``num_leaves`` (never below 1).
            Defaults to None.
        timepoint (int, optional): The timepoint these fragments come from.
            Normally read from the merge history, which carries it on every
            row; required only when this frame has no merges at all (see the
            note in the body).
        scale (list[float], optional): The scaling factors for the time axis
            and each spatial axis of the fragments array, so it is one longer
            than the frame's rank. Defaults to unit scale.

    Returns:
        tuple[nx.DiGraph, list[tuple, ...]]: returns a networkx graph with all
        the nodes added, and a list of exclusion sets for nodes in the graph
        (nodes that cannot be selected together).
    """
    if scale is None:
        scale = [1.0] * (fragments.ndim + 1)

    # create a dictionary from node_ids to last merge costs used to create the node
    last_costs = {}
    # create a dictionary from node_ids to next merge costs used to merge the node
    next_costs = {}
    # create a dictionary from node_ids to the number of leaf fragments merged
    leaf_counts = {}

    fragments = fragments.copy()
    props = skimage.measure.regionprops(fragments)
    # Bounding box of every live label, so a merge only ever touches the
    # sub-volume that can contain the labels involved.
    bboxes = {int(rp.label): rp.slice for rp in props}
    # A leaf below size_threshold never enters the graph, so the ILP can never
    # pick it as an alternative to the merged node above it. It must not count
    # towards num_leaves, or the merged node would cost more than every
    # combination of leaves that can actually be selected in its place.
    leaf_is_candidate = {
        int(rp.label): not (size_threshold and rp.area < size_threshold) for rp in props
    }

    graph: nx.DiGraph | None = None
    conflict_sets = {}

    for merge in merge_history:
        a, b, c, cost, tp = merge
        a = int(a)
        b = int(b)
        c = int(c)

        if cost >= min_cost and graph is None:
            # get the initial fragments we want to populate the cand graph with
            graph = nodes_from_segmentation(
                fragments,
                raw_img=raw_img,
                flow_3d=flow_3d,
                flow_2d=flow_2d,
                confidence_3d=confidence_3d,
                z_flow_min_confidence=z_flow_min_confidence,
                z_flow_min_pass_pixels=z_flow_min_pass_pixels,
                size_threshold=size_threshold,
                tp=tp,
                scale=scale,
            )

        # merge the fragments and add to history. Only the union of the two
        # children's boxes can hold either label, so this stays local.
        sl = _union_slice(bboxes.pop(a, None), bboxes.pop(b, None))
        if sl is not None:
            sub = fragments[sl]
            sub[(sub == a) | (sub == b)] = c
            bboxes[c] = sl
        last_costs[c] = cost
        next_costs[a] = cost
        next_costs[b] = cost
        leaf_counts[c] = leaf_counts.get(
            a, int(leaf_is_candidate.get(a, True))
        ) + leaf_counts.get(b, int(leaf_is_candidate.get(b, True)))

        if min_cost <= cost <= max_cost:
            # add the new node to the graph, measuring it in its box only
            if sl is not None:
                sub = fragments[sl]
                node_graph = nodes_from_segmentation(
                    np.where(sub == c, sub, 0),
                    raw_img=raw_img[sl] if raw_img is not None else None,
                    flow_3d=flow_3d[sl] if flow_3d is not None else None,
                    flow_2d=flow_2d[sl] if flow_2d is not None else None,
                    confidence_3d=(
                        confidence_3d[sl] if confidence_3d is not None else None
                    ),
                    z_flow_min_confidence=z_flow_min_confidence,
                    z_flow_min_pass_pixels=z_flow_min_pass_pixels,
                    size_threshold=size_threshold,
                    tp=tp,
                    scale=scale,
                )
                # shift the cropped centroid back into whole-frame coordinates
                for _, data in node_graph.nodes(data=True):
                    set_position_attrs(
                        data,
                        [
                            p + s.start * sc
                            for p, s, sc in zip(
                                data["centroid"], sl, scale[1:], strict=True
                            )
                        ],
                    )
                graph.add_nodes_from(node_graph.nodes(data=True))

            # add conflicting segs to conflict sets
            conflict_sets = compute_conflicts(conflict_sets, a, b, c)

    if graph is None:
        # No merge in this frame reached min_cost, so the loop above never
        # seeded the graph and everything downstream would fail with
        # "'NoneType' object has no attribute 'nodes'". That is not an error
        # case. It covers both of the ways a frame can arrive without merge
        # hypotheses:
        #   - the segmentation was run with agglomeration skipped entirely, so
        #     the merge history is empty for every frame;
        #   - waterz emitted no merges for this frame because its objects do
        #     not touch, which is routine for a segmenter that returns separate
        #     masks (cellpose produces none on 30 of the 48 Fluo-C2DL-MSC
        #     frames).
        # Either way the leaf fragments are still perfectly good candidates --
        # they simply have no merge hypotheses above them, and so no exclusion
        # sets either, and the cohesion/adhesion defaults below give them the
        # 1.0 that "never merged, never merged away" means.
        #
        # Seeded after the loop rather than before it so that any merges that
        # fell below min_cost have already been applied to `fragments`: those
        # are pre-merged by design, not candidates. With an empty history the
        # loop is a no-op, so this is the frame exactly as segmented.
        if timepoint is None:
            if len(merge_history) == 0:
                raise ValueError(
                    "This frame has no merges at all, so its timepoint cannot "
                    "be read off the merge history -- pass timepoint= "
                    "explicitly."
                )
            timepoint = int(tp)
        graph = nodes_from_segmentation(
            fragments,
            raw_img=raw_img,
            flow_3d=flow_3d,
            flow_2d=flow_2d,
            confidence_3d=confidence_3d,
            z_flow_min_confidence=z_flow_min_confidence,
            z_flow_min_pass_pixels=z_flow_min_pass_pixels,
            size_threshold=size_threshold,
            tp=timepoint,
            scale=scale,
        )

    for node in graph.nodes():
        cohesion = 1 - last_costs.get(node, 0.0)
        adhesion = next_costs.get(node, 1.0)
        graph.nodes[node]["cohesion"] = cohesion
        graph.nodes[node]["adhesion"] = adhesion
        # At least 1: a merged node whose leaves were all below size_threshold
        # has no candidate leaves to compare against, and a count of 0 would
        # make its cohesion/adhesion cost vanish.
        graph.nodes[node]["num_leaves"] = max(1, leaf_counts.get(node, 1))

    exclusion_sets = []

    # filter elements below size threshold out of conflict sets
    for conflicts in conflict_sets.values():
        for conflict_set in conflicts:
            conflict_set = [node for node in conflict_set if node in graph.nodes]
            if len(conflict_set) > 1:
                exclusion_sets.append(conflict_set)

    return graph, exclusion_sets
