"""The candidate-graph -> ILP contract that pins MHAT to its motile version.

The repo subclasses four motile extension points that are not documented API:

  - DivisionCost            relies on motile scanning __dict__ for Weight instances
  - EdgePairs               relies on Variable.__getitem__ returning an ilpy.Variable,
                            so that `pair * 2 + a * -1 + b * -1 <= 0` builds an
                            ilpy.Expression rather than a Python bool
  - CurvatureCost           an edge-pair cost keyed on the custom EdgePairs variable
  - LeavesScaledNodeSelection  overrides apply() while reusing NodeSelection.__init__

A single solve exercises all four. If a motile upgrade silently broke one of
them, the ILP would keep running and quietly return a plausible wrong answer --
an empty solution, or one that selects a merged parent together with its
children. The assertions below are what turns that into a failure. Loud
breakages (missing attributes, shape errors) are deliberately not tested; see
tests/TESTING_POLICY.md.

The graph construction mirrors scripts/04_tracking/run_tracking.py.
"""

from __future__ import annotations

import motile
import networkx as nx
import numpy as np

from mhat.tracking import create_multihypo_graph, utils
from mhat.tracking.solve_with_motile import add_costs, solve_with_motile


def build_candidate_graph(fragments, raw, merge_history, config, scale):
    """Mirror of run_tracking.py's graph construction, minus all the IO."""
    max_node_id = int(np.max(fragments))

    merge_history = create_multihypo_graph.normalize_costs(merge_history)
    merge_history = create_multihypo_graph.renumber_merge_history(
        merge_history, max_node_id
    )

    all_cand_graph = None
    all_exclusion_sets: list = []
    for timepoint in range(fragments.shape[0]):
        cand_graph, exclusion_sets = create_multihypo_graph.nodes_from_fragments(
            fragments[timepoint],
            merge_history[merge_history[:, 4] == timepoint],
            min_cost=config["min_merge_cost"],
            max_cost=config["max_merge_cost"],
            raw_img=raw[timepoint],
            size_threshold=config["size_threshold"],
            timepoint=timepoint,
            scale=scale,
        )
        if all_cand_graph is None:
            all_cand_graph = cand_graph
            all_exclusion_sets = exclusion_sets
        else:
            all_cand_graph = nx.compose(all_cand_graph, cand_graph)
            all_exclusion_sets.extend(exclusion_sets)

    utils.add_cand_edges(
        all_cand_graph,
        config["max_edge_distance"],
        max_children=config["max_children"],
    )
    all_cand_graph = utils.add_hyperedges(
        all_cand_graph,
        divisions=config["divisions"],
    )

    utils.add_appear_ignore_attr(all_cand_graph)
    utils.add_disappear_ignore_attr(all_cand_graph, fragments.shape[0])

    track_graph = motile.TrackGraph(all_cand_graph, frame_attribute="time")
    utils.add_drift_dist_attr(track_graph, drift=0)
    utils.add_area_diff_attr(track_graph)
    utils.add_intensity_diff_attr(track_graph)
    utils.add_division_attr(track_graph)

    return track_graph, all_exclusion_sets


def test_solve_produces_valid_tracks(
    synthetic_fragments, synthetic_raw, synthetic_merge_history, tracking_config, scale
):
    """The full solve: non-empty, respects exclusions, links across time.

    This is the assertion that actually exercises DivisionCost, EdgePairs,
    CurvatureCost and LeavesScaledNodeSelection together.
    """
    track_graph, exclusion_sets = build_candidate_graph(
        synthetic_fragments,
        synthetic_raw,
        synthetic_merge_history,
        tracking_config,
        scale,
    )

    # Preconditions that keep the assertions below from being vacuous: without
    # parent/child conflicts ExclusiveNodes has nothing to constrain, and
    # without division hyperedges EdgePairs and CurvatureCost are never built.
    # motile.TrackGraph absorbs the hypernodes add_hyperedges puts in the nx
    # graph and re-expresses them as ((u,), (v1, v2)) edge tuples.
    assert any(len(s) > 1 for s in exclusion_sets), (
        "expected merge hypotheses to create exclusion sets"
    )
    assert any(track_graph.is_hyperedge(e) for e in track_graph.edges), (
        "expected division hyperedges to be added"
    )

    solution = solve_with_motile(tracking_config, track_graph, exclusion_sets)

    assert solution.number_of_nodes() > 0, (
        "empty solution — the ILP found 'select nothing' optimal, which means the "
        "node costs are no longer being applied"
    )
    assert solution.number_of_edges() > 0, "solution has no links between frames"

    # The exclusion constraint must actually hold: a merged parent and either of
    # its children can never both be selected.
    selected = set(solution.nodes)
    for exclusion_set in exclusion_sets:
        both = selected.intersection(exclusion_set)
        assert len(both) <= 1, (
            f"ExclusiveNodes violated: {sorted(both)} all selected from {exclusion_set}"
        )

    # Every selected edge must move forward exactly one frame.
    for u, v in solution.edges:
        t_u = solution.nodes[u]["time"]
        t_v = solution.nodes[v]["time"]
        assert t_v == t_u + 1, f"edge {u}->{v} spans {t_u}->{t_v}, not one frame"

    # Tracking is only meaningful if the solution spans more than one timepoint.
    times = {d["time"] for _, d in solution.nodes(data=True)}
    assert len(times) > 1, f"solution confined to a single frame: {times}"


