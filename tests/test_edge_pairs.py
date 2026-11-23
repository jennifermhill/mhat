"""Curvature is charged on division hyperedges, over the same pairs the stats see.

CLAUDE.md: "Curvature on a division uses the mean of the daughters". The ILP's
edge pairs (EdgePairs) and the population behind the cost-statistics table and
the z-scoring (collect_cost_features) must be the same set. If EdgePairs drops
the hyperedge pairs, a division pays no curvature while its simple-edge
alternative does, which biases divisions without any message, and the reported
curvature stats describe pairs the ILP never sees. (audit TRK-1: a "simple
edges only" filter did exactly that on experiments.)
"""

from types import SimpleNamespace

import motile
import networkx as nx
import numpy as np

from mhat.tracking.edge_pairs import CurvatureCost, EdgePairs
from mhat.tracking.utils import collect_cost_features


def division_graph():
    """0(t0) -> 1(t1) -> {2, 3}(t2) -> {4, 5}(t3), plus the division hyperedge.

    Built the way run_tracking builds it: an nx graph whose division is a
    hypernode (no ``time``), converted by ``motile.TrackGraph``. Not with
    ``TrackGraph.add_edge``: in motile 0.3.0 that files a hyperedge under the
    last daughter's ``next_edges`` instead of the parent's.
    """
    positions = {
        0: (0, 0.0, 0.0),
        1: (1, 1.0, 0.0),
        2: (2, 2.0, 1.0),
        3: (2, 2.0, -1.0),
        4: (3, 3.0, 2.0),
        5: (3, 3.0, -2.0),
    }
    nx_graph = nx.DiGraph()
    for node, (t, x, y) in positions.items():
        nx_graph.add_node(node, time=t, centroid=np.array([x, y]))
    nx_graph.add_edges_from([(0, 1), (1, 2), (1, 3), (2, 4), (3, 5)])
    nx_graph.add_edges_from([(1, "div"), ("div", 2), ("div", 3)])
    return motile.TrackGraph(nx_graph, frame_attribute="time")


def test_edge_pairs_include_division_hyperedges_and_match_cost_stats():
    graph = division_graph()
    pairs = EdgePairs.instantiate(SimpleNamespace(graph=graph))

    hyper = next(e for e in graph.edges if graph.is_hyperedge(e))
    # At 1: 0->1 with 1->2, 1->3 and the hyperedge. At each daughter d: 1->d
    # and the hyperedge, each with d's out-edge. Node ids are ints, as in
    # run_tracking.
    expected = {
        ((0, 1), (1, 2)),
        ((0, 1), (1, 3)),
        ((0, 1), hyper),
        ((1, 2), (2, 4)),
        (hyper, (2, 4)),
        ((1, 3), (3, 5)),
        (hyper, (3, 5)),
    }
    assert set(pairs) == expected
    assert len(pairs) == len(expected)

    cost = CurvatureCost(position_attribute="centroid")
    ilp_values = sorted(
        np.linalg.norm(
            cost.get_edge_offset(graph, out_edge) - cost.get_edge_offset(graph, in_edge)
        )
        for in_edge, out_edge in pairs
    )
    values, _ = collect_cost_features(graph)
    np.testing.assert_allclose(ilp_values, sorted(values["curvature"]))
