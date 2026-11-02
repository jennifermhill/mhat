"""Dataset descriptors (CTC Fig. 2 + Disp) on synthetic scenes, hand-computed answers.

These numbers go into a published table, and every way they go wrong is silent: an
off-by-one erosion, a voxel-vs-world mix-up in Spa or Disp, a wrong overlap direction in
Ove, a population-vs-sample std. The background mask is rebuilt here independently (a
voxel stays BG iff no object voxel lies within Euclidean distance 2 of it).
"""

import networkx as nx
import numpy as np
import pytest
from scipy import ndimage

from mhat.evaluation.dataset_descriptors import (
    background_mask,
    compute_descriptors,
    sphericity,
)

SCALE = np.array([2.0, 0.5, 0.5])
NAMES = ["z", "y", "x"]


def two_box_scene():
    """Box A (label 1) slides +1 voxel in x per frame, box B (label 2) stays put.

    A is 90/110 alternating along x for t < 2 and 110/130 after; B is 50; the background
    alternates 8/12 along x.
    """
    T, shape = 4, (5, 16, 24)
    seg = np.zeros((T, *shape), np.uint32)
    raw = np.zeros((T, 1, *shape), float)
    xs = np.arange(shape[2])
    graph = nx.DiGraph()
    for t in range(T):
        x0 = 2 + t
        seg[t, 1:3, 4:8, x0 : x0 + 4] = 1
        seg[t, 1:3, 4:8, 14:18] = 2
        raw[t, 0] = np.broadcast_to(np.where(xs % 2, 12.0, 8.0), shape)
        lo, hi = (90.0, 110.0) if t < 2 else (110.0, 130.0)
        a = seg[t] == 1
        raw[t, 0][a] = np.broadcast_to(np.where(xs % 2, hi, lo), shape)[a]
        raw[t, 0][seg[t] == 2] = 50.0
        for node, xc in ((10 + t, x0 + 1.5), (20 + t, 15.5)):
            graph.add_node(
                node, time=t, z=1.5 * SCALE[0], y=5.5 * SCALE[1], x=xc * SCALE[2]
            )
        if t:
            graph.add_edge(10 + t - 1, 10 + t)
            graph.add_edge(20 + t - 1, 20 + t)
    return raw, seg, graph


def expected_background(seg):
    union = (seg != 0).any(0)
    return ndimage.distance_transform_edt(~union) > 2


def test_background_mask_erodes_by_two_and_keeps_the_border():
    seg = np.zeros((1, 9, 9, 9), np.uint32)
    seg[0, 4, 4, 4] = 1
    bg = background_mask(seg)
    assert not bg[4, 4, 6] and bg[4, 4, 7]  # distance 2 removed, 3 kept
    assert not bg[4, 5, 5] and bg[4, 6, 6]  # sqrt(2) removed, sqrt(8) kept
    assert bg[0, 0, 0]  # the image border is not eroded
    np.testing.assert_array_equal(bg, expected_background(seg))


def test_two_box_scene_descriptors():
    raw, seg, graph = two_box_scene()
    r = compute_descriptors(raw, seg, graph, NAMES, SCALE, echo=lambda s: None)

    bg = expected_background(seg)
    bgv = raw[0, 0][bg]  # the background is the same in every frame
    m_bg, s_bg = bgv.mean(), bgv.std()
    means = {(t, 1): (100.0 if t < 2 else 120.0) for t in range(4)}
    means.update({(t, 2): 50.0 for t in range(4)})
    stds = {(t, lab): (10.0 if lab == 1 else 0.0) for t, lab in means}

    snr = [abs(m - m_bg) / s_bg for m in means.values()]
    cr = [m / m_bg for m in means.values()]
    heti = [stds[k] / abs(means[k] - m_bg) for k in means]
    hetb = []
    for t in range(4):
        sig = [means[(t, 1)] - m_bg, means[(t, 2)] - m_bg]
        hetb += [s / np.mean(np.abs(sig)) for s in sig]

    assert r["SNR"]["mean"] == pytest.approx(np.mean(snr))
    assert r["CR"]["mean"] == pytest.approx(np.mean(cr))
    assert r["Heti"]["mean"] == pytest.approx(np.mean(heti))
    assert r["Hetb"] == pytest.approx(np.std(hetb))
    assert r["Res"]["mean"] == 32
    assert r["Cha"] == pytest.approx((85.0 - 75.0) / 3)
    # Surface gap A-B is 9 - t voxels (voxel size ignored), the same for both boxes.
    assert r["Spa"]["mean"] == pytest.approx(np.mean([9, 8, 7, 6]))
    # A keeps 3 of its 4 x-columns each frame, B all of them.
    assert r["Ove"]["mean"] == pytest.approx((0.75 * 3 + 1.0 * 3) / 6)
    assert r["Ove"]["n"] == 6
    # A moves 0.5 um per frame (x scale); every object's largest cross-section is
    # 4 x 4 voxels of 0.25 um^2, so the diameter is sqrt(4 * 4 / pi).
    assert r["Disp"]["mean"] == pytest.approx(
        np.mean([0.5] * 3 + [0.0] * 3) / np.sqrt(16 / np.pi)
    )
    assert r["Mit"] == 0.0


def test_division_counts_for_mit_and_is_left_out_of_ove():
    raw, seg, graph = two_box_scene()
    graph.add_node(99, time=1, z=3.0, y=2.75, x=10.0)  # a second child of A's t=0 node
    graph.add_edge(10, 99)
    r = compute_descriptors(raw, seg, graph, NAMES, SCALE, echo=lambda s: None)
    assert r["Mit"] == pytest.approx(1 / 4)
    assert r["Ove_skipped_links"]["division"] == 2
    assert r["Ove"]["n"] == 5


def test_raw_and_seg_must_have_the_same_frames():
    raw, seg, graph = two_box_scene()
    with pytest.raises(ValueError, match="subsampled"):
        compute_descriptors(raw[::2], seg, graph, NAMES, SCALE, echo=lambda s: None)


def test_sphericity_of_a_sphere_and_a_cube():
    r = np.arange(-12, 13)
    zz, yy, xx = np.meshgrid(r, r, r, indexing="ij")
    sphere = zz**2 + yy**2 + xx**2 <= 10**2
    assert 0.88 < sphericity(sphere, (1.0, 1.0, 1.0)) <= 1.0
    # The same sphere sampled at 2 um in z stays a sphere once the voxel size applies.
    zz, yy, xx = np.meshgrid(np.arange(-6, 7) * 2.0, r * 1.0, r * 1.0, indexing="ij")
    assert 0.85 < sphericity(zz**2 + yy**2 + xx**2 <= 10**2, (2.0, 1.0, 1.0)) <= 1.0
    cube = np.ones((10, 10, 10), bool)  # exact 0.806; the mesh rounds the corners
    assert 0.79 < sphericity(cube, (1.0, 1.0, 1.0)) < 0.86