def test_candidate_edges_never_span_an_empty_frame():
    """Frames with nodes at t = 0, 1, 4, 5 (2 and 3 empty): edges 0->1 and 4->5
    only. A stale "previous" frame used to link frame 1 across the gap to 5 and
    leave frame 4 with no outgoing edge."""
    graph = nx.DiGraph()
    for node, t in {10: 0, 11: 1, 14: 4, 15: 5}.items():
        graph.add_node(node, time=t, centroid=(0.0, 0.0))

    utils.add_cand_edges(graph, max_edge_distance=5.0, max_children=1)

    assert set(graph.edges) == {(10, 11), (14, 15)}


def test_a_cost_is_skipped_only_when_weight_and_constant_are_both_zero():
    """A zero weight with a nonzero constant is a flat per-edge offset, not an
    unused cost. Dropping it silently changes the ILP, and `base_edge_constant`
    must stay active when every feature cost is off."""

    class RecordingSolver:
        def __init__(self):
            self.names = []

        def add_cost(self, cost, name=None):
            self.names.append(name)

    config = {
        "drift_weight": 0.0,
        "drift_constant": 0.0,
        "area_weight": 0.0,
        "area_constant": -1000.0,
        "intensity_weight": 0.0,
        "intensity_constant": 0.0,
        "curvature_weight": 0.0,
        "curvature_constant": 0.0,
        "cohesion_weight": 0.0,
        "cohesion_constant": 0.0,
        "adhesion_weight": 0.0,
        "adhesion_constant": 0.0,
        "base_edge_constant": -2000.0,
        "appear_constant": 1.0,
        "disappear_constant": 1.0,
    }
    solver = RecordingSolver()
    add_costs(solver, config)

    assert solver.names == ["base_edge", "area", None, None]


def test_merge_costs_without_spread_are_not_nan():
    """One merge (or all-equal costs) used to normalize to NaN, so every
    `cost >= min_cost` test failed and the merge silently stopped being a
    candidate."""
    one = np.array([[1, 2, 3, 0.4, 0]], dtype=float)
    assert create_multihypo_graph.normalize_costs(one)[0, 3] == 0.0


def test_the_most_expensive_merge_is_a_candidate_at_max_cost_one():
    """Normalized costs span exactly [0, 1]; a strict `cost < max_cost` dropped
    the top merge of the movie at the default max_merge_cost = 1.0."""
    fragments = np.zeros((8, 8), dtype=np.uint64)
    fragments[1:4, 1:4] = 1
    fragments[1:4, 4:7] = 2
    merge_history = np.array(
        [[1, 2, 3, 0.0, 0], [3, 4, 5, 1.0, 0]], dtype=float
    )
    fragments[5:8, 1:4] = 4  # merged with 3 by the cost-1.0 row

    graph, _ = create_multihypo_graph.nodes_from_fragments(
        fragments,
        merge_history,
        min_cost=0.0,
        max_cost=1.0,
        raw_img=np.ones(fragments.shape, dtype=np.float32),
        size_threshold=0,
        timepoint=0,
        scale=[1.0, 1.0, 1.0],
    )

    assert 5 in graph.nodes


def test_leaves_below_size_threshold_do_not_count_towards_num_leaves():
    """A leaf under size_threshold is never a candidate, so the ILP cannot pick
    it instead of the merged node. Counting it made the merged node's
    cohesion/adhesion cost larger than any selectable combination of leaves."""
    fragments = np.zeros((10, 10), dtype=np.uint64)
    fragments[1:4, 1:4] = 1  # 9 px
    fragments[1:4, 4:7] = 2  # 9 px
    fragments[7, 1:3] = 3  # 2 px, below the threshold
    merge_history = np.array(
        [[1, 2, 4, 0.2, 0], [4, 3, 5, 0.6, 0]], dtype=float
    )

    graph, _ = create_multihypo_graph.nodes_from_fragments(
        fragments,
        merge_history,
        min_cost=0.0,
        max_cost=1.0,
        raw_img=np.ones(fragments.shape, dtype=np.float32),
        size_threshold=5,
        timepoint=0,
        scale=[1.0, 1.0, 1.0],
    )

    assert 3 not in graph.nodes
    assert graph.nodes[4]["num_leaves"] == 2
    assert graph.nodes[5]["num_leaves"] == 2  # not 3
