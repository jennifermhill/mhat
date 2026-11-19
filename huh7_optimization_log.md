# Fluo-C2DL-Huh7 Optimization Log

> **Created 2026-11-18 by migrating the agent memory store into the repo.** This dataset
> was worked on 2026-10-06 and never had a top-level log — the record lived in the agent
> memory files (now deleted) and in `logs/huh7_seg_sweep/NOTES.md` (51 KB),
> `logs/huh7_ssvm/NOTES.md` (15 KB) and `logs/huh7_stardist/NOTES.md` (9 KB).
> **`logs/` is git-ignored**, so those NOTES exist only in the `mhat-cluster` worktree and
> are not in version control or in `Y:\jennifer\mhat`. They remain the raw record — the
> per-run tables are there — but everything load-bearing is restated here so the repo is
> self-sufficient. Paths below are the **current** layout; pre-migration paths from the
> original notes have been translated and are flagged where they appear.

## The dataset

2D+time CTC dataset, `01_cells` / `02_cells`, each **30 frames of 1024×1024 uint8**,
0.65 µm/px, 900 s/frame. Raw at `data/Fluo-C2DL-Huh7/0{1,2}_cells.zarr`, GT at
`ctc/Fluo-C2DL-Huh7/0{1,2}_GT/`. ~31 cells/frame, GT cells ~90 px equivalent diameter
(median area 6451 px), ~20 % of the frame is foreground. `01_GT` has 8 annotated `SEG`
frames and 31 `TRA`; `02_GT` has 5 and 31.

