# Fluo-C2DL-MSC — optimization working memory

Distilled state. The narrative and per-run entries are in
`msc_optimization_log.md`; that file's HANDOFF block is the authoritative
"what is running right now".

## B9 / msctrk7 (2026-11-10) — area/intensity, the axis rounds 1-6 never opened

**All 50 MSC 01 tracking runs before this had area_* and intensity_* at exactly
0.0.** Deferred in round 1 on a cross-dataset prior ("harmful on NC281"), then
forgotten; never in the "closed" list. It was worth **28 AOGM** — 3x the entire
spread of round 5.

- **New best `msctrk7/runs/area1000`: AOGM 539.5** (was 567.5), TE 0.8620,
  DetF1 0.8712, TRA 0.8899, SEG 0.5685. `area_weight = 1000`,
  `drift_constant = -2512.0`. Interior/bracketed on the 2x grid.
- **area does NOT improve SEG.** Bit-identical 0.5685185647 at w=500 and 1000,
  *falls* to 0.5638 at 2000. The gain is fn 41->39, fn_e 53->49, fp 78->76:
  one solver miss and one matcher miss (nodes 141 t17, 291 t33). Segmentation
  misses stayed 11.
- **Why extent and detection are near-independent here:** TRA/DET match the TRA
  markers (55 % of cell area) by IoGT; SEG needs IoU>0.5 on the full-cell SEG
  mask. Node 291 is in SEG-annotated frame 33 and SEG still did not move.
- **Mechanism:** `area_diff` is 0.142 mean / 0.095 median on TP edges vs 0.459
  over all 964 candidates — 3x separation. It is an EDGE-selection effect, so
  SEG not moving is consistent, not surprising.
- **Intensity CLOSED, harmful** (588.0 / 642.5, fn 41->43->48) despite the
  largest raw spread of any attribute (std/mean 1.80). Spread is not
  discrimination.
- **Area does not substitute for adhesion** — adh5x worse at both area weights.
  Adhesion stays 10x.
- **Lesson: a deferred axis is not a measured one.** Check "all axes closed"
  against the configs, not the narrative.
- Log errors fixed: the Phase 2 run dir is `a2800_adh10x_repro`, not
  `a2800_adh10x`; its DET/LNK were recorded as 0.8855/0.8822, actually
  **0.8860/0.8717**.

## B10 / msctrk8 (2026-11-10) — area + curvature closed, appear moved UP

**Best so far: `msctrk8/runs/a3200_area1000`, AOGM 534.5** (TE 0.8620, DetF1
0.8761, TRA 0.8909, SEG 0.5685, fp 71 / fn 39 / ns 0 / fn_e 49). **NOT final —
appear is at the high edge.**

- **area CLOSED as a PLATEAU**: w=1000 and w=1400 are bit-identical on every
  column; 700 (553.5) and 2000 (546.5) worse. Keep 1000.
- **curvature CLOSED, harmful**: both w=20 and w=40 give 560.5 (21 worse,
  identical to each other), and it creates a solver miss (4->5). Confirms the
  NC281-Fl2m / MDA231 prior. The last untested cost is now measured.
- **appear's optimum moved UP once area was on, and the direction REVERSED.**
  At area 0: 2800 -> 3200 was WORSE (567.5 -> 584.0), costing fn 41->43.
  At area 1000: the same step HELPS (539.5 -> 534.5), fn stays 39 while fp
  falls 76->71. Area stabilized the marginal detections so appear can prune fp
  without collateral.
- **The 5-AOGM margin alone is noise by this log's own rule.** What justifies
  acting on it is the monotone 3-point trend (546.5 / 539.5 / 534.5) PLUS the
  reversal against the area-0 column. Cite both, never the single gap.
- **SEG has a hard ceiling of 0.5685185647.** Fifteen runs across rounds 7-8
  (area 500-2000, intensity, curvature, appear 2400-3200) and nothing beats the
  value the Phase 2 point already had. Extent on MSC is a segmentation problem,
  not an ILP one — stop proposing ILP fixes for it.
- `ns_nodes` = 0 on all 65 runs to date.

