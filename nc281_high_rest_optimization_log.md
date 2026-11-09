# NC281-high-resT Tracking Optimization Log

## Setup

**Dataset**: NC281-high-resT / `00_train_t10_green` (green channel of the two-color movie; red and the artificially merged
`00_train_t10` / `00_test_t10` follow once the split channels give GT). 60 frames at **10 s** (sparse-label: 30 s),
(20, 512, 512) voxels at 2.8 / 0.458 / 0.458 um (sparse-label: 25 slices, 2.1 / 0.65 / 0.65), uint16, not denoised.
Seg `baseline` (otsu, `spot_sigma = outline_sigma = 0.5`, merge threshold 1.0), flow `2026-10-23_14-41-59`
(same Farneback params as sparse-label `favgfix`). **No GT yet**, so no `evaluate_tracks.py`; runs are compared on
GT-free proxies (script `<D>/logs/compare_runs.py`, galleries from `<D>/logs/marginal_merges.py`).

**Proxies**: nodes/frame, tracks, mean/median track length, full-length (60-frame) tracks, tracks <= 3 frames,
mid-movie starts/ends, merged nodes selected (`num_leaves > 1`), `area_jump` (fraction of selected edges whose area
ratio exceeds 1.5), within-track area CV, and **`n_gt200`** (selected nodes > 200 voxels, ~2.5x a nucleus) as the
fused-two-nuclei proxy. A single nucleus is ~77 voxels (median selected area).

**Reference frame counts**: 72.6 fragments/frame, 56.9 merge-tree roots/frame (otsu mask components). 39 % of
fragments touch a neighbor (sparse-label: 13 %), so about 16 fragment pairs per frame are merge candidates.

**Baseline (`2026-10-23_15-34-05`, sparse-label `full_dw100_cw500` params; reproduced bit-identically as `b1_base_repro`)**:
68.0 nodes/frame, 287 tracks, mean length 14.2 (median 8), 12 full-length, 75 tracks <= 3 frames, 224 mid-movie
starts, 96 merged nodes (2 %), area_jump 0.304, n_gt200 20.

### Why the baseline fragments

Per selected node the ILP pays `num_leaves x (w x attr + c)`, so a k-fragment merged node and its k fragments pay
the same cohesion/adhesion cost per leaf unless the attributes differ. The edge reward does differ: every selected
edge earns about `100 x drift_dist - 2000` ~ -1850, so k fragments tracked separately earn k edges' reward against
the merged node's one. With adhesion at -100 / 50 a fragment pays only ~ +45 per leaf more than a top-level node,
so fragments win whenever each can find its own edge. The fix is a per-leaf fragment penalty of the order of the
edge reward: `adhesion_weight = -W`, `adhesion_constant = W` makes a top-level node pay 0 and a fragment pay
`W x (1 - next_merge_cost)`.

Flow: foreground mean |flow| is 2.49 px = 1.33 um/frame vs 4.15 px = 2.93 um/frame on sparse-label (ratio 0.45, i.e.
8.0 vs 5.9 um/min); background noise floor 0.42 vs 0.86 px. Warping frame t by the flow raises its NCC with frame
t+1 from 0.42 to 0.61 (sparse-label 0.31 -> 0.56). Flow residual on selected edges 1.45 um, of which z 0.68
(2.8 um slices; z jitter is uncorrectable by flow). Flow params left unchanged.

---

## Batch 1 (2026-10-23) — on this node (h05u08), Gurobi, ~27 s per run

### B1R1: adhesion -1000 / 1000  (`b1_adh1000`)
Hypothesis: "a per-leaf fragment penalty of ~1000 lets merged nodes beat fragment chains"
62.8 nodes/fr, 155 tracks, len 24.3 (med 16), full 25, <=3: 21, mid-starts 95, merged 444, area_jump 0.186, n_gt200 27
Verdict: supported — 4.6x more merged nodes, tracks halved; gallery of 12 added merges: all reunite one nucleus.

### B1R2: adhesion -1000 / 1000 + drift_constant -1000  (`b1_adh1000_dc1000`)
Hypothesis: "halving the per-edge reward removes the remaining incentive to track fragments separately"
58.6 nodes/fr, 139 tracks, len 25.3, merged 615, leaves>=3 86, area_jump 0.145, n_gt200 50
Verdict: over-shoots — lands on the merge-tree roots (56.9/frame); n_gt200 doubles; gallery: ~5/12 added merges fuse two nuclei.

### B1R3: appear = disappear = 500  (`b1_app500`)
Hypothesis: "cheap track ends (50) let fragments start/stop freely; 500 lengthens tracks"
66.7 nodes/fr, 206 tracks, len 19.4 (med 13), <=3: 38, mid-starts 143, merged 106
Verdict: supported for continuity, no effect on merging (orthogonal to adhesion).

### B1R4: adhesion -1000 / 1000 + appear = disappear = 500  (`b1_adh1000_app500`)  **<- recommended operating point**
61.4 nodes/fr, 117 tracks, len 31.5 (med 27), full 29, <=3: 8, mid-starts 57, merged 477, area_jump 0.181, n_gt200 27
Verdict: supported — both effects add; fused-object proxy unchanged vs B1R1.

### B1R5: size_threshold = 30  (`b1_size30`)
55.8 nodes/fr, 223 tracks, len 15.0, <=3: 54, merged 211, area_cv 0.290
Verdict: drops nodes without fixing continuity; not pursued (adhesion absorbs the small fragments instead).

## Batch 2 — around B1R4

| run | nodes/fr | tracks | len mean/med | full | <=3 | mid-starts | merged | area_jump | n_gt200 |
|---|---|---|---|---|---|---|---|---|---|
| `b2_combo` (+ drift_constant -1000) | 58.3 | 108 | 32.4 / 27 | 30 | 2 | 51 | 594 | 0.143 | **50** (over-merged) |
| `b2_coh1000` (cohesion -1000 / 1000) | 62.2 | 123 | 30.3 / 25 | 27 | 9 | 64 | 393 | 0.208 | 22 |
| `b2_app1000` (appear = disappear 1000) | 60.9 | 102 | 35.8 / 35 | 33 | 3 | 43 | 484 | 0.180 | 27 |
| `b2_dw200` (drift_weight 200) | 60.5 | 125 | 29.0 / 22 | 24 | 7 | 66 | 521 | 0.161 | 28 |
| `b2_adh2000` (adhesion -2000 / 2000) | 58.5 | 115 | 30.5 / 24 | 28 | 7 | 57 | 612 | 0.145 | **55** (over-merged) |
| `b2_med15` (max_edge_distance 15) | 61.4 | 118 | 31.2 / 26 | 29 | 8 | 58 | 479 | 0.179 | 27 |

- Cohesion as a brake doesn't work: fused-nuclei merges can have a *low* last-merge cost (one at 0.07), so stronger
  cohesion mostly blocks legitimate merges (477 -> 393).
- `max_edge_distance` 15 um changes almost nothing (15 of 3794 baseline edges exceeded 15 um; p99 raw displacement
  11 um). Safe to lower for the 10 s cadence, but inconsequential.
- `appear = disappear = 1000` lengthens tracks further (median 35) by dropping 65 small (median 31 voxels), dimmer
  nodes and adding 32; can't tell without GT whether those were noise. Kept 500 as the conservative choice.
- `drift_weight` 200: more merges, shorter tracks; ambiguous, not adopted.
- `max_children` is ignored at solve time: `solve_with_motile.py` adds `MaxChildren(1)` (no divisions anywhere).