**Every segmentation on this dataset runs on `gpu_a100`** (Jennifer's choice), not the
H-series the MDA231 `_wzfix` set is pinned to. That is deliberate: the GPU-architecture
rule is about consistency *within* one fragment set, and A100 runs were bit-identical
across three runs on two hosts. **Do not "correct" this by citing the MDA231 rule.** The
seg configs carry `gpu_queue = "gpu_a100"` for provenance — a hand-added key, nothing in
`create_seg_hypotheses.py` writes it.

**Metric set — this dataset overrides the repo default.** The targets are the three
Ultrack reports: **Detection F1, TRA, FN detections**, from
`metrics = ["ctc", "f1_aogm", "track_overlap"]` with `matcher = "ctc"` and no threshold.
Division F1 is meaningless here — **the GT holds exactly one division** (5 predicted, all
FP). **Comparison target, averaged over 01 and 02: F1 0.921, TRA 0.924, FN 69.**

**`02_cells` is held out.** Parameters are chosen on 01; the comparison needs exactly one
02 run at the end, and 02 must not be used for selection before that.

## The opening problem — cellpose segments the nucleus, the GT is the whole cell

Baseline run `2026-10-06_10-50-07`: median hypothesis **0.34×** the GT cell area, and only
**31 % of GT cells** had a hypothesis a CTC matcher could pair with — a cap on TRA/DET near
0.31. Agglomeration cannot fix it (~1.16 fragments per GT cell, so there is no
nucleus+cytoplasm pair to merge; the `segmentations` array scores *worse* than `fragments`
because threshold-1.0 fuses neighbors).

## Segmentation campaign (2026-10-06) — four waves, then closed

| wave | best | matchable GT cells | size ratio |
|---|---|---|---|
| baseline | `2026-10-06_10-50-07` | 0.31 | 0.34 |
| huh7seg1 (12 runs) | `cp4_ft08` | 0.62 | 0.61 |
| huh7seg2 (6 runs) | `cp6_ft08_norm95` | 0.72 | 0.71 |
| huh7seg3 (8 runs) | `norm90` | 0.93 | 1.02 |
| **huh7seg4 — CLOSED** | **`huh7seg4_norm87`** | **0.95** (meanIoU 0.758) | 1.22 |

**Operating point: `cellprob_threshold = -6`, `flow_threshold = 0.8`,
`normalize = {percentile = [1.0, 87.0]}`.** Cumulative 0.31 → 0.95 matchable,
meanIoU 0.384 → 0.758.

- **The `flow_threshold` interaction is one-sided and was the wave-1 finding.**
  `flow_threshold = 0.8` alone changes nothing (0.31), but it is worth up to +0.18 along
  the cellprob ladder: lowering cellprob grows masks into irregular shapes the stock flow
  filter discards, so at ft 0.4 the ladder stalls at 0.44 and hypotheses collapse
  35.9 → 23.8/frame, while at ft 0.8 the count holds ~40 and the score keeps climbing.
  Matches the HeLa optimum (cellprob −1.5 / ft 0.8).
- **`flow_threshold = 1.0` is not worth taking** — same score as 0.8 but hypotheses go
  39.4 → 53.8 per frame against ~31 GT cells: pool inflation with no recall gain.
- **The normalization UPPER percentile is the dominant lever**, monotone across
  97/95/93/90 = 0.69/0.72/0.80/0.93, and its value grows with cellprob depth. Mechanism:
  the window top collapses (p97 → 69, p95 → 43, p90 → 15 on uint8), so more dim cytoplasm
  saturates to full brightness.
- **The axis is bracketed at p87**: meanIoU peaks there (0.758) while matchable plateaus
  0.94-0.96 across p80-p87. p85 gains +0.01 matchable (~2.5 cells of 253) at lower meanIoU.
  **A median size ratio of 1.0, as at p90, does not imply good overlap — meanIoU is the
  criterion.**
- **Remaining floor: ~4 % of GT cells unmatchable**, a segmentation ceiling on DET/TRA, not
  a tracking problem.

**Closed axes:** `cellprob` below −6 (−8/−10 score the same, though not bit-identical —
1.45 M voxels differ); the normalization *lower* percentile (p0.1 is bit-identical to p1,
both landing on the uint8 background floor of 1.0); tiled normalization (worse);
`diameter`, measured negative even at the GT median; `flow_threshold` above 0.8.

**`merge_thresholds` is NOT an open knob** — an earlier note said it was, wrongly.
`run_tracking.py` normalizes merge costs min-max over the movie and `nodes_from_fragments`
admits a merge node only if its normalized cost falls in
[`min_merge_cost`, `max_merge_cost`], so the fully agglomerated `segmentations` array is
the top of the tree and the solver never sees it; its blow-up to 4.6× cell size at low
percentiles is cosmetic. `logs/huh7_seg_sweep/score_pool.py` scores the real pool
(fragments + admitted merge nodes) and shows it is **flat in `max_merge_cost` from 0.3 to
1.0** and barely beats fragments alone (0.96/0.761 vs 0.95/0.758). **For almost every GT
cell the best hypothesis is a fragment, so agglomeration is near dead weight here** and
cohesion/adhesion have little to say, as on NC281-sparse.

**`size_threshold`** is a **raw pixel count** (`regionprops.area`, no spacing — positions
are scaled, area is not) applied to every candidate including merge nodes. Recommended
**600-1000**. Fragment sizes are bimodal with a clean valley: specks run 15-200 px (46 of
1286 fragments), real cells start at p5 = 1308 px, and the smallest candidate that actually
wins a GT cell is 1671 px, so anything up to 1600 removes zero matched GT cells. **It will
not fix the FPs** — 23 % of fragments on annotated frames sit mostly outside GT and are
cell-sized (median 2694 px, only 7 of 78 below 1600), the over-coverage of running at size
ratio 1.22, which has to be paid for in the ILP. Script `logs/huh7_seg_sweep/size_tail.py`.

## Tracking

**Graph statistics** (seg `huh7seg4_norm87`, 2D flow, `size_threshold = 1000`): 1766 nodes
(58.9/frame), 5164 simple edges → 27,082 with hyperedges. `drift_dist` mean **20.595** /
std 12.940 (n = 12,470); cohesion 0.967/0.102; adhesion 0.471/0.454; area_diff 0.705/0.489;
intensity_diff 4.521/5.249; curvature 30.365/16.936 (n = 208,834).

- **`drift_weight = 350` / `drift_constant = -2000` is broken here** — mean edge cost
  **+5208** against appear/disappear 50, so nothing links. `drift_dist` is ~20 µm per
  15-minute frame, far larger than the datasets those weights came from. Sane band:
  `constant = -(weight × 20.595 + 1000)`, e.g. weight 100 / constant −3060 → cost mean
  −940, std 1294.
- **Cohesion is unusable** (std/mean 0.11, cost std 196) because nearly every candidate is
  a fragment. Adhesion is the one merge attribute with spread.
- **Curvature has 208k edge pairs — leave it off**; it makes a single solve very slow, and
  any SSVM fit here must set `ablate_curvature = true`.
- `--stats-only` populates the graph cache before returning, so it needs no Gurobi.

**Current operating point: seg `huh7seg4_norm87`, tracking `huh7trk2_norm87_p1000`** —
`drift_weight = 100`, `drift_constant = -3060`, `appear = disappear = 200`, a flat node
cost `cohesion_constant = 1000` with every cost attribute off, `size_threshold = 1000`,
`max_edge_distance = 50`. Official GT: **Detection F1 0.8686** (TP 942 / FP 276 / FN 9),
**TRA 0.9655**, DET 0.9641, LNK 0.9746, SEG 0.7518, AOGM 376, TE 0.9435, TF 0.9446.

**ILP cost tuning is nearly dead on this dataset.** A 12-run sweep over drift weight
(50-200), edge cost mean (−500 to −2000) and appear/disappear (50-1400) moved TRA by
**0.0005 total** and the selected solution by one node. Measured cause: ~1222 nodes /
~1172 edges selected against 951 GT nodes = ~50 tracks averaging ~24 frames, so the ~280 FP
nodes are **long, temporally consistent tracks whose drift statistics match a real cell's**.
No edge-cost shaping separates them, and appear/disappear cannot either — a 24-frame track
amortizes 2 × 1400 against ~23 edges worth −1000 each.

**Closed: a flat per-node cost above 1000.** `cohesion_weight = 0` with
`cohesion_constant = P` gives a pure +P per node. Inert to P = 1000 (±0.0003 TRA); at
P = 2000 it prunes real and spurious tracks at the same rate (fp 253 → 242 but fn 4 → 18,
TRA −0.013).

**Segmentation tightness was the lever, worth +0.005 TRA** — ten times the whole ILP
spread: norm87 (size 1.22) 0.9655, norm90 (1.02) 0.9707, norm93 (0.78) 0.9709 on the
*official* GT. But **norm93's TRA win costs SEG 0.7174 → 0.5887**, and the extended-GT eval
below inverts the ranking entirely, which is why norm87 is the pick.

## Two scoring corrections that matter for any CTC dataset

1. **`CTCMatcher` matches on IoGT > 0.5, not IoU** (`traccuracy/matchers/_ctc.py`,
   `overlap="iogt"`). Over-coverage is free for matching and reappears only as FP nodes —
   norm87 has *perfect* pool coverage (1.00) under IoGT and still tracked worst on the
   official GT.
2. **DET/TRA are matched against the `TRA` markers, which are 69-px seeds here** (against
   6400-px cells), so cell extent barely reaches TRA; it reaches the metrics through **SEG**
   alone. Rank segmentation work on SEG and fp_nodes, not on a matchable/IoU score against
   the SEG masks.

## The FPs are real cells the CTC GT omits — do not filter them

The investigation ran through three readings; the last one is the settled result.

- **Border geometry (`logs/huh7_seg_sweep/fp_provenance.py`).** Reproducing the CTC
  matching and classifying every unmatched object: `dup_on_detected` is **zero** in all
  three runs, killing the split-cell / exclusion-set hypothesis. **70.8 % of FPs touch the
  frame border** (median distance to edge 0 px) against 2.7 % of TPs (median 205 px); FP
  median intensity 6.9 vs TP 40.4; FP median area 2234 px vs 6103. 242 of 253 FPs sit in
  **18 entirely-FP tracks**, up to 25 of 30 frames long, each centered at a frame edge.
- **RETRACTED: the intensity-based split was wrong.** An earlier pass divided the 253 FPs
  into ~143 real / ~110 genuine using the 95th percentile of each object's pixels. The
  truth is ~25 genuine, and **brightness does not separate the classes** — explained FPs
  have median mean-intensity 6.4, genuine 8.6. **Do not infer cell presence from intensity
  statistics on this dataset.**
- **SETTLED by supplementary annotations (`logs/huh7_seg_sweep/fp_vs_supp.py`).** Jennifer
  annotated **289 points on 01** (8-11/frame, at the frame edges), matched as 10 px discs
  at IoGT > 0.5: norm87 **254/276 explained, 22 genuine**; norm90 228/253 (25); norm93
  160/186 (26). **The genuine FP count is 22-26 regardless of segmentation**, i.e. genuine
  precision ~0.98. Not circular — only 89/80/56 % of the added points are detected, so she
  annotated cells the method misses. On 02: 39/246 genuine (84 % explained).

**Jennifer's decision (2026-10-06): do NOT add border or intensity filters.** Ultrack
applies no such treatment, so filtering would make the comparison unfair, and it deletes
tracks of real cells biologists care about. Report the best unfiltered tracking and explain
the FP provenance in the text, while watching that genuine FPs stay low.

**Filter projections, measured and REJECTED** (node-level, post-hoc), kept only as the
record of what was measured: drop objects touching the border → F1 0.9460, FN 31; drop node
intensity < 10 → F1 0.9437, FN 13; drop border-touching **and** intensity < 20 → F1 0.9339,
FN 5 with **no TP lost** (FP 253 → 129). Three of them clear Ultrack's 0.921 with FN far
under 69. Never re-run as a real solve: dropping nodes breaks edges, so TRA would need one,
and the filter belongs in the candidate graph beside `size_threshold` — which is a
`src/mhat/tracking/` change and therefore **`mhat_dicty` work, to be asked about first**.

## Extended GT — select on it, not on the official GT

`experiments/Fluo-C2DL-Huh7/{01,02}_cells/gt/extended/` (before the layout migration this
was a sibling dataset dir, `*_cells_supp/`): the CTC nodes plus Jennifer's point
annotations (289 on 01, 222 on 02) as 10 px discs, built by
`logs/huh7_seg_sweep/build_extended_gt.py`. Point an eval at it with `gt_tracks` / `gt_seg`.

**A supplementary store's topology must not be trusted.** The annotation tool reassigns
existing CTC annotations to new track ids and can drop an original edge — measured:
**105/951 track ids moved on 01 and 1408/1618 on 02**, with 1 dropped edge on 01 (the skip
edge `(312, 499)` bridging frames 9→15) and 2 on 02. So **identify the added points by
position, never by track or node id** (nearest original is 16.7 µm away; all originals
verified present at byte-identical positions), and build the extended graph from all
original nodes and edges verbatim plus only the supplementary edges with an added endpoint,
recomputing `track_id` with `assign_tracklet_ids`. `build_extended_gt.py` does this and
aborts if an original node is missing or has moved, or if two nodes would share a track id
within a frame. **Nothing computed on the official CTC GT is affected by any of this.**

**The extended GT inverts the segmentation ranking**, which is why it decides selection:

| condition | extended F1 | extended TRA | extended AOGM | official F1 | official TRA |
|---|---|---|---|---|---|
| **norm87** (`huh7trk2_norm87_p1000`) | **0.9731** | 0.9628 | 528 | 0.8706 | 0.9655 |
| norm90 | 0.9635 | 0.9454 | 772 | 0.8804 | 0.9707 |
| norm93 | 0.9303 | 0.8830 | 1658 | 0.9057 | 0.9709 |
| 02 `final02_norm87` | 0.9652 | 0.9521 | 1010 | — | — |

norm93's "fewer FPs" is "detects 128 fewer real cells" — extended `fn_nodes` 37 / 61 / 138.
**The official GT rewards missing unannotated cells and must not be used for selection**;
keep it only for the Ultrack comparison. The discs are not outlines, so no extent claim may
rest on them, and SEG deliberately ignores them.

## Final comparison against Ultrack (2026-10-06)

**01+02 average, like-for-like: Detection F1 0.8876 vs 0.921 (−0.033), TRA 0.9548 vs 0.924
(+0.031), FN detections 40.5 vs 69 (−28.5) — two of three beat Ultrack.**
Per split: 01 F1 0.8686 / TRA 0.9655 / FN 9; 02 F1 0.9065 / TRA 0.9442 / FN 72.

02 was run **once**, with every parameter transferred from 01 (seg `huh7seg_final_norm87`
on `gpu_a100`, tracking `huh7final02_norm87`); nothing was tuned there. 02 is the bigger
movie (1618 GT nodes vs 951), which is why the F1 deficit narrowed from −0.050 on 01 alone.
On 02, **96.3 % of FPs touch the frame border vs 17.4 % of TPs** — the same signature as 01,
though not annotation-verified, since the supplementary annotations cover 01 only.

**The gap is entirely FPs.** Backing precision out of Ultrack's triple
(recall = (951−69)/951 = 0.927, precision = F1·R/(2R−F1) = 0.915) implies **~82 FP nodes**:
they have ~3× fewer FPs, we have ~17× fewer FNs. That single difference explains all three
comparisons — F1 weights FP and FN equally so their precision wins it, while AOGM charges
FN ×10, so their 69 FNs cost 690 against our ~253 FPs costing 253.

## Related work recorded elsewhere

- **SSVM fit on this dataset** — `ssvm_results.md` and the SSVM section of CLAUDE.md.
  Headline: `ssvm_reg = 0.1` was the entire apparent deficit (TRA 0.9508 → 0.9653 on the
  0.0261-0.0147 plateau, matching hand-tuned to 2 AOGM errors of 951 GT nodes), but the
  fitted weights lost **linking** when transferred to held-out 02. Raw notes
  `logs/huh7_ssvm/NOTES.md`; measure with `logs/huh7_ssvm/edge_cost_stats.py` (summing the
  per-term stds `report_graph_statistics` prints is wrong — the terms are correlated).
- **StarDist and Cellpose segmentation comparison** (pretrained and fine-tuned StarDist, its
  own `stardist` conda env, standalone SEG/detection scorer; 01 only, 02 not yet run) —
  `logs/huh7_stardist/NOTES.md`.

## Run inventory, formats, and superseded numbers

**Run uids.** Segmentation `huh7seg4_norm87` (01) and `huh7seg_final_norm87` (02, both
`gpu_a100`); 2D flow `opticalflow_2d/2026-10-06_11-55-13` (01) and `2026-10-06_16-29-01`
(02); tracking `huh7trk2_norm87_p1000` (01) and `huh7final02_norm87` (02). Earlier seg
waves are `huh7seg1`…`huh7seg3` with arm labels like `cp4_ft08`, `cp6_ft08_norm95` and
`huh7seg3_norm90`. Build scripts and submitters are in `logs/huh7_seg_sweep/`
(`build_configs*.py`, `build_trk_sweep*.py`, `submit_huh7seg*.sh`,
`submit_huh7_final_02.sh`); ILP round 1 was `scratch_configs/sweeps/huh7trk1_huh7_01.toml`.
Graph cache key for the stats above: `01_cells/4936d0780bcab33a.pkl`.

**Supplementary store format.** `correct_tracks_supp.zarr` is a motile-tracker export: the
geff sits under a **`/tracks` group**, with time scale 1.0 in the export and set to 900.0
when lifted into the extended GT. Positions are world µm, the same scale as
`correct_tracks.zarr`.

**Superseded numbers, recorded so they are not mistaken for current.** The extended-GT
evaluation was computed twice. The **first pass** gave extended F1 norm87 0.9760 / norm90
0.9648 / norm93 0.9307, and extended TRA norm87 0.9631 / norm90 0.9456 / norm93 0.8832.
Those were **corrected** after `build_extended_gt.py` was fixed to rebuild topology from
the original nodes and edges (the supplementary store reshuffles track ids and drops
edges); the corrected values are the ones in the table above — norm87 F1 0.9731 / TRA
0.9628 / AOGM 528. **The selection is unchanged either way: norm87 > norm90 > norm93.**
Likewise `huh7seg3_norm90` with dw 100 / c −3060 / app = dis 200 and cohesion+adhesion off
scored official TRA **0.9705** / SEG 0.7174 and was briefly the recommended point before
the extended-GT eval moved it to norm87.

**Headroom against Ultrack, as of the last sweep.** No `huh7trk2` run beats all three
targets at once: every run beats TRA and FN, and the best F1 is `norm93_p2000` at **0.9135**
against 0.921. The headroom is real — TRA 0.957 there against their 0.924, and up to 68 FNs
allowed — and reaching F1 ≥ 0.921 at that recall (0.972) needs precision ≥ 0.875, i.e.
FP ≤ 132 against its 148, with the flat-node-cost ladder still moving at the edge
(norm93 fp 194 → 186 → 148 at p0 / p1000 / p2000). That ladder was not pushed further
because P = 2000 prunes real tracks on norm87, and because the extended GT then showed
norm93's apparent FP advantage to be missed real cells.

## Open

- `divisions` / `max_children = 5` is worth a look eventually — 5 divisions are predicted
  against the GT's 1, all FP.
- The 02 StarDist comparison has not been run.