## B11 / msctrk9 (2026-11-10) — appear bracketed, ILP CLOSED

**FINAL 01_cells: `msctrk8/runs/a3200_area1000` = `msctrk9/runs/a3200_repro`,
AOGM 534.5** (TE 0.8620, DetF1 0.8761, TRA 0.8909, DET 0.8923, LNK 0.8814,
SEG 0.5685, fp 71 / fn 39 / ns 0 / fn_e 49). Baseline was 1978 -> **-73 %**.
Rounds 7-9 took 567.5 -> 534.5.

- **appear BRACKETED at 3200**: 2800 539.5, 3200 534.5, 3600 556.0. Turnover
  fired on `fn` (39 -> 41), as predicted. **3600/4000/4800 are identical on
  every column** — the solution saturates; the 71 surviving fp sit in chains
  long enough to pay any appear cost, so only real tracks are left to prune.
- **adhesion 10x confirmed at a THIRD operating point** (adh5x 570.0 at both
  appears). 10x-20x stays unexplored BY POLICY (20x breaks ns_nodes).
- **Per-round convergence checks lie here.** msctrk9 alone flags appear=3200 as
  a LOW-edge winner because it only tested 3200 and up. Pass msctrk7+8+9
  manifests TOGETHER -> appear, area and drift_constant all "interior ->
  bracketed". Always use the combined check.
- **SEG ceiling confirmed over 21 runs / 3 rounds** (area 500-2000, intensity,
  curvature, appear 2400-4800, adh 5x/10x): nothing beats 0.5685185647.
  ns_nodes 0 on all 71 runs.
- Final config delta vs Phase 2: `area_weight` 0 -> 1000, `drift_constant`
  -2053 -> -2512, `appear = disappear` 2800 -> 3200. Nothing else.
- **Still gating 02_cells: `max_edge_distance = 35`** (17.4 % of 02's GT edges
  unreachable). Decide BEFORE scoring 02.

## Optimization targets

Primary **AOGM** (lower better) → **`target_effectiveness`** → **Node
Detection F1**. Reported, not selected on: TRA / DET / LNK,
`track_fractions`, SEG.

`matcher = "ctc"`, no threshold key, `metrics = ["ctc", "f1_aogm", "track_overlap"]`.

- `TRA = 1 − AOGM / 4899.5` on 01_cells (2147.0 on 02), so ranking by TRA is
  ranking by AOGM. `collect_sweep.py --metric-set ctc` is therefore already
  ordered correctly, but prints none of the three selection metrics — use
  `logs/msc_seg_sweep/msc_table.py`.
- SEG is secondary: only 18 of 48 frames annotated, some with 2 of ~9 cells.
- Division F1 is **undefined** — zero divisions in either sequence.

## Current best

**`tracking/sweeps/msctrk7/runs/area1000`** — AOGM **539.5**, TE 0.8620,
DetF1 0.8712, TF 0.7892, TRA 0.8899, DET 0.8911, LNK 0.8814, SEG 0.5685.
Supersedes `msctrk6/runs/a2800_adh10x_repro` (AOGM 567.5, TE 0.8523, DetF1
0.8667, TF 0.7813, TRA 0.8842, DET 0.8860, LNK 0.8717, SEG 0.5685) — the
Phase 2 final, whose DET/LNK were recorded as 0.8855/0.8822 in error.
Its directory is `a2800_adh10x_repro`, not `a2800_adh10x`.
fp 78 / fn 41 / ns 0 / fn_e 53 / fp_e 0.  **PHASE 2 CLOSED.**

Margins at the top are noise-level: the top five of msctrk5 share identical TE,
fn, fn_edges and ns, differing only in fp (78-87). 567.5 vs 569.5 is two errors
(0.0004 TRA). a2800_adh10x wins the stated selection order with both axes
bracketed -- it is not meaningfully better than a2400_adh5x.

Baseline was AOGM 1978 / TRA 0.5963 — a **71 % AOGM reduction**. Most of it was
bought in segmentation (1978 -> ~600), the rest by appear/disappear and
adhesion.