## Batch 3 — adhesion bracket, all with appear = disappear = 500

| adhesion W | nodes/fr | tracks | len mean | <=3 | merged | area_jump | n_gt160 | n_gt200 |
|---|---|---|---|---|---|---|---|---|
| 750 | 63.2 | 134 | 28.3 | 13 | 386 | 0.216 | 81 | 25 |
| **1000** | 61.4 | 117 | 31.5 | 8 | 477 | 0.181 | 83 | 27 |
| 1250 | 60.4 | 115 | 31.5 | 6 | 532 | 0.159 | 92 | 29 |
| 1500 | 59.5 | 113 | 31.6 | 6 | 567 | 0.149 | 94 | 29 |
| 2000 | 58.5 | 115 | 30.5 | 7 | 612 | 0.145 | 123 | 55 |

Gallery of the 90 merges 1500 adds over 1000: ~4 of 12 sampled are two-nuclei dumbbells (areas 150-200), so the
knee sits between 1000 and 1500. **Operating point: `b1_adh1000_app500`** (config
`scratch_configs/tracking/NC281-high-resT/00_train_t10_green/b1_adh1000_app500.toml`); 1250 is defensible once GT
can arbitrate. The ratio adhesion W : |drift_constant| is what matters (1000 : 2000 fine, 1000 : 1000 and
2000 : 2000 both over-merge).

## Open — segmentation, not solver

- Otsu threshold on frame 0 is 1004 against a background of 797 +/- 2.8 (robust sigma); foreground is 0.09 % of
  voxels. Dim nuclei visible in the MIP get no fragment at all, and 39 % of fragments are < 50 voxels (p10 = 14).
  A lower / `mad`-style threshold or a larger `outline_sigma` would give whole nuclei and fewer, better-connected
  fragments. Every proxy above is bounded by this.
- Flow residual is dominated by z (0.68 of 1.50 um) because of the 2.8 um slices; nothing in the flow config fixes that.
- Re-check the operating point on the red channel and on the merged two-color data before trusting it there.

## Batch 4 (2026-10-23) — segmentation `outline_sigma` 0.5 -> 1.0 / 1.5, spot_sigma 0.5 unchanged

Segs `otsu_os1.0`, `otsu_os1.5` (configs `scratch_configs/segmentation/NC281-high-resT/00_train_t10_green/seg_otsu_os*.toml`,
~3 min each on the CPU node). The larger blur lowers the otsu threshold and grows the masks; the seed count is set by
`spot_sigma`, so fragments per frame don't change and more of them touch:

| seg | otsu th | fg frac | frags/fr | roots/fr | touching | size med / p10 / p90 | <50 vox |
|---|---|---|---|---|---|---|---|
| `baseline` (0.5) | 1004 | 0.0009 | 72.6 | 56.9 | 0.39 | 65 / 14 / 125 | 39 % |
| `otsu_os1.0` | 919 | 0.0016 | 73.3 | 54.2 | 0.44 | 117 / 29 / 219 | 19 % |
| `otsu_os1.5` | 873 | 0.0027 | 75.2 | 51.9 | 0.50 | 192 / 46 / 358 | 11 % |

