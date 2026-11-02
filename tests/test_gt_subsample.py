"""Temporal subsampling of a GT graph.

A wrong rule here silently changes every 20 s / 30 s descriptor: linking across a track
break invents links, dropping a gap edge that lands on the kept frame loses one.
"""

import networkx as nx

from mhat.evaluation.gt_subsample import kept_frames, subsample_graph


def toy_graph():
    # A: 1-2-3-4-5 (t0..t4); B: 6-7, break, 8-9-10; C: 11 (t1) -> 12 (t3), a gap edge.
    g = nx.DiGraph()
    times = [0, 1, 2, 3, 4, 0, 1, 2, 3, 4, 1, 3]
    for n, t in zip(range(1, 13), times, strict=False):
        g.add_node(n, time=t, x=float(n))
    g.add_edges_from(
        [(1, 2), (2, 3), (3, 4), (4, 5), (6, 7), (8, 9), (9, 10), (11, 12)]
    )
    return g


def test_every_other_frame_from_offset_0():
    sub = subsample_graph(toy_graph(), kept_frames(5, 2, 0))
    assert sorted(sub.nodes) == [1, 3, 5, 6, 8, 10]
    assert {n: sub.nodes[n]["time"] for n in sub.nodes} == {
        1: 0,
        3: 1,
        5: 2,
        6: 0,
        8: 1,
        10: 2,
    }
    # B breaks between t1 and t2, so 6 (t0) gets no link to 8 (t2).
    assert sorted(sub.edges) == [(1, 3), (3, 5), (8, 10)]


def test_gap_edge_landing_on_the_next_kept_frame_becomes_a_link():
    sub = subsample_graph(toy_graph(), kept_frames(5, 2, 1))
    assert sorted(sub.nodes) == [2, 4, 7, 9, 11, 12]
    assert sorted(sub.edges) == [(2, 4), (11, 12)]


def test_full_rate_keeps_every_single_frame_edge():
    g = toy_graph()
    sub = subsample_graph(g, kept_frames(5, 1, 0))
    assert sorted(sub.edges) == sorted(e for e in g.edges if e != (11, 12))