```toml
seg_result = "sweeps/mscseg3/runs/ft08_n75"   # cellpose ft 0.8, normalize p[1,75]
flow_result = "flow_base"
drift_distance = [0.0, 0.0]
drift_weight = 100.0 ; drift_constant = -2053.0
area_weight = 0.0 ; area_constant = 0.0
intensity_weight = 0.0 ; intensity_constant = 0.0
curvature_weight = 0.0 ; curvature_constant = 0.0
cohesion_weight = -500.0 ; cohesion_constant = 450.0   # INERT, kept for continuity
adhesion_weight = -1000.0 ; adhesion_constant = 500.0  # the lever
division_weight = 0.0
appear_constant = 2800.0 ; disappear_constant = 2800.0
max_children = 5
divisions = false            # ZERO divisions in both MSC sequences
min_merge_cost = 0.0 ; max_merge_cost = 1.0
max_edge_distance = 35       # see the Phase 3 warning below
size_threshold = 200
```

**The ceiling, from two directions.** 387 of 428 markers matched against a pool
ceiling of 389. Of 413 GT edges, 358 are TP and **zero** were ILP-rejected or
absent from the candidate graph. Linking is optimal given the nodes; 39 of the
41 fn are absent from every union of fragments. Only fp (80) had room, and
appear/adhesion took it from 97 to 80. **Floor ~AOGM 570, reached (567.5).**
Further gains need a different segmenter, not more tuning.

## Status: Phase 2 closed 2026-11-09; Phase 3 DEFERRED

Jennifer stopped the campaign at the end of Phase 2 to run **competitor
comparisons on 01_cells first**. `02_cells` is ingested but must not be
touched. Tooling for the comparison already exists and is generic:
`scripts/07_plotting/competitor_vs_mhat.py` (config-driven bar chart),
`scripts/05_evaluation/{trackmate,ultrack}_to_geff.py` (the TrackMate path
rasterizes 2D outlines into pred_seg.zarr, which MSC needs for the CTC
matcher). Score competitors with the SAME eval config -- matcher "ctc", no
threshold, metrics ["ctc","f1_aogm","track_overlap"] -- under
`01_cells/tracking/<name>/`. **Watch units**: MSC 01 is 0.3 um/px, and a
TrackMate radius in pixels is not the same number in um (that accident
distorted the NC281-sparse comparison).

## Phase 3 warning (held-out 02_cells) -- STILL OPEN

`max_edge_distance = 35` excludes **0 %** of 01's GT edges but **17.4 %** of
02's (31 of 178) -- 02 is a different acquisition: 0.3977 um/px, 30 min/frame,
drift median 16.79 um, max 74.54 um. Decide BEFORE running 02 whether to apply
35 unchanged (strict train-only) or use a GT-free adaptive rule (frame-interval
scaling gives 35 x 30/20 = 52.5 um; or set it from the flow magnitude).
02 `AOGM_0` = 2147.0. Configs built, unsubmitted, under
`scratch_configs/{segmentation,opticalflow}/Fluo-C2DL-MSC/02_cells/`.

## Established principles

- **Segmentation is the lever, not the ILP.** 83.4 % of baseline AOGM is
  fn_nodes; fp_edges, ws_edges and ns_nodes are all **zero**. The solver
  matched 263/428 against a pool ceiling of 281 — within 4.2 pp of everything
  available to it.
- **The CTC matcher tests IoGT > 0.5**, not IoU, so "detectable" means a
  hypothesis covering more than half the GT mask. Over-coverage is free at the
  matching step and only resurfaces as fp_nodes.
- **MSC TRA markers are 55 % of cell area**, so `seg_detectability.py` is a
  valid scorer here (unlike Huh7, where 1 %-of-cell seeds made it blind to the
  real failure).
- **Cellpose's misses are flicker, not invisibility** — scattered across 13 of
  15 tracks, and contrast does not separate found from missed. When it fires,
  median IoGT is 0.968.
- **The cellpose merge tree is inert** (54 merges / 48 frames; union of
  fragments recovers 0 extra cells). The otsu seg is the mirror image: 96 % of
  cells seen, 127 recoverable by merging, but ~59 % coverage per fragment.
- **Zero divisions in both sequences** → `divisions = false`; the baseline's
  `true` only buys spurious division hyperedges.