Tracking (`b4_os<σ>_<params>`; `n_big` = nodes > 2.5x the run's median area, the fused-nuclei proxy now that areas differ between segs):

| run | nodes/fr | tracks | len mean / med | full | <=3 | mid-starts | merged | area_jump | n_big |
|---|---|---|---|---|---|---|---|---|---|
| baseline seg, sparse-label params | 68.0 | 287 | 14.2 / 8 | 12 | 75 | 224 | 96 | 0.304 | 52 |
| baseline seg, adh1000_app500 | 61.4 | 117 | 31.5 / 27 | 29 | 8 | 57 | 477 | 0.181 | 29 |
| os1.0, sparse-label params | 68.4 | 293 | 14.0 / 9 | 14 | 71 | 229 | 114 | 0.282 | 35 |
| os1.0, adh750_app500 | 63.1 | 136 | 27.8 / 21 | 27 | 12 | 75 | 403 | 0.188 | 22 |
| **os1.0, adh1000_app500** | 61.2 | **111** | **33.1 / 32** | 28 | **4** | **52** | 488 | 0.163 | 23 |
| os1.0, adh1250_app500 | 60.0 | 106 | 34.0 / 32 | 33 | 4 | 47 | 538 | 0.143 | 23 |
| os1.5, sparse-label params | 70.0 | 324 | 13.0 / 7 | 12 | 92 | 260 | 74 | 0.297 | 25 |
| os1.5, adh1000_app500 | 62.9 | 128 | 29.5 / 21 | 25 | 9 | 67 | 410 | 0.181 | 20 |
| os1.5, adh1250_app500 | 61.5 | 117 | 31.5 / 29 | 28 | 7 | 57 | 465 | 0.162 | 20 |

- The seg change alone does nothing under the sparse-label params (the solver still tracks fragments); it only pays
  off together with the adhesion penalty.
- **`otsu_os1.0` + `adh1000_app500` is the new operating point** (`tracking/b4_os1.0_adh1000_app500`): fewer tracks,
  median length 27 -> 32, tracks <= 3 frames 8 -> 4, area_jump 0.181 -> 0.163, fused proxy 29 -> 23. Gallery of the
  merges it adds over the fragment solution: 12/12 single nuclei. Gallery of 1250 over 1000: ~3/12 two-nuclei
  dumbbells, so the knee is still at 1000.
- `otsu_os1.5` bloats the masks (median 192 voxels, roots/frame 51.9: more neighbors share one mask) and tracks
  less continuously than 1.0 at the same params. Not adopted.
- Fragments per nucleus went *up* with the bigger masks (same seeds, more area to flood); the adhesion penalty
  absorbs them. A larger `spot_sigma` (fewer seeds per nucleus) is the untried seg lever.

## Batch 5 (2026-10-23) — `spot_sigma` 0.5 -> 1.0 / 1.5, each with `outline_sigma` 0.5 / 1.0

Segs `otsu_ss{1.0,1.5}_os{0.5,1.0}` (configs `seg_otsu_ss*_os*.toml`). The seed blur sets the fragment count:

| seg | frags/fr | roots/fr | merges/fr | touching | size med / p10 / p90 | <50 vox | frags > 2x median |
|---|---|---|---|---|---|---|---|
| `baseline` (0.5 / 0.5) | 72.6 | 56.9 | 15.7 | 0.39 | 65 / 14 / 125 | 39 % | 7.1 % |
| `otsu_os1.0` (0.5 / 1.0) | 73.3 | 54.2 | 19.1 | 0.44 | 117 / 29 / 219 | 19 % | 6.1 % |
| `otsu_ss1.0_os0.5` | 58.6 | 55.9 | 2.8 | 0.09 | 81 / 28 / 132 | 23 % | 3.2 % |
| **`otsu_ss1.0_os1.0`** | 59.3 | 54.3 | 5.0 | 0.16 | 146 / 49 / 233 | 10 % | 3.0 % |
| `otsu_ss1.5_os0.5` | 57.6 | 55.5 | 2.1 | 0.07 | 81 / 29 / 133 | 22 % | — |
| `otsu_ss1.5_os1.0` | 58.3 | 54.2 | 4.1 | 0.13 | 147 / 50 / 236 | 10 % | — |

With `spot_sigma` 1.0 almost every nucleus is one fragment (58.6 fragments vs 55.9 roots per frame), so the merge tree
is nearly trivial and adhesion becomes almost inert (19-29 merged nodes selected); `appear = disappear = 500` is what
still matters. The 12 largest fragments of `ss1.0_os1.0` (442-589 voxels) are all single, partly elongated nuclei —
no two-nuclei fusions among them.

| run (`b5_<seg>_<params>`) | nodes/fr | tracks | len mean / med | full | <=3 | mid-starts | merged | area_jump | area_cv | n_big |
|---|---|---|---|---|---|---|---|---|---|---|
| os1.0 (spot 0.5), adh1000_app500 (B4 best) | 61.2 | 111 | 33.1 / 32 | 28 | 4 | 52 | 488 | 0.163 | 0.335 | 23 |
| ss1.0_os0.5, sparse-label params | 58.5 | 142 | 24.7 / 17 | 26 | 26 | 85 | 4 | 0.119 | 0.347 | 56 |
| ss1.0_os0.5, app500 | 58.1 | 120 | 29.1 / 22 | 28 | 9 | 64 | 4 | 0.119 | 0.346 | 56 |
| ss1.0_os0.5, adh1000_app500 | 57.9 | 113 | 30.7 / 24 | 29 | 6 | 57 | 19 | 0.119 | 0.339 | 61 |
| ss1.0_os1.0, sparse-label params | 59.2 | 134 | 26.5 / 18 | 25 | 17 | 76 | 1 | 0.111 | 0.313 | 49 |
| ss1.0_os1.0, app500 | 59.0 | 120 | 29.5 / 22 | 27 | 10 | 63 | 1 | 0.113 | 0.313 | 49 |
| **ss1.0_os1.0, adh1000_app500** | 58.5 | 111 | 31.6 / 27 | 27 | 7 | 54 | 29 | **0.110** | **0.319** | 53 |
| ss1.5_os0.5, adh1000_app500 | 57.0 | 119 | 28.7 / 23 | 26 | 11 | 63 | 19 | 0.117 | 0.333 | 73 |
| ss1.5_os1.0, adh1000_app500 | 57.6 | 112 | 30.8 / 26 | 27 | 7 | 56 | 28 | 0.111 | 0.335 | 72 |

(`n_big` is not comparable across segs here: with spot 1.0 the median object is a whole nucleus, so large single
nuclei exceed 2.5x the median; the fragment-size tail in the first table is the better fusion check.)

- `ss1.0_os1.0 + adh1000_app500` vs the B4 best: same 111 tracks, size-jump rate 0.163 -> 0.110, 2.7 fewer nodes
  per frame. The two solutions cover the same objects (13 / 24 nodes with no counterpart out of ~3500); the
  difference is 159 regions (2.6/frame) where the spot-1.0 run has one object over two spot-0.5 objects. Gallery of
  14: 13 are one nucleus the spot-0.5 solution still splits despite the adhesion penalty, 1 ambiguous (elongated).
  **New operating point: seg `otsu_ss1.0_os1.0`, tracking `b5_ss1.0_os1.0_adh1000_app500`.**
- `spot_sigma` 1.5 removes ~1 more fragment per frame but tracks less continuously and its large-object tail grows
  (n_big 72 vs 53 at the same mask size) — the first sign of fusing. Not adopted.
- `outline_sigma` 1.0 vs 0.5 at spot 1.0: slightly longer tracks (median 27 vs 24), lower area CV, whole-nucleus
  masks; keep 1.0.
- Caveat for the merged two-color dataset: with nuclei of two colors overlapping, the merge tree will matter again
  and the adhesion knee has to be re-found there; on the green channel alone adhesion is now almost inert.

## Red channel `00_train_t10_red` (2026-10-23) — same seg and params as the green operating point

Seg `otsu_ss1.0_os1.0` (config `scratch_configs/segmentation/NC281-high-resT/00_train_t10_red/seg_otsu_ss1.0_os1.0.toml`),
flow `2026-10-23_15-27-55` (Jennifer's run), tracking configs `scratch_configs/tracking/NC281-high-resT/00_train_t10_red/red_*.toml`,
logs in `<D>/logs/`. Red has slightly fewer nuclei and its `baseline` seg was already less fragmented than green's
(64.7 fragments vs 53.2 roots per frame; green 72.6 vs 56.9).

| seg | frags/fr | roots/fr | merges/fr | size med / p10 / p90 | <50 vox | frags > 2x median |
|---|---|---|---|---|---|---|
| `baseline` | 64.7 | 53.2 | 11.5 | 74 / 22 / 122 | 28 % | 2.5 % |
| `otsu_ss1.0_os1.0` | 56.0 | 51.0 | 5.0 | 149 / 64 / 231 | 7 % | 2.3 % |

| run | nodes/fr | tracks | len mean / med | full | <=3 | mid-starts | merged | area_jump | area_cv |
|---|---|---|---|---|---|---|---|---|---|
| `red_base_sparseparams` (baseline seg, sparse-label params) | 61.2 | 226 | 16.2 / 10 | 13 | 57 | 168 | 54 | 0.271 | 0.407 |
| `red_ss10_sparseparams` | 56.0 | 139 | 24.2 / 15 | 19 | 20 | 84 | 1 | 0.124 | 0.321 |
| `red_ss10_app500` | 55.8 | 129 | 25.9 / 19 | 19 | 14 | 76 | 1 | 0.125 | 0.321 |
| **`red_ss10_adh1000_app500`** | 55.4 | 117 | 28.4 / 24 | 18 | 8 | 65 | 22 | 0.121 | 0.315 |

Same picture as green (111 tracks, 31.6 / 27, area_jump 0.110): the seg removes the fragmentation, `appear = disappear
= 500` and the adhesion penalty each take ~10 more tracks off. Red tracks are a little shorter (median 24 vs 27) and
have more mid-movie starts (65 vs 54), with ~3 fewer nuclei per frame. No red-specific tuning done.

---

## Test datasets — tuned separately, and sealed (2026-10-26)

`00_test_t10_green` and `00_test_t10_red` were given their own tracking parameters, chosen
**on the test data itself**, for the single purpose of seeding hand-generated ground
truth. The resulting runs are `tracking/gt_seed_green_v1` and `tracking/gt_seed_red_v1`;
the uids are deliberately opaque so GT provenance can cite them without restating
parameters.

**That round is quarantined and nothing from it belongs in this log.** The values chosen,
how they relate to the train operating point above, the direction each knob moved, and
every observation about how the test data differs from the train data are all sealed in
`experiments/NC281-high-resT/00_test_t10_green/logs/QUARANTINE/`. Both test dataset roots
carry a `DO_NOT_USE_FOR_TRAIN_OPTIMIZATION.md` tripwire, and the test tracking configs
were moved out of `scratch_configs/tracking/NC281-high-resT/` (pointer stub left behind).

Optimization for the method remains **train-only**. Do not open the quarantine, or any
test run's `config.toml`, to inform tuning on the train datasets or on the merged
two-color datasets that derive from them. Reading it is legitimate only when the task is
the test-side GT seed itself.

One methodological question was raised there that bears on *this* log and has deliberately
**not** been acted on: whether the GT-free proxies used throughout the batches above
(track count, mean/median track length, tracks <= 3 frames) are the right thing to rank
on, or whether a candidate's marginal links should also be graded before a setting is
adopted. It is a statement about the method rather than about any dataset, but it was
found on test, so applying it here is Jennifer's call to make deliberately.

---

## Batch 6-7 (2026-10-26) — re-selecting on link quality, and tuning red on its own

Acting on the methodological question flagged at the end of the previous section. The
criterion it concerns is adopted here and the operating points are re-derived from train
data only; both channels got the identical grid and the same rule, fixed before any run
was inspected.

**The problem with the batch 1-5 criterion.** Track count, mean/median length and
`tracks <= 3` all improve monotonically as the solver is pushed to link more, whether or
not the links are right. Ranking on them selects the most over-linked solution available.
`appear = disappear` sweeps to 3200 on both channels without ever plateauing, which looks
like headroom and is not.

**The criterion used instead.** Grade the edges a setting *buys* relative to the most
conservative solution, rather than counting tracks. An edge is defensible if its
displacement is <= 5 um (~3.5x the median selected-edge displacement) and either its
`num_leaves` changed — a genuine fragment <-> merge transition, where area is expected to
move — or its area ratio is <= 1.5. Errors are then counted as *interior* mid-movie track
ends (a break the solver should not have made) plus implausible new edges. Ends within
5 um of a z face or 10 um of an xy face are excluded: the volume is only 20 slices deep,
cells genuinely leave it, and a track that ends because its cell left is correct.
Tooling: `<D>/logs/{sweep_check,marginal_edges,marginal_leaves,trade_table}.py`.

### B6: appear = disappear, both channels, {0, 25, 50, 100, 200, 300, 500, 800, 1200, 1600, 2000, 2400, 3200}

`appear = disappear` 0, 25 and 50 produce a **bit-identical edge set** on green; 0 and 25
differ from 50 only by 6-7 isolated single-node tracks that are free at zero cost. So 50
is the floor of the lever, and an `app0` floor flatters every higher setting by handing it
those isolated nodes as trivially-fixable "breaks" — the first version of this analysis
fell into exactly that and is corrected here.

Errors from the floor (interior ends + implausible new edges):

| appear = disappear | 50 | 100 | 200 | 300 | 500 | 800 | 1200 | 1600 | 2000 | 3200 |
|---|---|---|---|---|---|---|---|---|---|---|
| green | **30** | 34 | 35 | 35 | 37 | 41 | 41 | 50 | 58 | 64 |
| red | **43** | — | 47 | 51 | 52 | 61 | 62 | 64 | 68 | 83 |

`bad per break fixed` never drops below 1.3 on either channel: every spurious break the
higher cost repairs costs more than one questionable link. Both channels therefore select
the **floor, 50** — below the 500 used in batches 1-5, which is over-linked on both.

This also answers whether the two channels need different values here: they do not, so
reusing green's `appear = disappear` on red was not itself the error. The value was.

### B7: adhesion, both channels, {0, 500, 750, 1000, 1250, 1500} at appear = disappear = 50

Red's adhesion had never been tuned — batch 5's value was carried over from green.

| adhesion | 0 | 500 | 750 | 1000 | 1250 | 1500 |
|---|---|---|---|---|---|---|
| green errors | 38 | 39 | 39 | **37** | 38 | 42 |
| red errors | **49** | 51 | 51 | 52 | 61 | 63 |

Adhesion behaves unlike `appear = disappear`: the edges it buys are mostly *defensible*
(green at 1000: 27 good vs 7 bad), because it acts on node selection and the links it
enables are fragment <-> merge reassemblies rather than forced long-range links.

- **Green: 1000 confirmed**, and clearly better than 0. 1250 is within noise, 1500 is not.
- **Red: flat from 0 to 1000 (49-52, inside the classifier's resolution) and sharply worse
  above it** — 1250 costs 2.2 bad links per break fixed and 1500 costs 2.6, while
  `n_big` climbs 30 -> 38 and selected merged nodes 0 -> 65. Red's seg is already the less
  fragmented of the two (56.0 fragments vs 51.0 roots per frame, against green's 58.6 vs
  55.9), so adhesion has less legitimate reassembly to do and reaches over-merging sooner.

So there is **no evidence red needs 1000 specifically, and clear evidence it must not go
higher**. Keeping 1000 is the minimal change and is now verified rather than assumed; 0 is
the metric's nominal pick but turns the merge mechanism off entirely (`merged` = 0) on a
3-error difference, which is not worth it.

### Operating points after B6-B7

| | seg | flow | adhesion | appear = disappear | run |
|---|---|---|---|---|---|
| `00_train_t10_green` | `otsu_ss1.0_os1.0` | `2026-10-23_14-41-59` | -1000 / 1000 | **50** | `tracking/b6_app50` |
| `00_train_t10_red` | `otsu_ss1.0_os1.0` | `2026-10-23_15-27-55` | -1000 / 1000 | **50** | `tracking/redb6_app50` |

Everything else unchanged (`drift` 100 / -2000, `cohesion` -500 / 450,
`max_edge_distance` 35, `size_threshold` 0). Superseded:
`b5_ss1.0_os1.0_adh1000_app500` and `red_ss10_adh1000_app500`.

**Caveat.** The defensibility rule is a heuristic, not ground truth. What is robust is the
*direction* — `appear = disappear` buys more bad links than good at every level on both
channels — and the sharp degradation of red's adhesion above 1000. Differences of ~3
errors (red's adhesion 0 vs 1000) are inside its resolution and should not be read as
real. Once GT exists, re-check the rule itself before trusting any of these margins.

---

## 01 datasets — Batch 1 (2026-11-02) — does the 00 operating point transfer?

First batch on the new `01` set. `01_train_t10_green` is the same imaging as
`00_train_t10_green` at the same 10 s interval, but **120 frames instead of 60**, so the
distance and cost scales were expected to carry and only the frame-count-dependent
quantities to move. Seg `otsu_ss1.0_os1.0` and flow `flow_base`, both regenerated for
this dataset with the 00 parameters verbatim. Still **no GT**, so the batch 6-7 GT-free
rule is the criterion, with the same tooling (`00_train_t10_green/logs/{sweep_check,
trade_table,marginal_edges}.py`, which apply unchanged: they hardcode this family's
voxel scale and a (20, 512, 512) extent, both shared, and take T from the data).

The median selected-edge displacement is **1.45 um**, so `trade_table.py`'s fixed
`DISP_OK = 5.0 um` is 3.45x the median — the ratio it was calibrated at on 00. The rule's
constants therefore transfer without rederiving.

**One forced parameter change.** `b6_app50` carried `z_flow_conf_threshold = 1e-7`, which
is retired and now raises: it gated on a raw residual and so kept the *least* confident
voxels. Its values explicitly do not carry over. The baseline here is **ungated**, spelled
`z_flow_min_confidence = 0.0` / `z_flow_min_pass_pixels = 1` so the run log prints the
reliability line and proves it. Everything else is `b6_app50` verbatim.

Runs `tracking/t01_{base,app0,app200,adh0,adh1500,zconf050}`; configs
`scratch_configs/tracking/NC281-high-resT/01_train_t10_green/`.

| arm | interior ends | new edges (good/bad) vs base | merged | isolated 1-node tracks |
|---|---|---|---|---|
| `t01_base` (app 50, adh -1000/1000, ungated) | **68** | — | 46 | 3 |
| `t01_app0` | 72 | 14 (11/3) | 46 | **16** |
| `t01_app200` | 64 | 18 (13/5) | 55 | 0 |
| `t01_adh0` | 84 | 104 (55/49) | **5** | 3 |
| `t01_adh1500` | 63 | 224 (196/28) | 182 | 3 |
| `t01_zconf050` | 68 | 4 (2/2) | 46 | 3 |

### Verdict: the operating point transfers. `t01_base` is the 01 green operating point.

**`appear = disappear` 50 — holds, but the separation is gone.** `app0` is not a usable
floor here. Unlike on 00, where 0/25/50 were bit-identical, `app0` carries **16** isolated
single-node tracks against 3 everywhere else — the free-at-zero-cost artifact B6 flagged —
which is why it shows *more* interior ends, not fewer. Scored against `base` as floor,
`app200` reaches 64 + 5 = 69 errors against base's 68: a tie. The tiebreak comes from
outside the classifier: `app200`'s 18 new edges have median displacement **2.96 um**
against the baseline's 1.45, 50 % with an area ratio over 1.5 and 22 % non-nearest. Those
are the marginal links the lever is known to buy. On 00 this axis separated 30 vs 35; here
it is 1 error, inside the rule's resolution. **50 is kept on continuity, not on evidence.**

**Adhesion 1000 — holds, for B7's reason rather than on the count.** On B7's convention
(floor = adhesion off) `adh0` scores 84 against base's 68 + 23 = 91, so the raw count
mildly favors 0, exactly as it did on 00. But `adh0` collapses selected merged nodes from
46 to **5**: that is the "turns the merge mechanism off entirely on a small error
difference" B7 rejected, reproduced on a second dataset. `adh1500` is worse on the count
(108) and quadruples merged nodes to 182. `n_big` (> 3 leaves) is 0 in every arm, so
nothing over-merges outright at any setting tested.

**Z-flow gate — stays off, now measured rather than inherited.** `zconf050` matches base
in interior ends (68) and merged nodes (46) and buys 4 edges, 2 of them bad. That
independently reproduces the NC281-sparse `zconf` result (`sweeps/zconf`: ungated TE
0.8101 > 0.806 at 0.1-0.5 > 0.800 at 0.65) on a second dataset, with the gate direction
fixed. The retired key is settled by measurement, not by translating its old value.

**Caveat, inherited from B6-B7 and now binding harder.** ~3 errors were inside the rule's
resolution on a 60-frame movie, so ~6 here. That covers both the appear 50-vs-200 tie and
the adhesion 0-vs-1000 gap. What is robust is the *direction* and the merged-node collapse
at `adh0`; the margins are not. Re-check the rule itself once 01 GT exists.

### Infrastructure note

The whole batch failed on first submission with
`NameError: normalized_merge_history_csv_path` in `build_candidate_graph`. Merge
`9f07b26` had kept both trunk's inline merge-history write and the branch's
`write_merge_history_csv` call, so **every** tracking run on `experiments` was broken
until 2026-11-02. Fixed by deleting the stale block;
`ruff check --select F821` over the tree is now step 5.4 of the post-merge-check skill.

### Red channel `01_train_t10_red` (2026-11-02) — identical grid, same rule

Seg `otsu_ss1.0_os1.0` and flow `flow_base`, 00 parameters verbatim. The 00 operating
points `b6_app50` and `redb6_app50` are identical apart from paths, so red got the **same
six arms as green**, as in B6-B7. Runs `tracking/r01_*`.

| arm | interior ends | new edges (good/bad) vs base | merged | isolated 1-node tracks |
|---|---|---|---|---|
| `r01_base` (app 50, adh -1000/1000, ungated) | **87** | — | 25 | 0 |
| `r01_app0` | 93 | 10 (5/5) | 25 | **13** |
| `r01_app200` | 83 | 26 (8/18) | 30 | 1 |
| `r01_adh0` | 103 | 80 (28/52) | **1** | 3 |
| `r01_adh1500` | 83 | 168 (134/34) | 108 | 1 |
| `r01_zconf050` | 88 | 6 (**0/6**) | 25 | 0 |

**Verdict: `r01_base` is the 01 red operating point — the same values as green.** Both
channels again take the same parameters, reproducing B6-B7 on the new data.

**`appear = disappear` 50 — red gives the separation green lost.** `app200` costs
83 + 18 = **101** errors against base's 87, where on green the same comparison was a tie
(69 vs 68). `app200`'s new edges are correspondingly worse: median displacement **4.45 um**
against the baseline's 1.73 (2.6x), 58 % with an area ratio over 1.5, 39 % non-nearest.
`app0` is the artifact floor on this channel too — 13 isolated single-node tracks against
0-3 everywhere else, so it shows *more* interior ends.

**Adhesion 1000 — same pattern as green and as B7.** The raw count again mildly favors
adhesion off (`adh0` 103 vs base 87 + 24 = 111), and `adh0` again collapses the merge
mechanism: selected merged nodes **25 -> 1** (green: 46 -> 5). `adh1500` is worse on the
count (130) and takes merged nodes to 108. Red reaching over-merge sooner than green is
consistent with B7's observation that red's seg is the less fragmented of the two — here
636 merge rows against green's 692, and 25 selected merged nodes against 46.

**Z-flow gate — red settles it.** On green `zconf050` was a wash (2 good / 2 bad). On red
it buys 6 edges, **none** defensible: median displacement 5.42 um, p90 21.18, **100 %**
with an area ratio over 1.5, 33 % non-nearest, while costing one interior end. So the gate
is not merely useless here, it is harmful, on top of the NC281-sparse `zconf` result.
Leave `z_flow_min_confidence` ungated on this dataset family.

**Threshold-calibration check.** Red's median selected-edge displacement is 1.73 um, so
`trade_table.py`'s fixed `DISP_OK = 5.0 um` is 2.9x the median rather than the ~3.5x it
was calibrated at on 00 — stricter than intended, which inflates red's `bad` counts.
Recomputing every comparison at red's own 3.5x (6.05 um) changes no conclusion:
`app200` 97 vs base 87, `adh1500` 118 vs base 108, `zconf050` 94 vs base 87. The
directions are threshold-robust; as on green, the margins are not, and ~6 errors remain
inside the rule's resolution on a 120-frame movie.

### 01 train operating points

| | seg | flow | adhesion | appear = disappear | Z gate | run |
|---|---|---|---|---|---|---|
| `01_train_t10_green` | `otsu_ss1.0_os1.0` | `flow_base` | -1000 / 1000 | 50 | off | `tracking/t01_base` |
| `01_train_t10_red` | `otsu_ss1.0_os1.0` | `flow_base` | -1000 / 1000 | 50 | off | `tracking/r01_base` |

Unchanged from 00 except that the Z-flow gate is now explicitly off rather than set to a
retired key's value. `drift` 100 / -2000, `cohesion` -500 / 450, `max_edge_distance` 35,
`size_threshold` 0 throughout.

## 01 datasets — Batch 2 (2026-11-02) — drift weight, shape separated from offset

`drift_weight` was the one axis from batches 1-5 never retested after the seg changed, and
`b2_dw200` ("more merges, shorter tracks; ambiguous, not adopted") was judged on the
batch 1-5 proxies that B6 showed select the most over-linked solution. Retested here under
the B6-B7 rule, on `01_train_t10_green`, floor `t01_base`.

**Why B2 was ambiguous.** From the cached graph, `drift_dist` has mean 7.161 and std 7.211,
so at the operating point the edge cost mean is -1283.9 and its std 721.1 (against
cohesion 91.8 and adhesion 337.5 -- drift dominates). Weight and the edge constant are
therefore coupled: raising the weight to 200 with `drift_constant` pinned at -2000 moves
the cost mean from -1284 to **-568**, making every edge much more expensive at the same
time as changing the drift response. Past weight ~279 the mean goes positive and linking
collapses. B2 changed both things at once.

This batch separates them. Four arms hold the cost mean at the baseline -1284 by absorbing
the weight change into `drift_constant` (legitimate: the three edge constants are
degenerate, only their sum reaches the solver), which sweeps drift *shape* alone. Two
controls isolate the offset. All six key to the same graph as `t01_base`
(`drift_*` are not cache keys), so every arm is a cache hit and the solutions differ only
in cost parameters.

| arm | w | c | cost mean | cost std | interior ends | new vs base (good/bad) | new-edge disp med / p90 | non-nearest |
|---|---|---|---|---|---|---|---|---|
| `t01_base` | 100 | -2000 | -1284 | 721 | **68** | — | (all: 1.45 / 3.65) | 1.7 % |
| `t01_dw050` | 50 | -1642 | -1284 | 361 | 62 | 73 (41/32) | **3.51 / 11.20** | **32.9 %** |
| `t01_dw150` | 150 | -2358 | -1284 | 1082 | 75 | 52 (36/16) | 2.02 / 3.85 | 3.8 % |
| `t01_dw200` | 200 | -2716 | -1284 | 1442 | 80 | 53 (36/17) | 1.99 / 3.85 | 3.8 % |
| `t01_dw300` | 300 | -3432 | -1284 | 2163 | 86 | 68 (43/25) | 1.94 / 3.98 | 2.9 % |
| `t01_dw200c2000` | 200 | -2000 | -568 | 1442 | 77 | 48 (39/9) | 1.99 / 3.84 | 4.2 % |
| `t01_dw100c2358` | 100 | -2358 | -1642 | 721 | 70 | 37 (20/17) | 3.34 / 6.85 | 13.5 % |

### Verdict: `drift_weight = 100 / drift_constant = -2000` is an interior optimum. Unchanged.

**Raising the weight is monotonically worse.** Interior ends climb 68 -> 75 -> 80 -> 86
across weight 100/150/200/300 at fixed cost mean, with no compensating gain: every one of
those arms only *adds* breaks against the floor. The weight does what it should mechanically
-- maximum selected displacement falls 16.78 -> 14.39 -> 12.34 and non-nearest falls
1.7 % -> 1.5 % -> 1.4 % -- but past 100 the tracks it breaks cost more than the long links
it suppresses.

**Lowering it to 50 is the over-link, and needed a symmetric check to see.** `dw050` has
*fewer* interior ends than base (62 vs 68), and the floor-based error count is biased
(the floor scores 0 bad by construction) while `base` is mid-range here rather than the
most conservative arm. Scored both ways the two come out **dead even at 94 errors**, so
the rule cannot separate them. The tiebreak is classifier-independent and decisive:

- the 73 edges `dw050` gains over base have median displacement **3.51 um**, p90 **11.20**,
  60 % with an area ratio over 1.5 and **33 % non-nearest**;
- the 88 edges base gains over `dw050` have median **1.79 um**, p90 **3.79**, 27 % and
  **4.5 %**.

Against a baseline population of median 1.45 / p90 3.65 / 1.7 % non-nearest, `dw050`'s
additions sit far outside the distribution and base's sit inside it. Good:bad ratios agree
(2.4:1 for base's direction, 1.3:1 for `dw050`'s).

**The offset is also already right.** `dw100c2358` pushes the cost mean to -1642 at the
baseline shape and gets *more* interior ends (70 vs 68) plus 37 poor edges (median 3.34 um,
13.5 % non-nearest). Nothing to gain by linking harder at fixed shape.

**B2 re-read.** At weight 200 both the mean-matched arm (80 interior ends) and B2's own
confounded setting (`dw200c2000`, 77) are clearly worse than base's 68. So B2 was right not
to adopt `dw200`; it read as "ambiguous" only because shape and offset moved together.
That axis is now closed.

---

## 2026-11-04 — hand GT lands on `01_train_t10_green`; objective switches to GT seeding

`<D>/gt/manual/correct_tracks.zarr` (7235 nodes, 7116 edges, 120 frames, ~60 cells/frame,
every node flagged `correct`, segmentation labeled by node id). This is the first real
score this dataset family has had; everything in batches 1–7 above was selected on GT-free
proxies.

**The objective is not tracking accuracy.** These runs seed hand annotation on the other
datasets, so the error costs are asymmetric: a predicted label spanning two cells has to be
hand-painted apart (expensive), two labels inside one cell just get merged (cheap), a
spurious label gets deleted (cheap). So the thing to minimize is under-segmentation, and
over-segmentation is to be *preferred*, not merely tolerated.

Tooling, both new, in `<D>/logs/`:

- `seg_ceiling.py <D> <seg uid>` — rebuilds the candidate pool (fragments plus one new node
  per merge-history row, the way `create_multihypo_graph` does) and asks, per GT cell, what
  the segmentation could possibly deliver. `frag_overmerged` is the number with no fragment
  of their own: unreachable by any ILP setting.
- `gt_effort.py <D> <run uid> ...` — classifies every GT cell against a run's `pred_seg`
  as clean / merged / split / partial / missed, splitting `merged` by the covering label's
  `num_leaves` into `merged_leaf` (a single fragment, so the segmentation's fault) and
  `merged_node` (a merge-tree node the solver could have gone below). `--stride N` surveys.

### The segmentation is the binding constraint

`seg_ceiling.py` on `otsu_ss1.0_os1.0`, all 120 frames:

| | count | % of 7235 GT cells |
|---|---|---|
| waterz fragments | 7009 | |
| recoverable one-to-one by some candidate | 6712 | 92.77 |
| **fused into a fragment with another cell** | **499** (243 fragments) | **6.90** |
| covered by no candidate at all | 21 | 0.29 |

### Tracking is already on that floor

`gt_effort.py --stride 3` (40 frames, 2409 GT cells). `=leaf` is the floor, `+node` is what
the solver could still fix:

| run | clean | merged | =leaf | +node | split | missed | spurious |
|---|---|---|---|---|---|---|---|
| `sweeps/gtseed1/runs/app0` | **2229** | **172** | 172 | **0** | 0 | **6** | 14 |
| `sweeps/gtseed1/runs/app0_ccm500` | 2229 | 172 | 172 | 0 | 0 | 6 | 14 |
| `sweeps/gtseed1/runs/cc150` = `ccm150` = `ccm500` = `ccm1000` | 2227 | 174 | 172 | 2 | 0 | 6 | 13 |
| `sweeps/gtseed1/runs/dw050` | 2225 | 172 | 172 | 0 | 0 | 11 | 11 |
| `t01_adh0` = `sweeps/gtseed1/runs/adh0` = `dw200` | 2223 | 174 | 172 | 2 | 0 | 11 | 11 |
| `t01_dw300` | 2218 | 180 | 172 | 8 | 0 | 10 | 12 |
| `t01_dw150`, `t01_dw200` | 2214 | 184 | 172 | 12 | 0 | 10 | 11 |
| `t01_base` | 2199 | 198 | 172 | 26 | 0 | 11 | 11 |
| `t01_app200` | 2193 | 202 | 172 | 30 | 0 | 13 | 10 |
| `t01_dw050` | 2182 | 215 | 170 | 45 | 0 | 11 | 11 |
| `t01_adh1500` | 2107 | 288 | 168 | 120 | 0 | 13 | 11 |

### Operating point for GT seeding: `t01_base` with adhesion 0 and `appear = disappear = 0`

(`sweeps/gtseed1/runs/app0`: drift 100 / −2000, cohesion −500 / 450, adhesion 0 / 0,
`appear = disappear = 0`, `max_children` 3, `max_edge_distance` 35, `size_threshold` 0.)
Its `merged` equals `merged_leaf` exactly — **no over-merge left that any cost could undo**.

- **Adhesion is the whole story.** The `-W / +W` form pushes selection toward merge-tree
  roots, which is precisely backwards here: 2 solver-addressable over-merges at 0, 26 at
  −1000/1000, 120 at −1500/1500. CTC agrees (`t01_adh0` TRA 0.9662 / AOGM 2810 / ns 247 vs
  `t01_base` 0.9628 / 3088 / 281).
- **The flat node cost is saturated.** `cohesion_constant` 150, −150, −500 and −1000 give
  bit-identical results. It cancels out of the fragment-vs-merged-node comparison (the gap
  is always `500 x n_leaves x (1 - cohesion)`), so it is a pure "select more" knob and it
  has already selected everything it can.
- **`appear = disappear = 0` is right here, and this reverses batch 6.** B6 read 0 as
  flattering a setting by handing it free isolated single-node tracks. Against real GT those
  isolated nodes are genuine detections: 0 cuts missed cells 11 → 6 and removes the last 2
  over-merges. The B6 rule was sound for tracking quality and wrong for this objective.
- **Drift is confirmed at 100 / −2000** by GT, re-checked at adhesion 0 (`dw050`, `dw200`).
  B8's GT-free conclusion stands.
- **`split` is 0 in every run** — the solver never over-splits, so nothing has yet been
  spent on the side we are willing to pay.

What is left for the solver is 6 missed cells and 2 partial out of 2409 (0.33 %), and the
ceiling says ~7 per 40 frames are cells with no candidate at all. Tracking is closed.

### Next: `spot_sigma` below 1.0

The 00_train seg sweep only went *up* from 1.0 (1.0, 1.5). `spot_sigma` is the
seed-detection blur in `threshold_labeling`, so lowering it finds more local maxima, seeds
more watershed basins and should break up the 243 fused fragments; cells it over-splits
stay cheap to annotate and the merge tree can still rejoin them for tracking. Submit with
`scratch_configs/submit_ss_sweep_nc281_hrt_01_train_green.sh` (0.4 / 0.6 / 0.8 at
`outline_sigma` 1.0, each with a dependent `seg_ceiling.py`). Re-tune tracking on the
winner before trusting it — merge-cost normalization moves with the merge history, so the
solver knee moves too.

`max_children = 5` (26 of `t01_base`'s missing GT links were never candidates at 3) was
considered and left at 3: link errors are cheap to fix by hand next to painting.

### 2026-11-04 (cont.) — `spot_sigma` sweep, and the cost of the finer segmentation

Three otsu arms at `outline_sigma` 1.0, scored with `seg_ceiling.py` over all 120 frames
(submit script `scratch_configs/submit_ss_sweep_nc281_hrt_01_train_green.sh`):

| `spot_sigma` | fragments | fused fragments | cells fused | recoverable | uncovered |
|---|---|---|---|---|---|
| 1.0 (baseline) | 7009 | 243 | 499 (6.90 %) | 92.77 % | 21 (0.29 %) |
| 0.8 | 7078 | 207 | 423 (5.85 %) | 93.79 % | 21 (0.29 %) |
| 0.6 | 7608 | 150 | 305 (4.22 %) | 95.31 % | 27 (0.37 %) |
| **0.4** | 10290 | **63** | **127 (1.76 %)** | **97.25 %** | 30 (0.41 %) |

Monotone, and not bracketed — 0.4 was the lowest point run. The candidate pool nearly
doubles with it (7701 -> 14279), which is what `gtseed2` was built to price.

#### `gtseed2`: tracking on `otsu_ss0.4_os1.0`

`paint` = merged + missed + partial, the hand-painting events, per 2409 GT cells (stride 3).
`split` is the cheap side (merge two labels). The edge columns are full-movie counts from
the eval, where `realFN` is a GT edge whose **both** endpoints matched but which the
solution lacks — genuine link failure — and `unmFN` is one lost because an endpoint did not
match, which on this segmentation is mostly split cells failing the CTC 50 % rule.

| run | paint | paint % | merged | missed | partial | split | ILP-rej | realFN | unmFN | TP edges |
|---|---|---|---|---|---|---|---|---|---|---|
| `a0_app0` | 60 | **2.49 %** | 48 | 9 | 3 | 162 | 1196 | 1351 | 957 | 4808 |
| `cw1500_a0_app0` | 60 | 2.49 % | 48 | 9 | 3 | 162 | 1196 | 1351 | 973 | 4792 |
| `a500_app0` | 106 | 4.40 % | 48 | 17 | 41 | 119 | 785 | 880 | 985 | 5251 |
| `a250_app0` | 117 | 4.86 % | 48 | 13 | 56 | 126 | 893 | 1003 | 1064 | 5049 |
| `a1000_app0` | 120 | 4.98 % | 48 | 20 | 52 | 65 | 354 | 438 | 779 | 5899 |
| `a1000_app200` | 141 | 5.85 % | 48 | 24 | 69 | 52 | 314 | 379 | 810 | 5927 |
| **ss1.0 `gtseed1/app0`** | 180 | 7.47 % | 172 | 6 | 2 | 0 | 199 | **234** | **41** | **6841** |
| `a1500_app0` | 229 | 9.51 % | 122 | 27 | 80 | 13 | 92 | 169 | 682 | 6265 |
| `a2000_app0` | 387 | 16.06 % | 285 | 42 | 60 | 2 | 80 | 190 | 6361 | 6361 |

- **`merged_leaf` is 48 in every arm up to adhesion 1000** — the ss0.4 floor, down from 172
  on ss1.0 — and `merged_node` stays 0 there. **Adhesion is free up to 1000 on this
  segmentation**, where on ss1.0 even 1000 cost 26 node over-merges. More fragments means
  the merge-tree root is more often the correct whole cell.
- **Jennifer's instinct was right: the pool costs linking.** At adhesion 0, TP edges fall
  6841 -> 4808 and genuine ILP-rejected link failures go 199 -> 1196. That is real
  shattering, not CTC bookkeeping — these are edges whose both endpoints matched.
- **Cohesion is inert again**: `cw1500_a0_app0` is identical to `a0_app0` on effort.
  Adhesion remains the only merge-level lever.
- **Adhesion trades `split` for `partial`**, and `partial` is on the expensive side:
  0 -> 1000 takes split 162 -> 65 but partial 3 -> 52, so net paint rises 60 -> 120.
- `a1500_app0` has **fewer** genuine link failures than the ss1.0 best (169 vs 234), but it
  has started over-merging (76 node over-merges) and its paint is worse than baseline.

#### Open: where on the frontier

Nothing here is a clean win over ss1.0 — it is a trade, and the exchange rate between a
hand-painted boundary and a re-link click is Jennifer's to set. Two things would sharpen it:

1. **`spot_sigma` 0.6 with adhesion 500-1000.** 0.6 keeps 60 % of the over-merge gain
   (150 vs 243 fused) at a far smaller pool (8909 vs 14279 candidates), so it should
   shatter much less. This is the obvious next sweep and was skipped only because 0.4 won
   the ceiling comparison outright.
2. **How many `unmFN` edges survive the annotator's merge.** When two pieces of one cell
   are merged by hand, their links may come back for free, in which case `unmFN` is not
   real work and the frontier moves toward ss0.4. Not currently measurable — it needs a
   simulated merge of the split pieces followed by a re-score.

`max_children = 3` is now visibly limiting: "never candidates" rose 35 -> 84-155 as the
fragment count grew. Still protected, still left at 3 by Jennifer's call.

### 2026-11-04 (cont.) — the cost model that actually decides this

Two corrections to how the trade was being scored, both from Jennifer:

1. **Count painting *operations*, not affected GT cells.** A label fusing two
   cells is one cut. `gt_effort.py`'s per-cell `paint %` therefore overstates a
   fused segmentation's cost by about 2x, which is what made ss0.4 look like it
   won on painting when on a per-cell basis it did not.
2. **A partly-covering label is not work.** The GT is not being annotated to
   that tolerance, so `extend` is zero cost even though every tracking metric
   scores it as a miss. Only `cut` (boundary through a fused label) and `draw`
   (cell with nothing there) are real.

New tooling in `<D>/logs/`:

- `paint_ops.py` — cuts and draws per run, with merge clicks reported separately.
- `merge_recovery.py` — how many GT edges survive the annotator's merges. Merging
  is a relabel, so each GT cell keeps one piece's identity and only that piece's
  edges; a GT edge survives iff the prediction links the *kept* pieces of both
  endpoints. GT has no divisions, so each track is a path and the best set of
  choices is a DP along it. `conflict` is Jennifer's case: the in-edge on one
  piece and the out-edge on another, where keeping either loses the other.
  `recov%` assumes optimal choices, so it is an upper bound; `conflict` is the
  floor of unavoidable losses.

#### The frontier, all three segmentations, 120 frames

| seg | run | cut | draw | **paint ops** | merges | **recov %** | conflict | unreal |
|---|---|---|---|---|---|---|---|---|
| ss0.4 | `a0_app0` | 63 | 31 | **94** | 997 | 86.50 | 641 | 320 |
| ss0.4 | `a500_app0` | 65 | 56 | 121 | 445 | 90.71 | 359 | 302 |
| **ss0.4** | **`a1000_app0`** | 68 | 66 | **134** | 257 | **93.87** | 148 | 288 |
| ss0.4 | `a1000_app200` | 66 | 83 | 149 | 197 | 94.25 | 111 | 298 |
| ss0.6 | `a0_app0` | 152 | 28 | 180 | 38 | 92.06 | 152 | 413 |
| ss0.6 | `a500_app0` | 152 | 43 | 195 | 14 | 93.84 | 48 | 390 |
| ss0.6 | `a1000_app0` | 175 | 44 | 219 | 7 | **94.27** | 15 | 393 |
| ss1.0 | `gtseed1/app0` | 245 | 21 | 266 | 0 | 92.86 | 1 | 507 |
| ss0.4 | `a1500_app0` | 173 | 92 | 265 | 66 | 93.68 | 34 | 416 |
| ss0.6 | `a2000_app0` | 522 | 76 | 598 | 0 | 88.28 | — | — |

- **`cut` tracks the segmentation's fused-fragment floor almost exactly** at low
  adhesion: 245 vs 243 at ss1.0, 152 vs 150 at ss0.6, 63 vs 63 at ss0.4. So
  painting is set by the segmentation, and tracking only decides how much the
  solver adds back by over-merging. `paint ops ~= fused fragments + draws`, and
  `draw` grows slowly (21 -> 28 -> 31), so lower `spot_sigma` keeps paying.
- **ss1.0 is dominated.** ss0.6 `a1000_app0` beats it on every axis: 219 paint
  ops vs 266, 7 merge clicks vs 0 (a wash), 94.27 % recovery vs 92.86 %.
- **Recommended operating point: ss0.4 `a1000_app0`** (adhesion -1000 / 1000,
  `appear = disappear = 0`). Half the painting of the ss1.0 baseline (134 vs
  266) *and* better edge recovery (93.87 % vs 92.86 %), for 257 merge clicks.
- The `unreal` column explains why the finer segmentation wins on edges too: a
  fragment spanning two cells cannot carry either cell's track, so those links
  do not exist in any form until the boundary is painted. ss1.0 has 507 such
  edges, ss0.4 `a1000_app0` has 288.

#### Open

- **`spot_sigma` 0.2 and 0.3.** The axis was never bracketed and `cut` is still
  falling with it. This is now the highest-value direction.
- **ss0.4 adhesion 750 and 1250** — gtseed2 jumped 500 -> 1000 -> 1500, and
  ss0.6's best sat at 750-1000, so the ss0.4 optimum may be off-grid.
- `gt_effort.py`'s `paint %` should be retired in favor of `paint_ops.py`; it is
  kept only because the earlier tables in this log quote it.

### 2026-11-04 (cont.) — GT seed for `01_train_t10_red`

`segmentation/otsu_ss0.4_os1.0` (434 s, 14992 MB) plus two tracking candidates,
`tracking/gt_seed_a1000` and `tracking/gt_seed_a750`, from
`scratch_configs/submit_gt_seed_nc281_hrt_01_train_red.sh`. Parameters are green's
choice (drift 100 / -2000, cohesion -500 / 450, `appear = disappear = 0`) with
adhesion as the only difference. Red has **no GT**, so these cannot be scored --
the pick rests on the proxies below.

| dataset / seg | frags/frame | roots/frame | frag/root |
|---|---|---|---|
| green `ss1.0` | 58.4 | 52.6 | 1.110 |
| green `ss0.4` | 85.8 | 52.5 | 1.633 |
| red `ss1.0` | 54.0 | 48.6 | 1.109 |
| red `ss0.4` | 73.8 | 48.5 | **1.519** |

**Red is still the less fragmented channel at ss0.4**, so its merge tree is
shallower and a given adhesion pushes it relatively closer to the roots -- the
same mechanism the 00_train campaign recorded, still live.

Selected-node composition, with green's GT-validated points as the yardstick
(green `a1000` = 68 cuts, essentially the segmentation floor of 63; green
`a1500` = 173 cuts, i.e. ~105 fusions the solver added):

| run | objs/frame | median area | p99/med | multi-leaf | mean leaves | merge depth used |
|---|---|---|---|---|---|---|
| green `a500` | 75.7 | 103 | 2.82 | 5.5 % | 1.06 | 9.5 % |
| **green `a1000`** (good) | 67.7 | 121 | 2.45 | 16.4 % | 1.20 | **31.6 %** |
| green `a1500` (over-merged) | 60.2 | 135 | 2.47 | 26.7 % | 1.33 | **52 %** |
| red `a750` | 63.5 | 122 | 2.31 | 10.2 % | 1.11 | **21 %** |
| red `a1000` | 59.4 | 132 | 2.16 | 16.9 % | 1.19 | **36.6 %** |

"Merge depth used" is `(mean leaves - 1) / (frags per root - 1)`: the share of the
available merging the solution actually took, which is the comparison that
survives the two channels having different tree depths. Raw composition makes red
`a1000` look like green's good point (16.9 % vs 16.4 % multi-leaf), but normalized
it has gone further into its shallower tree, 36.6 % against green's 31.6 %.

**Seed from `gt_seed_a750`.** It sits conservative (21 %), which under this cost
model is the right side to err on -- it leaves cells over-split (cheap merges)
rather than fused (expensive cuts). `gt_seed_a1000` is not wrong, just aggressive,
and is on disk if the a750 result looks too fragmented in the viewer.

Supporting estimate, weaker: green `ss1.0` fragments are 0.97x its GT cell count
(58.4 vs 60.3), so if red scales the same its true count is ~55.7 cells/frame.
Objects per true cell is then green `a1000` 1.12x (validated), red `a750` 1.14x,
red `a1000` 1.07x -- again putting a750 at green's operating point and a1000 on
the fused side. This rests on red and green having comparable
fragments-per-cell at ss1.0, which is an inference, not a measurement.