## Falsified / closed

- **A negative `cellprob_threshold` recovers dim MSC cells — FALSE**, strongly
  and monotonically (`mscseg1` cp2/cp4/cp6: zero-overlap 10.0 % -> 17.3 % ->
  48.1 % -> 65.2 %). Lowering it yields more, smaller masks covering *less*
  total foreground (cp6: 12.8 frags/frame over 3.0 % of the image vs base 9.4
  over 3.9 %) and floods waterz with debris (20 -> 368 merges). NOT cellpose's
  `max_size_fraction` discarding over-merged blobs -- checked, the largest
  fragment anywhere is 2.2 % of the image. MSC is opposite to HeLa and Huh7 on
  this knob. Do not retest below 0.
- **It is ADHESION, not cohesion.** Cohesion is bit-identical at half / 1x /
  2x (AOGM 587.5 on every column) -- its attribute std/mean is 0.08, nearly
  every candidate is a fragment scoring ~1, so no weight can separate anything.
  Adhesion: 0 -> 609.0, 1x -> 587.5, 5x -> 578.5, 10x -> 576.5, 20x -> 609.5,
  40x -> 621.5. It rewards more-agglomerated hypotheses (adhesion = normalized
  next_merge_cost, 1 at the top of the tree, negative weight), which is what
  MSC's under-covered large cells need: fn 42->41, fn_e 55->53, SEG 0.5589->0.5694.
- **NEVER raise adhesion past 10x.** At 20x `ns_nodes` breaks from 0 -- it was
  0 on every run of the entire campaign -- SEG falls 0.5694 -> 0.5500 and
  fn_edges rise 53 -> 65: the solver fuses touching cells, and MaxParents(1)
  cannot undo that at any cost. **fn FALLS while this happens**, so ranking on
  detections alone picks the worst run in the sweep.
- **appear/disappear and adhesion INTERACT.** Adding adhesion moved appear's
  optimum from 2000 to 2400, worth 9 AOGM. Both trade fp against fn, so
  re-check one after changing the other.
- **(superseded) cohesion/adhesion are inert — WITHDRAWN, they are NOT.** Round 1
  judged them inert on AOGM, but every round-1 arm ran at `appear = 50`, the
  wrong regime. At `appear = 1400`, removing them costs **17 AOGM** (616.5 vs
  599.5). The TE signal that contradicted the round-1 verdict (0.7966 vs
  0.8232) was the true reading. **Never rank on AOGM alone, and never judge a
  cost from the wrong operating point.** Their cost std (40 vs drift's 1075)
  did NOT predict this.
- **A flat per-node penalty prunes the fp — FALSE.** p200 603.0, p500 612.5 vs
  599.5. It cuts fp 97 -> 77 but takes real nodes with it (fn 42 -> 45), and fn
  weighs 10x. Same as Huh7 at a flat cost of 2000.
- **A higher `size_threshold` prunes the fp — FALSE.** FPs are small (median
  1026 px vs 3600 matched, GT median 2640) and 36 of 97 are partial pieces of
  annotated cells, but they overlap real cells in size: st800 costs 3 markers
  to save ~30 fp (break-even), st1200 costs 12. Stays at 200.
- **Drift costs needed retuning — FALSE.** The whole drift axis spans under 10
  AOGM against appear/disappear's 72; `--stats-only` had already shown cost
  std 1074.9 in the 400-2000 band with a negative mean. Weak interior max at
  dw75 (re-testing at the right appear in round 2).
- **Normalization upper percentile is the dominant lever, as on Huh7 — FALSE
  as stated.** Real but minor alone: 99->87 buys 10.0 % -> 8.6 % zero-overlap,
  where flow_threshold buys 10.0 % -> 3.5 %. But the two STACK and more than
  add: ft10 alone 0.8808, n87 alone ~0.860, ft10_n87 0.9019.
- **cellprob_threshold has an optimum away from 0 — FALSE, CLOSED.** Bracketed
  on both sides: -2/-4/-6 lose 44/105+ markers (round 1), +1/+2 lose 44/105
  (round 2). Never sweep it again on this dataset.
- **flow_threshold has an interior optimum at 0.8, as on HeLa — FALSE.** Still
  rising at 1.0 (0.8762 -> 0.8785 -> 0.8808). But it is NOT worth chasing: it
  inflates fragments 14.6 -> 27.2 -> 49.1 per frame against ~9 real cells
  (merges 94 -> 427 -> 1419), i.e. +0.005 recall for 3.4x the pool. Recall is
  not the only criterion -- every hypothesis is a node the ILP must reject.
- **`seg_detectability.py` must live on `mhat_dicty` — FALSE.** It exists only
  on `experiments` (checked across all branches), so it is an experiments-only
  eval tool like f1_aogm. Fixed here for 2D on 2026-11-09; 3D output verified
  bit-identical; regression test `tests/test_seg_detectability_rank.py`.

## Phase 0 state (done 2026-11-09)

- `02_cells` ingested and **held out**. It is **0.3977 µm/px and 30 min/frame**,
  not 0.3/20 like 01 — the CTC page's parenthesised setup. Any µm figure for 02
  computed with 0.3 is 1.33x too small.
- Flow `opticalflow/2d/flow_base` regenerated with `channel_order`; same
  parameters as 2026-09-14, not swept.
- `mscseg1` (10 runs) built and validated, **not submitted** — GPU sweeps do not
  go through the watcher; `logs/msc_seg_sweep/submit_mscseg1.sh` from a login node.
- `max_merge_cost` is inert on the cellpose seg (IoGT>.5 = 0.657 at 0.25, 0.5
  and 1.0) and decisive on otsu (0.315 -> 0.568 over the same range).
- cellpose's matched-hypothesis size ratio is 2.05x the TRA marker area, which
  is *correct* (markers are 55 % of the cell), not over-merging.

## Open questions

- Is `appear/disappear` really optimal at 2000? Bracketed by 1400 (599.5) and
  2800 (600.0), but the surface is bumpy — a4000 (595.0) beats a2800 — so these
  are near-ties. msctrk3 resolves 1700/2400.
- Has cohesion/adhesion ever been *searched*? No — only on/off and 3x. msctrk3
  walks cohesion half/double and adhesion up at a2000.
- (closed) Is `flow_threshold` bracketed at 0.8? It was at the HIGH edge in round 1, and
  HeLa's optimum was interior at 0.8 with 0.9/1.0 worse. `mscseg2` tests 0.9/1.0.
- Is the normalize percentile bracketed? `n87` was at the LOW edge; `mscseg2`
  tests 85/80.
- Is cellprob 0 the optimum or just the top of the tested range? `mscseg2`
  tests +1/+2 to bracket it.
- Do flow_threshold and normalization stack? `mscseg2` has ft08_n90, ft08_n87,
  ft09_n87, ft10_n87.
- If the ceiling is still short after round 2: does an over-segmenting otsu arm
  with `spot_sigma` well above 4 plus the merge tree beat it? It already
  reaches 4.0 % zero-overlap but assembles only 56.8 % — the opposite failure,
  and the one MHAT's merge tree exists to fix.
- Where does the normalize percentile turn over? Still improving at 80;
  `mscseg3` walks it to 75/70. Watch `overmrg`/`srP90`, not just recall — a
  percentile low enough to fuse touching cells gains recall while `overmrg`
  stays zero, and MaxParents(1) cannot undo a fusion.
- `ft08_n87` or `ft10_n87` as the Phase 2 operating point? Decided on tracking
  evidence, as two conditions over one point set.
- `size_threshold` is 20 against cells of 2600–9400 px — what does the fragment
  size tail say it should be?
- The baseline's `cohesion_weight = -500 / +500` charges a merged node
  `num_leaves × 250` while a fragment pays 0, i.e. it penalizes merging on a
  dataset whose cells we want whole. MDA231 uses a *positive* weight for this.
- Does the 01 recipe transfer to 02 at all, given 5× the drift and 3× the cell
  size? (Phase 3, gated.)

## Graph attribute statistics

Not yet measured — Phase 2 opens with a `--stats-only` graph build, because an
inherited `drift_weight` made Huh7's whole first ILP round degenerate.
