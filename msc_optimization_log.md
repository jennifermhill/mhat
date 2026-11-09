# Fluo-C2DL-MSC — tracking optimization log

## HANDOFF — 2026-11-09, PHASE 2 CLOSED. Phase 3 deferred by Jennifer.

**AOGM 1978 → 567.5. TRA 0.5963 → 0.8842 on `01_cells`.** Segmentation and ILP
are both exhausted; every axis is bracketed or measured flat.

| | |
|---|---|
| **Final 01_cells** | **`tracking/sweeps/msctrk6/runs/a2800_adh10x`** — AOGM **567.5**, TE 0.8523, DetF1 0.8667, TF 0.7813, TRA 0.8842, DET 0.8855, LNK 0.8822, SEG 0.5685, fp 78 / fn 41 / ns 0 / fn_e 53 |
| Final seg | `sweeps/mscseg3/runs/ft08_n75` — recall 0.9089, 16.4 hyp/frame |
| Running now | nothing |
| **Next step** | **competitor comparison on `01_cells`** (Jennifer's call, 2026-11-09) — see below |

**`02_cells` is NOT to be touched.** Jennifer deferred Phase 3 on 2026-11-09 to
run competitor comparisons first. The held-out set stays unused, which also
means the `max_edge_distance` question below is still open and must be settled
*before* any 02 run, not after.

Full parameter block: the "PHASE 2 CLOSED" section at the end of this file.

### Next: comparing MHAT against other trackers on 01_cells

The tooling is generic and already exists — nothing new needs writing:

- `scripts/07_plotting/competitor_vs_mhat.py` — one script renders every
  head-to-head figure; the competitor, metrics, colors and bar order all come
  from a TOML. Values are read from each method's `track_metrics.json`, so a
  re-evaluation is picked up automatically.
- `scripts/05_evaluation/trackmate_to_geff.py` — TrackMate XML → geff. **For
  2D it rasterizes the spot outlines into `pred_seg.zarr`**, which is what lets
  the CTC matcher score it. MSC is 2D, so this path works.
- `scripts/05_evaluation/ultrack_to_geff.py` — Ultrack → geff.
- Existing specs to copy: `configs/evaluation/ultrack_vs_mhat_nk_cells.toml`
  and the NC281-sparse TrackMate ones.

Points worth carrying in from the other datasets:

- **Score every method with the same eval config** — `matcher = "ctc"`, no
  threshold key, `metrics = ["ctc", "f1_aogm", "track_overlap"]` — and put each
  competitor's run under `01_cells/tracking/<name>/` so `competitor_vs_mhat.py`
  finds it the same way.
- **Watch the units.** NC281-sparse's TrackMate comparison was distorted by a
  units accident (35 px read as if it were MHAT's 35 µm limit). MSC 01 is
  0.3 µm/px; a radius in pixels is **not** the same number in µm.
- **Fiji axis order**: on the NC281 zarrs, Fiji swapped channel and Z on
  import. MSC is 2D so this should not arise, but check the hyperstack before
  trusting a detection count.
- Report **AOGM, TE and Detection F1** (the campaign's selection order), with
  TRA/DET/LNK alongside since published CTC numbers are quoted in those.

### ⚠ Still open for whenever Phase 3 happens

`max_edge_distance = 35` was chosen on 01, where it excludes **0 %** of GT
edges (max drift 29.84 µm). **On 02 it would exclude 17.4 %** (31 of 178) —
unreachable in the candidate graph, i.e. ≥31 guaranteed FN edges before the
solver starts. 02 is a different acquisition: **0.3977 µm/px, 30 min/frame**,
drift median 16.79 µm, max 74.54 µm.

| `max_edge_distance` | 35 (01 choice) | 40 | 50 | 60 | 80 |
|---|---|---|---|---|---|
| 02 GT edges unreachable | **31 (17.4 %)** | 19 (10.7 %) | 11 (6.2 %) | 5 (2.8 %) | 0 |

Options: **(a)** apply 35 unchanged — strict train-only selection; **(b)** a
GT-free adaptive rule, e.g. scaling by the recorded frame interval
(35 × 30/20 = **52.5 µm**) or setting it from the optical-flow magnitude once
02's flow exists. (b) is defensible and not an oracle, but **must be chosen
before any 02 score is seen**. The table is descriptive — 02's drift has been
in this log since Phase 0 — and **no 01 parameter was selected using it**.

02 is ingested (`data/Fluo-C2DL-MSC/02_cells.zarr`, `AOGM_0` = 2147.0) and seg
and flow configs are **built and unsubmitted** under
`scratch_configs/{segmentation,opticalflow}/Fluo-C2DL-MSC/02_cells/`. No 02
tracking config exists, deliberately — it needs the decision above first.

### Closed — do not re-sweep

cellpose `cellprob` (bracketed at 0 both sides), `flow_threshold` (held at 0.8;
past it fragments go 14.6 → 49.1/frame for +0.005 recall), `normalize`
percentile (plateau 75–70); `drift_weight`/`drift_constant` (flat 50–200 at
every appear); `cohesion` (bit-identical at half/1×/2× — std/mean 0.08); the
flat per-node penalty; `size_threshold` (stays 200). **Never raise adhesion
past 10×** — at 20× `ns_nodes` breaks from 0, SEG falls, fn_edges rise, and fn
*falls*, so ranking on detections picks the worst run.

---

## Setup

2D CTC dataset, two sequences of 48 frames, **0.3 µm/px, 1200 s/frame**. Rat
mesenchymal stem cells: few per frame, but each large, elongated, irregular and
non-convex. Historically one of the lowest-scoring CTC datasets.

Raw `data/Fluo-C2DL-MSC/01_cells.zarr` `(48, 1, 832, 992)` uint16, with a
~3000-count camera offset — background sits at ~7.4k, p99 is 13056, and the max
is 54016, so **all the signal is in the far tail** and any absolute threshold is
unstable across the movie.

Output dir `experiments/Fluo-C2DL-MSC/01_cells/`. CTC source (never modify)
`ctc/Fluo-C2DL-MSC/`.

### Ground truth

| | 01 (train) | 02 (held out) |
|---|---|---|
| tracks / nodes / edges | 15 / 428 / 413 | 10 / 188 / 178 |
| **divisions** | **0** | **0** |
| cells per frame | 8.9 | 3.9 |
| **pixel size** | **0.3 µm** | **0.3977 µm** |
| **frame interval** | **20 min** | **30 min** |
| GT cell area, median | 2640 px (17.4 µm diam.) | 7250 px (38.2 µm diam.) |
| drift median / p90 / max | 2.64 / 8.36 / **29.84** µm | 16.79 / 41.46 / **74.54** µm |
| drift rate, median | 0.132 µm/min | 0.560 µm/min |
| image | 832 × 992 | 782 × 1200 |
| `SEG` frames annotated | 18 / 48 | 33 / 48 |
| `AOGM_0` (TRA normalizer) | **4899.5** | 2147.0 |

> **The two sequences were acquired differently.** The CTC page lists
> "Pixel size (microns): 0.3 x 0.3 (0.3977 x 0.3977)" and "Time step (min):
> 20 (30)"; the TIFF resolution tags confirm the parenthesised set belongs to
> 02. This was missed in the first pass of the campaign plan, which assumed
> 0.3 µm / 20 min for both and so understated 02's drift (12.66 µm claimed vs
> **16.79 µm** actual median, 56.23 vs **74.54** max). Corrected 2026-11-09 at
> ingest. Anything quoting 02 in µm from before that is wrong by 1.33×.

**Both sequences have zero divisions** — every `man_track.txt` parent is 0. So
`divisions = false`, Division F1 is undefined, and the whole error budget lives
in detections, appear/disappear and link costs.

**02 is a substantially different movie**, not a second sample of the same one:
a different objective and frame rate, **6.4× the median drift in µm** (4.2× as
a rate), 2.2× the cell diameter, half the cell count, and far brighter (p99
52224 vs 13056). Expect the 01 recipe to transfer imperfectly; that is a
result to report, not to tune away. In particular **`max_edge_distance` chosen
to cover 01's 29.8 µm tail is well under 02's 74.5 µm maximum** — the single
most likely transfer failure.

TRA marker size: the `TRA` masks are **55 % of the full cell area** (median
ratio 0.548 over 112 cells, p25 0.406 / p75 0.723, measured against the `SEG`
masks). Not the tiny seeds that made `seg_detectability.py` the wrong scorer on
Huh7 — here it is the right one.

### Metric choice

Selection order: **AOGM** (primary, lower better) → **`target_effectiveness`
(TE)** → **Node Detection F1**. Reported but not selected on: TRA / DET / LNK,
`track_fractions`, SEG.

`matcher = "ctc"`, **no threshold key**,
`metrics = ["ctc", "f1_aogm", "track_overlap"]`.

- **SEG is secondary only** — 18 of 48 frames annotated, some with 2 of ~9
  cells, so its variance is high.
- **Division F1 is not applicable** (zero divisions).
- **AOGM and TRA rank identically**: `TRA = 1 − AOGM / 4899.5` on 01_cells,
  verified to 16 digits against the baseline. So `collect_sweep.py
  --metric-set ctc`, which sorts by TRA, already sorts by AOGM.
- That metric set prints none of AOGM, TE or Detection F1 — use
  `logs/msc_seg_sweep/msc_table.py` for the three selection columns.

---

## B0: the baseline, and why it decided the campaign

`tracking/2d_validation` (2026-09-14) on seg `2026-09-14_17-24-05` (cellpose,
**empty `cellpose_params`**, i.e. all defaults) + 2D flow `2026-09-14_17-26-40`.
Eval `ctc_ctc_2026-09-14_17-31-18`.

**AOGM 1978.0** · TRA 0.5963 · DET 0.6051 · LNK 0.5351 · SEG 0.4515
fp_nodes 40 · fn_nodes 165 · ns_nodes 0 · fp_edges 0 · fn_edges 192 · ws_edges 0

### Where the 1978 comes from

| error | count | weight | AOGM | share |
|---|---|---|---|---|
| fn_nodes | 165 | 10 | 1650.0 | **83.4 %** |
| fn_edges | 192 | 1.5 | 288.0 | 14.6 % |
| fp_nodes | 40 | 1 | 40.0 | 2.0 % |
| ns_nodes / fp_edges / ws_edges | 0 | — | 0.0 | 0 % |

**The solver makes no wrong links at all.** It is not mis-tracking; it has
nothing to track.

### The segmentation ceiling

The CTC matcher accepts a prediction at **IoGT > 0.5** (intersection over the
*ground truth* area — traccuracy `matchers/_ctc.py`, `overlap="iogt"`), so
"detectable at all" is "some hypothesis covers more than half the GT mask".

| seg | fragments/frame | single frag IoGT>0.5 | union of frags | recoverable by merging | zero overlap |
|---|---|---|---|---|---|
| `…17-24-05` cellpose | 7 | **281/428 (65.7 %)** | 281/428 (65.7 %) | **0** | **141/428 (32.9 %)** |
| `…17-21-06` otsu | 38 | 120/428 (28.0 %) | 247/428 (57.7 %) | 127 | 17/428 (4.0 %) |

The run matched **263/428 (61.4 %)** against a ceiling of 281. **The ILP is
within 18 nodes — 4.2 pp — of everything the segmentation offers**, so cost
tuning alone cannot buy more than ~4 points of DET.

### Two further findings

- **The cellpose misses are flicker, not invisibility.** They are scattered
  across 13 of 15 GT tracks (tracks 1/3/4/7/12/13 each lose 10–27 frames
  intermittently; only tracks 15 and 16 are wholly missed), and contrast barely
  separates found from missed — median p90-minus-background 7936 for found vs
  5376 for missed, with the missed p75 at 10368 overlapping the found
  distribution. Cellpose is dropping cells it can plainly see. When it fires it
  is near-perfect: median IoGT 0.968.
- **The merge tree is inert on the cellpose seg**: 54 merges across 48 frames
  (`create_multihypo_graph.py:329` notes cellpose yields none on 30 of the 48
  MSC frames), and the union of all overlapping fragments recovers **zero**
  extra cells. MHAT's multi-hypothesis machinery currently has nothing to work
  with here. The otsu seg is the opposite: it sees 96 % of cells and 127 of
  them are assemblable by merging, but each fragment covers only ~59 % of a
  cell.

**Conclusion: segmentation is the lever.** Reproduce all of the above with
`python logs/msc_seg_sweep/baseline_analysis.py`.

### Caveats on the baseline number itself

Everything MSC on disk predates the current code and is not reproducible with
it:

- the seg configs carry `neighborhood = [[0,1],[1,0]]`, the pre-2026-09-17
  x-first convention that `check_waterz_neighborhood` now hard-fails;
- the flow store has no `channel_order` marker, so current code reverses it on
  read with a `UserWarning`;
- every config uses the pre-migration `input_base_dir` / `experiment` /
  `dataset` keys that `Dataset.from_config` now raises on.

So B0 is the historical reference, and Phase 0 re-baselines on the fixed
convention before any arm is compared against it.

---

## Phase 0 — foundations (2026-11-09)

### `02_cells` ingested, and an acquisition correction

`scripts/ctc_to_zarr.py` on `ctc/Fluo-C2DL-MSC/02` →
`data/Fluo-C2DL-MSC/02_cells.zarr`, `(48, 1, 782, 1200)` uint16.

The TIFF resolution tags report **0.3977 µm/px**, not 0.3. The CTC page lists
"Pixel size (microns): 0.3 x 0.3 (0.3977 x 0.3977)" and "Time step (min):
20 (30)" — a single dataset with two acquisition setups, and the tags identify
02 as the parenthesised one. So 02 was written with `--time-scale 1800`
(30 min), and every µm figure for 02 is 1.33× what a 0.3 µm/px assumption
gives. The first pass of the campaign plan made that assumption; the table
above is corrected.

Held out from here. **Do not touch `02_cells` again until Phase 3 is approved.**

### Flow regenerated

`opticalflow/2d/flow_base` — same Farneback parameters as the 2026-09-14 run,
re-run only so the store carries `channel_order = ["y", "x"]` instead of
relying on the legacy x-first read path. `completed = true`. Config
`scratch_configs/opticalflow/Fluo-C2DL-MSC/01_cells/flow_base.toml`.

Not swept, deliberately: on 01 the median GT drift is 2.64 µm against a
~17.4 µm cell diameter (`frac_links_over_1_diameter = 0.0097`), so there is
very little for flow correction to fix. Revisit only if the GT drift
diagnostics say otherwise.

### Candidate-pool baseline on the IoGT criterion

`logs/msc_seg_sweep/score_pool.py`, scored against the **dense TRA** masks (48
frames, 428 cells) rather than the 18 sparse SEG frames, at three
`max_merge_cost` values:

| seg | maxc | meanIoU | IoU>.5 | meanIoGT | **IoGT>.5** | **zero** | size | n/frm |
|---|---|---|---|---|---|---|---|---|
| `…17-24-05` cellpose | 0.25 | 0.308 | 0.276 | 0.643 | 0.657 | 32.9 % | 2.05 | 7.9 |
| | 0.5 | 0.308 | 0.276 | 0.643 | 0.657 | 32.9 % | 2.05 | 8.2 |
| | 1.0 | 0.308 | 0.276 | 0.643 | **0.657** | **32.9 %** | 2.05 | 8.9 |
| `…17-21-06` otsu | 0.25 | 0.365 | 0.271 | 0.409 | 0.315 | 4.0 % | 0.42 | 62.8 |
| | 0.5 | 0.449 | 0.467 | 0.516 | 0.528 | 4.0 % | 0.59 | 72.6 |
| | 1.0 | 0.462 | 0.505 | 0.537 | **0.568** | **4.0 %** | 0.65 | 74.4 |

Reproduces the 65.7 % / 32.9 % ceiling from `baseline_analysis.py` exactly.
Three things worth carrying forward:

- **`max_merge_cost` does nothing on the cellpose seg** (0.657 at every value)
  — its merge tree is inert, as the 54-merge count implied. On otsu it is the
  whole story: IoGT>.5 climbs 0.315 → 0.568 from maxc 0.25 → 1.0.
- **cellpose's size ratio is 2.05**, i.e. the matched hypothesis is ~2× the TRA
  marker area. That is right, not over-merged: the markers are 55 % of the
  cell, so a correct full-cell mask should score ~1.8.
- **otsu is the mirror image of cellpose** — 4 % blind vs 32.9 %, but size
  ratio 0.65 and only 56.8 % over the IoGT bar even with the full merge tree.
  It sees the cells and cannot assemble them; cellpose assembles perfectly and
  cannot see them. That is the round-2 fork.

---

## B1 / `mscseg1` — segmentation round 1 (built 2026-11-09, NOT yet submitted)

Spec `scratch_configs/sweeps/mscseg1_msc_01.toml`, 10 runs, submitted with
`logs/msc_seg_sweep/submit_mscseg1.sh` from a login node. Configs already
written to `…/segmentation/sweeps/mscseg1/seg_configs/` by a `--dry-run`
(validation passed).

**Hypothesis:** "cellpose's 141 blind cells are a normalization artifact. MSC's
background sits at ~7.4k with p99 at 13056 and a max of 54016, so the default
normalize percentile [1, 99] spends the dynamic range on the bright cell cores
and leaves the dimmer bodies just above background. Lowering the upper
percentile saturates the cores, lifts the bodies, and the flicker stops."

This is the lever that decided the Huh7 campaign (interior optimum p[1, 87]) on
the same cellpose-SAM code path.

| axis | key | values |
|---|---|---|
| A | `normalize.percentile` upper | 99 (`base`), 97, 95, 90, 87 |
| B | `cellprob_threshold` | 0 (`base`), −2, −4, −6 |
| C | `flow_threshold` | 0.4 (`base`), 0.6, 0.8 |

One axis at a time from the shared centre `base`, which is **also the
segmentation re-baseline on the fixed waterz convention** — the 2026-09-14 runs
used `neighborhood = [[0,1],[1,0]]` and are not reproducible, so `base`, not
`2026-09-14_17-24-05`, is what every arm is compared against.

`diameter` is deliberately not swept (cellpose 4.2.1.1 is the scale-tolerant
SAM model; Huh7 measured it negative at 60 and at the GT median). Round-2
candidate only.

All 10 runs pinned to `gpu_a100` — cellpose fragments reproduce only within one
GPU architecture.

**Submitted** 2026-11-09, LSF 155300507–155300527.

**Verdict:** pending results.

### B1 results (2026-11-09) — `flow_threshold` is the lever, not normalization

All 10 segmentations completed on the fixed convention (`completed = true`,
`waterz_convention` present). **All 10 detectability jobs failed** — see the
tooling note below — so these are scored with
`logs/msc_seg_sweep/score_pool.py` against the dense TRA masks, at
`max_merge_cost = 1.0`.

| run | change | meanIoU | IoU>.5 | meanIoGT | **IoGT>.5** | **zero** | size | n/frm | merges |
|---|---|---|---|---|---|---|---|---|---|
| *old `…17-24-05`* | *(not comparable)* | *0.308* | *0.276* | *0.643* | *0.657* | *32.9 %* | *2.05* | *8.9* | *54* |
| `base` | — | 0.502 | 0.598 | 0.772 | 0.843 | 10.0 % | 1.38 | 9.8 | 20 |
| `n97` | norm p97 | 0.505 | 0.600 | 0.777 | 0.855 | 9.8 % | 1.38 | 9.7 | 18 |
| `n95` | norm p95 | 0.507 | 0.598 | 0.782 | 0.855 | 9.3 % | 1.38 | 9.7 | 18 |
| `n90` | norm p90 | 0.510 | 0.600 | 0.788 | 0.860 | 8.9 % | 1.39 | 9.8 | 17 |
| `n87` | norm p87 | 0.510 | 0.600 | 0.790 | 0.860 | **8.6 %** | 1.39 | 9.9 | 18 |
| `cp2` | cellprob −2 | 0.399 | 0.374 | 0.771 | 0.801 | 17.3 % | 1.86 | 9.3 | 34 |
| `cp4` | cellprob −4 | 0.230 | 0.201 | 0.497 | 0.502 | 48.1 % | 2.13 | 11.5 | 139 |
| `cp6` | cellprob −6 | 0.153 | 0.145 | 0.326 | 0.327 | 65.2 % | 2.06 | 20.5 | 368 |
| `ft06` | flow_thr 0.6 | 0.523 | 0.614 | 0.803 | 0.869 | 4.7 % | 1.36 | 11.8 | 37 |
| **`ft08`** | **flow_thr 0.8** | **0.528** | **0.617** | **0.810** | **0.876** | **3.5 %** | **1.35** | **16.6** | **94** |

**Hypothesis (axis A): "lowering the normalize upper percentile stops the
flicker, as on Huh7." — supported but minor.** The axis is monotone in the
predicted direction and every point beats `base`, but the whole range buys
only 10.0 % → 8.6 % zero-overlap and +0.017 IoGT>.5. It is not the lever here.
**`n87` is at the low edge** — the axis is not bracketed.

**Hypothesis (axis B): "a negative cellprob_threshold recovers dim cells." —
falsified, strongly and monotonically.** Every step down is worse:
zero-overlap 10.0 % → 17.3 % → 48.1 % → 65.2 %. At `cp6` two thirds of GT
cells have no overlap with any hypothesis at all. The mechanism is *not*
cellpose's `max_size_fraction = 0.4` discarding over-merged blobs — I checked,
the largest fragment anywhere is 18 460 px, 2.2 % of the image. What actually
happens is that lowering cellprob yields **more, smaller masks covering less
total foreground** (`cp6`: 12.8 fragments/frame over 3.0 % of the image, vs
`base` 9.4 over 3.9 %), and the merge count explodes (20 → 368) as waterz is
handed the debris. MSC is the opposite of HeLa and Huh7 on this knob. **The
axis is bracketed only on one side**: `base` (0) is the best tested value and
sits at the top of the range, so a positive cellprob is untested.

**Hypothesis (axis C): none stated — `flow_threshold` was the third axis by
analogy with HeLa. It is the lever.** `ft08` cuts zero-overlap to **3.5 %**,
a 10× reduction on the old seg and 3× on `base`, and takes IoGT>.5 to 0.876.
It also raises the hypothesis pool (16.6/frame vs 9.8) and the merge count
(94 vs 20), so it gives MHAT's merge tree something to work with for the first
time on this dataset. **`ft08` is at the high edge of the axis — not
bracketed.** HeLa's optimum was interior at 0.8 with 0.9 and 1.0 worse, so do
not assume it transfers.

**Verdict: supported for C, supported-but-minor for A, falsified for B.**
Round-1 winner **`ft08`**, with the real ceiling now **0.876 IoGT>.5** against
the baseline run's 61.4 % matched. Two of three axes are unbracketed, so round
2 extends them before anything is combined.

> **Note on the old segmentation.** `base` and `2026-09-14_17-24-05` are both
> "cellpose with defaults" yet differ substantially (9.4 vs 7.8 fragments per
> frame, 3.9 % vs 4.5 % foreground, IoGT>.5 0.843 vs 0.657). Three things
> changed at once — the waterz convention, the GPU (`base` is pinned to
> `gpu_a100`, the old run's queue is unrecorded), and `base` states
> `normalize.percentile = [1, 99]` explicitly where the old config left
> `cellpose_params` empty. Which of them accounts for the gap is **not
> determined**, and is not worth determining: the old run is not reproducible
> under current code either way. **`base` is the reference for this campaign**;
> the old row is in the table in italics for continuity only, and no
> conclusion rests on the difference.

> **Tooling: `seg_detectability.py` cannot score 2D data.**
> `src/mhat/evaluation/seg_detectability.py:195` does `Z, Y, X =
> frag_frame.shape` and raises `ValueError: not enough values to unpack
> (expected 3, got 2)`. All 10 det jobs (155300508–155300527) died this way in
> ~7 s; the collect job has nothing to read. The seg jobs are unaffected. Every
> prior user of this script (DRO, NC281) is 3D, so it has never met a 2D frame.
> `score_pool.py` covers the need here and scores the criterion the CTC matcher
> actually uses, so round 1 is not blocked. **Fixing it is a `src/mhat/**`
> change and therefore belongs on `mhat_dicty`, not `experiments`** — left for
> Jennifer to decide.

---

## Tooling fix: `seg_detectability.py` now scores 2D (2026-11-09)

The round-1 note said this belonged on `mhat_dicty`. **That was wrong** —
`seg_detectability.py` exists *only* on `experiments` (confirmed with
`git ls-tree` across `mhat_dicty`, `claude-pipeline`, `measure-camp`, `main`:
zero files on each). It is an experiments-only evaluation tool like
`f1_aogm`, not trunk code, so the "core changes go on the trunk" rule does not
bind it and it was fixed here.

Four separate rank assumptions broke it on 2D, not one:

| site | was | now |
|---|---|---|
| `coordinate_sums:195` | `Z, Y, X = frag_frame.shape` | leading axis + `meshgrid` over the trailing ones, `sums` is `(frame.ndim, n_ids)` |
| `voxel_scale` | returned `(1.0, 1.0, 1.0)` and bailed unless `len(spatial) == 3` | one entry per spatial axis, rank from `fragments.ndim - 1` |
| `frame_detectability` | `scale=(1.0, 1.0, 1.0)` default | `scale=None` → unit spacing at the frame's own rank |
| merge loop | `zero = np.zeros(3)` for a missing child | `np.zeros(frag_frame.ndim)` |

Rank is derived everywhere (`frag_frame.ndim`, `fragments.ndim - 1`), never
passed — the 2D design rule in CLAUDE.md. The printed axis label follows the
rank too.

Verified:

- **3D is bit-identical.** `coordinate_sums` on a random `(4, 7, 5)` label
  volume equals the original algorithm exactly (`np.array_equal` → True), so no
  DRO or NC281 number moves.
- **2D centroids are right** on a hand-built frame (label at `(1,2)` → centroid
  `(1.0, 2.0)`; label split across `(3,0)` and `(3,4)` → `(3.0, 2.0)`).
- **End to end on MSC**: reads `voxel scale (y, x) = (0.3, 0.3)` and reports
  recall **0.8435** for `base` — against `score_pool.py`'s independently
  computed IoGT>.5 of **0.843** on the same run. Two implementations of the
  same criterion agree.

This is the kind of bug the testing policy asks for a regression test on —
an axis/indexing error that returns a plausible wrong centroid rather than
crashing, once the crash is fixed. Test added (see below).

Unrelated pre-existing wart, not fixed: the docstring and `--baseline` help say
`detectability.json`, but the writer puts it in a `detectability/` **directory**
(`<run>/detectability/detectability.json`). `--baseline` therefore needs the
full inner path.

### What it adds over `score_pool.py`

Per-marker gains and losses against a reference run, which a pooled fraction
cannot show. `ft08` vs `base`: **+14 / −0** — a strictly dominant improvement,
no cells traded away. Also 0 collisions, 0 over-merged, median candidate
centroid offset 2.79 µm, and 67 of 428 markers absent from every union of
fragments with **0** rescuable by the merge tree (a segmentation problem, not a
filter problem).

---

## B2 / `mscseg2` — segmentation round 2 (2026-11-09)

11 runs, LSF submitted by Jennifer. All 11 segmentations completed **and all 11
detectability jobs succeeded** — they ran after the 2D fix landed and picked it
up, so this round has the full scorer.

`collect_seg_sweep.py`, sorted by recall; `+/−` are per-marker against
`ft08_repro`:

| run | change | overmrg | srP90 | collided | off_med µm | **recall** | miss | + | − |
|---|---|---|---|---|---|---|---|---|---|
| **`ft10_n87`** | **ft 1.0 + p87** | 0.0 % | 2.55 | 0 | 2.98 | **0.9019** | **42** | **+11** | **0** |
| `ft09_n87` | ft 0.9 + p87 | 0.0 % | 2.55 | 0 | 2.96 | 0.8972 | 44 | +9 | 0 |
| `ft08_n90` | ft 0.8 + p90 | 0.0 % | 2.54 | 0 | 2.95 | 0.8949 | 45 | +8 | 0 |
| `ft08_n87` | ft 0.8 + p87 | 0.0 % | 2.55 | 0 | 2.95 | 0.8949 | 45 | +8 | 0 |
| `ft10` | ft 1.0 | 0.0 % | 2.50 | 0 | 2.83 | 0.8808 | 51 | +2 | 0 |
| `ft09` | ft 0.9 | 0.0 % | 2.50 | 0 | 2.83 | 0.8785 | 52 | +1 | 0 |
| `ft08_repro` | = round-1 winner | 0.0 % | 2.50 | 0 | 2.83 | 0.8762 | 53 | 0 | 0 |
| `n80` | norm p80 | 0.0 % | 2.59 | 0 | 2.71 | 0.8668 | 57 | +9 | −13 |
| `n85` | norm p85 | 0.0 % | 2.57 | 0 | 2.92 | 0.8621 | 59 | +7 | −13 |
| `cpp1` | cellprob +1 | 0.0 % | 2.21 | 0 | 2.18 | 0.7734 | 97 | 0 | −44 |
| `cpp2` | cellprob +2 | 0.0 % | 1.90 | 0 | 1.76 | 0.6308 | 158 | 0 | −105 |

**`ft08_repro` reproduces `ft08` exactly** (0.8762, 53 misses, +0/−0) — cellpose
fragments are reproducible run to run on the same GPU queue, as assumed.

**Hypothesis "cellprob 0 is the optimum, not just the top of the tested
range" — supported, and the axis is now CLOSED.** Positive is harmful as
steeply as negative was: `cpp1` −44 markers, `cpp2` −105. Combined with round
1 (−2 → 17.3 %, −4 → 48.1 %, −6 → 65.2 % blind), cellprob is bracketed on both
sides at 0. Note `cpp1`/`cpp2` give *tighter* candidates (srP90 2.21/1.90,
off_med 2.18/1.76) — they are not over-merging, they are simply finding far
fewer cells. **Do not sweep cellprob again.**

**Hypothesis "flow_threshold is bracketed at 0.8" — falsified; it is still
rising at 1.0.** 0.8 → 0.9 → 1.0 gives 0.8762 → 0.8785 → 0.8808, monotone,
+1 and +2 markers per step, no losses. HeLa's interior optimum at 0.8 did
**not** transfer. Still at the high edge, but the steps are small.

**Hypothesis "the normalize percentile is bracketed at 87" — falsified; still
improving at 80.** 0.860 (p87, round 1) → 0.8621 (p85) → 0.8668 (p80). Still
at the low edge.

**Hypothesis "flow_threshold and normalization stack" — supported, and they
more than stack.** `ft10` alone 0.8808, `n87` alone ~0.860, `ft10_n87`
**0.9019** — better than either, and +11/−0 against `ft08_repro`. Every
combination arm gains markers and loses none.

**Verdict: round-2 winner `ft10_n87`, recall 0.9019, 42 of 428 markers
missed.** Against the campaign start that is 141 blind cells → 42 missed, and
against `base` (10.0 % zero-overlap) the pool ceiling has gone 0.843 → 0.9019.
Two axes remain at an edge, so round 3 pushes both and recombines.

### The recall table hides a cost: `flow_threshold` inflates the candidate pool

`score_pool.py` agrees with `seg_detectability.py` to three decimals on every
`mscseg2` run (ft08 0.876/0.8762, ft09 0.879/0.8785, ft10 0.881/0.8808,
ft10_n87 0.902/0.9019) — but it also reports pool size, and that is where the
flow_threshold arms are expensive:

| run | fragments/frame | merges | pool/frame | zero-overlap | recall |
|---|---|---|---|---|---|
| `base` | 9.4 | 20 | 9.8 | 10.0 % | 0.8435 |
| `ft08` | 14.6 | 94 | 16.6 | 3.5 % | 0.8762 |
| `ft09` | 27.2 | 427 | 36.1 | 3.3 % | 0.8785 |
| `ft10` | 49.1 | 1419 | 78.6 | 3.3 % | 0.8808 |
| **`ft08_n87`** | **14.4** | **94** | **16.4** | **2.8 %** | **0.8949** |
| `ft09_n87` | 23.7 | 337 | 30.7 | 2.6 % | 0.8972 |
| `ft10_n87` | 37.9 | 950 | 57.7 | **2.3 %** | **0.9019** |

There are ~9 real cells per frame. `ft10` puts **49 fragments** on each one of
them — a 5.4× over-segmentation — and the growth is in *fragments*, not merges:
raising `flow_threshold` relaxes cellpose's flow-consistency check, so masks it
would otherwise reject are kept. Past 0.8 that buys very little: 0.8 → 1.0 is
**+0.005 recall for 3.4× the fragments**, and `ft10_n87` costs 3.5× the pool of
`ft08_n87` for +0.007.

That matters for Phase 2 in a way recall alone does not show. Every extra
hypothesis is a candidate node the ILP must reject; the baseline's error was
83 % FN against only 2 % FP, but it was choosing from 9.8 candidates per frame,
not 57.7. A bigger pool also means a bigger graph and a slower solve.

**So the segmentation choice is not settled by recall alone, and it should not
be settled by guesswork either.** `ft08_n87` and `ft10_n87` go into the Phase 2
tracking sweep as two `seg_result` conditions with an identical point set, and
the operating point is chosen on tracking evidence. That is legitimate here —
`01_cells` is the train split — and it is what Huh7's `huh7trk2` did with its
three segmentations.

Normalization, by contrast, is **free in pool terms**: `n80` sits at 9.8
hypotheses/frame, the same as `base`, and `ft08_n87` at 14.4 fragments vs
`ft08`'s 14.6. So the percentile axis is worth pushing further and the
flow_threshold axis is not, even though both were still improving.

**Round 3 therefore extends only the cheap axis** (percentile below 80, held at
`flow_threshold = 0.8`) and stops chasing flow_threshold above 1.0.

---

## B3 / `mscseg3` — segmentation round 3 (2026-11-09)

8 runs, LSF 155301964–155301979. All 8 seg + all 8 det clean.
`ft08_n87_repro` returns **0.8949 / 45 misses / +0 / −0**, reproducing
`mscseg2` exactly for the second time.

| run | recall | miss | + | − | overmrg | srP90 | off_med µm | IoGT>.5 | zero | pool/frm |
|---|---|---|---|---|---|---|---|---|---|---|
| **`ft08_n75`** | **0.9089** | **39** | +7 | −1 | 0.0 % | 2.59 | 2.75 | **0.909** | 3.3 % | **16.4** |
| `ft08_n70` | 0.9089 | 39 | +8 | −2 | 0.0 % | 2.63 | 2.79 | 0.909 | 2.8 % | 16.1 |
| `ft09_n80` | 0.8995 | 43 | +4 | −2 | 0.0 % | 2.56 | 2.84 | 0.900 | 2.3 % | 30.4 |
| `ft08_n85` | 0.8972 | 44 | +1 | 0 | 0.0 % | 2.57 | 2.95 | 0.897 | 2.8 % | 16.2 |
| `ft08_n80` | 0.8972 | 44 | +3 | −2 | 0.0 % | 2.57 | 2.83 | 0.897 | 3.0 % | 16.0 |
| `ft08_n87_repro` | 0.8949 | 45 | 0 | 0 | 0.0 % | 2.55 | 2.95 | 0.895 | 2.8 % | 16.4 |
| `n75` | 0.8715 | 55 | +5 | −15 | 0.0 % | 2.61 | 2.71 | 0.871 | 8.4 % | 9.8 |
| `n70` | 0.8715 | 55 | +8 | −18 | 0.0 % | 2.63 | 2.69 | 0.871 | 8.4 % | 9.8 |

**Hypothesis "the percentile keeps improving below 80" — supported to 75, then
it plateaus.** `ft08_n75` and `ft08_n70` are tied at 0.9089 / 39 misses, and
the solo arms `n75` and `n70` are likewise tied at 0.8715. 80 is clearly worse
(0.8972), so the optimum is a **plateau at 75–70 and the axis is bracketed
from above**. Below 70 is untested, but both the candidate-tightness columns
drift the wrong way across the plateau (srP90 2.59 → 2.63, off_med 2.75 →
2.79) and `n70` trades 2 markers away where `n75` trades 1, so there is no
reason to keep walking.

**The fusion risk I flagged did not materialize.** `overmrg` is **0.0 %** and
`collided` **0** on every arm, at every percentile down to 70. Saturating more
of the histogram recovered dim cell bodies without fusing touching cells.

**`ft08_n75` is the operating point, and it settles the Phase 2 question.**

| | recall | IoGT>.5 | zero | pool/frame |
|---|---|---|---|---|
| `ft10_n87` (round-2 pure-recall winner) | 0.9019 | 0.902 | **2.3 %** | 57.7 |
| **`ft08_n75`** | **0.9089** | **0.909** | 3.3 % | **16.4** |

`ft08_n75` **dominates** it — higher recall at 3.5× less pool — so Phase 2
needs one segmentation condition, not the two I planned. The two-condition
plan was the right call when the choice looked like a trade; it isn't one.

> **A correction to my own ranking rule.** I said to rank on zero-overlap
> first and IoGT>.5 second. Those two disagree here: `ft10_n87` touches more
> cells with *something* (2.3 % vs 3.3 % zero) while `ft08_n75` gets more of
> them *over the 0.5 bar*. **IoGT>.5 is the criterion that maps to DET/TRA** —
> it is literally what `CTCMatcher` tests. Zero-overlap was a good proxy while
> the gap was enormous (32.9 % → 3 %); now that it is small, it is a secondary
> diagnostic and recall decides.

### Segmentation summary: 0.657 → 0.909

| stage | seg | recall / IoGT>.5 | zero | pool/frm |
|---|---|---|---|---|
| campaign start | `2026-09-14_17-24-05` | 0.657 | 32.9 % | 8.9 |
| re-baseline | `mscseg1/base` | 0.843 | 10.0 % | 9.8 |
| round 1 | `mscseg1/ft08` | 0.876 | 3.5 % | 16.6 |
| round 2 | `mscseg2/ft10_n87` | 0.902 | 2.3 % | 57.7 |
| **round 3** | **`mscseg3/ft08_n75`** | **0.909** | 3.3 % | **16.4** |

The remaining 39 missed markers are **genuinely absent from every union of
fragments** — the merge tree rescues 0 of them — so they are a cellpose
detection limit, not a filter or agglomeration problem. Further segmentation
work would mean a different segmenter (the otsu/over-segment arm, still at
4.0 % zero-overlap but only 56.8 % assembled), not more cellpose tuning.
**Phase 1 is closed.**

### `size_threshold` chosen from the gated pool, not the size tail alone

`seg_detectability.py` re-run on the operating point at several thresholds —
recall under the *tracker's* pool, which is the number that matters:

| `size_threshold` | 20 | 100 | 200 | 500 | 1000 |
|---|---|---|---|---|---|
| recall | 0.8949 | 0.8949 | 0.8949 | 0.8925 | 0.8855 |
| undetectable | 45 | 45 | 45 | 46 | 49 |

(measured on `ft08_n87`; `ft08_n75` re-checked below). **200 is free** — it
drops 156 of 692 fragments at zero detection cost. 500 costs 1 marker, 1000
costs 4. Phase 2 uses **`size_threshold = 200`**, well below the baseline's
effectively-no-op 20 in effect but far above it in junk removed.

---

## Phase 2 — graph statistics on the operating point (2026-11-09)

`run_tracking.py --stats-only` on `sweeps/mscseg3/runs/ft08_n75` + flow
`flow_base`, config
`scratch_configs/tracking/Fluo-C2DL-MSC/01_cells/stats_ft08_n75.toml`
(`exp_uid = stats_ft08_n75`; a `--stats-only` run stays `completed = false` by
design and is ignored by `Dataset.runs()`).

Graph: **622 nodes, 964 edges, 1829 edge pairs** — tiny, so solves are cheap
and a dense sweep is affordable. No hyperedges (`divisions = false`, and the GT
has none).

| attribute | count | mean | std | std/mean | weight | constant | cost mean | **cost std** |
|---|---|---|---|---|---|---|---|---|
| cohesion | 622 | 0.979 | 0.074 | **0.08** | −500 | 450 | −38.6 | 40.5 |
| adhesion | 622 | 0.838 | 0.340 | 0.41 | −100 | 50 | −36.3 | 39.7 |
| **drift_dist** | 964 | 10.528 | 10.749 | 1.02 | 100 | −1500 | −447.2 | **1074.9** |
| area_diff | 964 | 0.459 | 0.475 | 1.03 | 0 | 0 | 0 | 0 |
| intensity_diff | 964 | 661.6 | 1191.2 | 1.80 | 0 | 0 | 0 | 0 |
| curvature | 1829 | 19.70 | 15.53 | 0.79 | 0 | 0 | 0 | 0 |

**The inherited drift costs are not degenerate here** — unlike Huh7, where the
same check caught a +5208 mean edge cost. Cost std 1074.9 is inside the
400–2000 band and the cost mean is negative (−447), so edges are selectable.
The sweep refines this rather than rescuing it.

Three things the table settles:

- **`cohesion` is unusable.** std/mean 0.08, far below the 0.3 that
  discriminates at all — nearly every candidate is a fragment and they all
  score ~1. Its cost std (40.5) is **4 %** of drift's. Same for `adhesion`
  (39.7). Both are effectively off at any sane weight; one sweep arm zeroes
  them outright to confirm it rather than assume it.
- **`drift_dist` carries the signal**, as on NC281. Mean candidate-edge drift
  is **10.53 µm against a GT median of 2.64 µm** — most candidate edges are
  wrong, which is exactly the spread a cost needs to separate them.
- **`area_diff` and `intensity_diff` have the best raw spread** (std/mean 1.03
  and 1.80) and are currently zeroed. They were measured *harmful* on NC281
  and NC281-Fl2m, so they are round-2 candidates, not round-1 ones.
  `curvature` is only 1829 pairs here (Huh7 had 208k), so it is cheap to test
  later — but MSC cells crawl erratically, so smoothness is a weak prior.

Weight arithmetic for the sweep, using `weight ≈ target cost std / attr std`
and `constant = −(weight × attr mean + target cost mean)` to hold the mean
edge cost at −1000:

| drift_weight | cost std | constant for mean −1000 |
|---|---|---|
| 50 | 537 | −1526 |
| 75 | 806 | −1790 |
| **100** | **1075** | **−2053** |
| 150 | 1612 | −2579 |
| 200 | 2150 | −3106 |

---

## B4 / `msctrk1` — ILP round 1 (2026-11-09)

13 runs on seg `sweeps/mscseg3/runs/ft08_n75` + flow `flow_base`, through the
watcher (request `msctrk1_20261109-215920`). `TRAchk = 1 − AOGM/4899.5` equals
the reported TRA on all 13 rows, confirming the normalizer.

| run | AOGM | TE | DetF1 | TF | TRA | SEG | fp | fn | ns | fn_e | fp_e |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **`a1400`** | **599.5** | **0.8475** | **0.8474** | **0.7784** | **0.8776** | 0.5589 | 97 | 42 | 0 | 55 | 0 |
| `a800` | 623.5 | 0.8475 | 0.8360 | 0.7784 | 0.8727 | 0.5589 | 108 | 43 | 0 | 57 | 0 |
| `a400` | 630.0 | 0.8329 | 0.8315 | 0.7477 | 0.8714 | 0.5531 | 113 | 43 | 0 | 58 | 0 |
| `a200` | 635.0 | 0.8257 | 0.8297 | 0.7371 | 0.8704 | 0.5531 | 115 | 43 | 0 | 60 | 0 |
| `dw75` | 661.5 | 0.8232 | 0.8153 | 0.7334 | 0.8650 | 0.5531 | 130 | 44 | 0 | 61 | 0 |
| `nocohadh` | 661.5 | 0.7966 | 0.8254 | 0.6901 | 0.8650 | 0.5531 | 117 | 45 | 0 | 63 | 0 |
| `cm1500` / `cm2000` / `dw50` | 662.5 | 0.8232 | 0.8144 | 0.7334 | 0.8648 | 0.5531 | 131 | 44 | 0 | 61 | 0 |
| `dw100` (centre) | 663.5 | 0.7966 | 0.8162 | 0.6901 | 0.8646 | 0.5531 | 129 | 44 | 0 | 63 | 0 |
| `dw150` | 666.5 | 0.7167 | 0.8162 | 0.6390 | 0.8640 | 0.5531 | 129 | 44 | 0 | 65 | 0 |
| `cm500` | 669.5 | 0.6901 | 0.8162 | 0.6142 | 0.8634 | 0.5531 | 129 | 44 | 0 | 67 | 0 |
| `dw200` | 671.0 | 0.6344 | 0.8162 | 0.5816 | 0.8630 | 0.5531 | 129 | 44 | 0 | 68 | 0 |

**Against the B0 baseline: AOGM 1978 → 599.5, TRA 0.5963 → 0.8776, fn_nodes
165 → 42, fn_edges 192 → 55.** Almost all of that was bought upstream, in
segmentation, exactly as the ceiling arithmetic predicted.

**Hypothesis "appear/disappear is the dominant ILP axis" — supported, and it
is NOT bracketed.** Monotone over the whole range (635.0 → 630.0 → 623.5 →
599.5 for 200 → 400 → 800 → 1400) and `a1400` sits at the high edge. It is
also the only axis that moves fp: 115 → 97 as the cost rises, i.e. it is
pruning short spurious tracks. Extend it.

**Hypothesis "drift costs need retuning" — falsified at this operating point.**
The whole drift axis spans AOGM 661.5–671.0, under 10 points, against
appear/disappear's 72. `dw75` is the weak interior maximum and `drift_weight`
/ `drift_constant` both report interior. The `--stats-only` read was right:
these costs were already in a sane regime, so there was nothing to rescue.
Note every drift arm ran at `appear = 50`, i.e. in the *wrong* appear regime —
round 2 re-tests drift at the good appear value before closing the axis.

**Hypothesis "cohesion and adhesion are inert" — supported on AOGM, FALSIFIED
on TE/TF.** `nocohadh` ties `dw75` at AOGM 661.5 (a coincidence of the
weights: 130 + 44×10 + 61×1.5 = 117 + 45×10 + 63×1.5), but its **TE is 0.7966
vs 0.8232 and TF 0.6901 vs 0.7334**. Same error *count*, different
*distribution* across tracks — zeroing them fragments tracks that the error
count cannot see. The stats table predicted inertness from cost std (40 vs
drift's 1075) and that prediction holds only for AOGM.

> **This is why the selection order has TE in it, and a caution for the rest of
> the campaign.** AOGM counts errors; TE asks how much of each GT track a
> single predicted track covers. Two configurations can tie on the first and
> differ by 0.027 on the second. Rank on AOGM, but never read it alone.

### Where the remaining 599.5 sits

| term | count | weight | AOGM | share |
|---|---|---|---|---|
| fn_nodes | 42 | 10 | 420.0 | **70.1 %** |
| fp_nodes | 97 | 1 | 97.0 | 16.2 % |
| fn_edges | 55 | 1.5 | 82.5 | 13.8 % |
| ns / fp_edges / ws_edges | 0 | — | 0 | 0 % |

**Only ~3 of the 42 fn_nodes are solver-addressable** — 39 are absent from
every union of fragments in this segmentation. So the floor for this seg is
roughly 39×10 + fp + fn_edges, and the realistic remaining headroom is in
**fp_nodes and fn_edges**, not fn. That makes appear/disappear (which prunes
fp) and anything that recovers edges the right things to push, and it caps
what Phase 2 can deliver at roughly AOGM 570 / TRA ~0.884 unless fp falls.

---

## B5 / `msctrk2` — ILP round 2 (2026-11-09)

12 runs, request `msctrk2_20261109-220358`. `a1400_repro` returns AOGM 599.5,
TE 0.8475, fp 97, fn 42 — **identical to round 1's `a1400`**, so tracking is
reproducible run to run.

| run | AOGM | TE | DetF1 | TF | TRA | SEG | fp | fn | fn_e |
|---|---|---|---|---|---|---|---|---|---|
| **`a2000`** | **587.5** | **0.8475** | 0.8587 | **0.7784** | **0.8801** | 0.5589 | 85 | 42 | 55 |
| `a4000` | 595.0 | 0.8450 | 0.8698 | 0.7451 | 0.8786 | 0.5637 | 71 | 44 | 56 |
| `a1400` / `a1400_repro` / `a1400_dw75` | 599.5 | 0.8475 | 0.8474 | 0.7784 | 0.8776 | 0.5589 | 97 | 42 | 55 |
| `a2800` | 600.0 | 0.8450 | 0.8649 | 0.7451 | 0.8775 | 0.5637 | 76 | 44 | 56 |
| `a1400_dw50` | 602.0 | 0.8475 | 0.8465 | 0.7784 | 0.8771 | 0.5589 | 98 | 42 | 56 |
| `a1400_coh3x` | 602.5 | 0.8475 | 0.8446 | 0.7784 | 0.8770 | 0.5584 | 100 | 42 | 55 |
| `a1400_p200` | 603.0 | 0.8450 | 0.8537 | 0.7747 | 0.8769 | 0.5584 | 89 | 43 | 56 |
| `a1400_p500` | 612.5 | 0.8426 | 0.8626 | 0.7414 | 0.8750 | 0.5519 | 77 | 45 | 57 |
| `a1400_nocohadh` | 616.5 | 0.8475 | 0.8425 | 0.7784 | 0.8742 | 0.5589 | 101 | 43 | 57 |
| `a1400_dw150` | 619.5 | 0.8475 | 0.8397 | 0.7784 | 0.8736 | 0.5589 | 104 | 43 | 57 |
| `a5600` | 638.5 | 0.8378 | **0.8743** | 0.7051 | 0.8697 | 0.5628 | **60** | 49 | 59 |

**Hypothesis "appear/disappear is still improving above 1400" — supported, and
it is now BRACKETED at 2000.** 1400 (599.5) and 2800 (600.0) sit either side of
2000 (587.5). The mechanism is visible in the counts: as the cost rises, fp
falls monotonically **97 → 85 → 76 → 71 → 60** while fn rises **42 → 42 → 44 →
44 → 49**. The optimum is where one fp trades against one tenth of an fn.
Caveat: the surface is bumpy — `a4000` (595.0) beats `a2800` (600.0), so these
are near-ties where the solver breaks them differently, not a smooth curve.
Round 3 resolves 2000 at finer spacing.

**Hypothesis "a flat per-node penalty prunes the 97 fp" — falsified.**
`a1400_p200` 603.0 and `a1400_p500` 612.5, both worse than `a1400`'s 599.5.
It does cut fp (97 → 89 → 77) but takes real nodes with it (fn 42 → 43 → 45),
and fn is weighted 10×. Exactly Huh7's result at a flat cost of 2000. Closed.

**Hypothesis "cohesion/adhesion are inert" — FALSIFIED at the right operating
point.** `a1400_nocohadh` is **616.5 against `a1400`'s 599.5** — removing them
costs 17 AOGM. Round 1 judged them inert on AOGM, but every round-1 arm ran at
`appear = 50`; in the correct appear regime they clearly help. Tripling them
(`a1400_coh3x`, 602.5) is also worse, so the baseline −500/450 and −100/50 are
near a local optimum. **Round 1's inertness verdict is withdrawn** — the TE
signal that contradicted it was the true reading.

**Drift is closed.** `a1400_dw75` is bit-identical to `a1400` (dw 100), 50 and
150 are worse. Flat across the useful range at any appear value.

### `size_threshold` is also closed — raising it is not worth it

FP predictions are **small**: median area 1026 px against 3600 for matched
predictions and a GT median of 2640. 36 of the 97 are partial pieces of an
annotated cell (0 < IoGT ≤ 0.5); 61 touch no GT marker at all. They are *not*
Huh7-style unannotated real cells — they are fragments. So a size cut is the
obvious tool, but the sizes overlap too much:

| `size_threshold` | 200 | 800 | 1200 | 1600 | 2000 |
|---|---|---|---|---|---|
| pool recall | 0.9089 | 0.9019 | 0.8808 | 0.8201 | 0.7617 |
| undetectable markers | 39 | 42 | 51 | 77 | 102 |

800 would cost 3 markers (30 AOGM) to remove perhaps 30 fp (30 AOGM) — break
even — and 1200 costs 12 markers outright. **`size_threshold` stays at 200.**

### Why there is little left

From the `a1400` diagnostics: of 413 GT edges, **358 are TP, 55 are FN because
a node is unmatched, and ZERO were ILP-rejected or missing from the candidate
graph**. The linking is optimal given the nodes. And of 42 FN nodes, 11 are
segmentation misses, 26 are matcher misses (a prediction sits nearby but covers
under half the marker) and only 5 are solver misses — which agrees with the
pool ceiling of 389 from the other direction: **386 matched against a ceiling
of 389**.

So the ILP is within **3 nodes** of its segmentation again, fn_edges cannot
fall without fn_nodes, and fp is the only term with room — which appear/
disappear has now taken from 97 to 85. The practical floor is ~AOGM 570.

---

## B6 / `msctrk3` — ILP round 3 (2026-11-09)

8 runs, request `msctrk3_20261109-220734`. `a2000_repro` returns AOGM 587.5 /
TE 0.8475 / fp 85 / fn 42 — identical to round 2.

| run | AOGM | TE | DetF1 | TF | TRA | SEG | fp | fn | fn_e |
|---|---|---|---|---|---|---|---|---|---|
| **`a2000_adh5x`** | **578.5** | **0.8523** | 0.8562 | **0.7813** | **0.8819** | **0.5694** | 89 | 41 | 53 |
| `a2000_coh2x_adh5x` | 578.5 | 0.8523 | 0.8562 | 0.7813 | 0.8819 | 0.5692 | 89 | 41 | 53 |
| `a2000_coh2x` | 587.5 | 0.8475 | 0.8587 | 0.7784 | 0.8801 | 0.5589 | 85 | 42 | 55 |
| `a2000_cohhalf` | 587.5 | 0.8475 | 0.8587 | 0.7784 | 0.8801 | 0.5589 | 85 | 42 | 55 |
| `a2000_repro` | 587.5 | 0.8475 | 0.8587 | 0.7784 | 0.8801 | 0.5589 | 85 | 42 | 55 |
| `a1700` | 596.5 | 0.8475 | 0.8502 | 0.7784 | 0.8783 | 0.5589 | 94 | 42 | 55 |
| `a2400` | 600.0 | 0.8450 | 0.8649 | 0.7451 | 0.8775 | 0.5637 | 76 | 44 | 56 |
| `a2000_adh0` | 609.0 | 0.8450 | 0.8562 | 0.7451 | 0.8757 | 0.5584 | 85 | 44 | 56 |

**Hypothesis "appear/disappear is optimal at 2000" — supported and now closed.**
1700 (596.5) and 2400 (600.0) are both worse at finer spacing than the 1400 /
2800 bracket used. The axis is converged.

**It is adhesion, not cohesion — round 2's joint finding resolves cleanly.**

- **Cohesion is genuinely inert.** `cohhalf` (−250/225), the base (−500/450)
  and `coh2x` (−1000/900) are **bit-identical at 587.5** on every column. Its
  attribute has std/mean 0.08 — nearly every candidate is a fragment scoring
  ~1 — so there is nothing for any weight to separate. The `--stats-only`
  prediction was right about cohesion specifically.
- **Adhesion carries the whole effect, and is NOT bracketed.** 0 → 609.0,
  1× → 587.5, 5× → 578.5: monotone, still improving at the top of the range.
  Round 2's `nocohadh` penalty of 17 AOGM was entirely adhesion.
- `coh2x_adh5x` adds nothing over `adh5x` alone (578.5 either way), confirming
  cohesion contributes zero even in combination.

**Why adhesion helps is mechanically clear.** `adhesion` is the node's
normalized `next_merge_cost`, 1 at the top of the merge tree, and the weight is
negative — so a stronger weight rewards *more agglomerated* hypotheses. On a
dataset of large irregular cells that cellpose tends to under-cover, that
pushes the solver from fragments towards whole cells. The counts agree: fn
42 → 41, fn_edges 55 → 53, and **SEG 0.5589 → 0.5694** — the selected objects
genuinely got closer to whole cells — at the cost of 4 more fp (85 → 89),
which is cheap at weight 1.

**Verdict: new best `a2000_adh5x`, AOGM 578.5, TRA 0.8819.** Adhesion is at
the edge, so round 4 extends it (10×, 20×) and re-checks appear, since
adhesion shifted the fp/fn balance that set appear's optimum.

---

## B7 / `msctrk4` — ILP round 4 (2026-11-09)

7 runs, request `msctrk4_20261109-220932`. `a2000_adh5x_repro` returns 578.5 /
TE 0.8523 / fp 89 / fn 41 — identical to round 3.

| run | AOGM | TE | DetF1 | TF | TRA | SEG | fp | fn | **ns** | fn_e |
|---|---|---|---|---|---|---|---|---|---|---|
| **`a2400_adh5x`** | **569.5** | **0.8523** | 0.8648 | **0.7813** | **0.8838** | **0.5694** | 80 | 41 | **0** | 53 |
| `a2000_adh10x` | 576.5 | 0.8523 | 0.8581 | 0.7813 | 0.8823 | 0.5685 | 87 | 41 | 0 | 53 |
| `a2000_adh5x_repro` | 578.5 | 0.8523 | 0.8562 | 0.7813 | 0.8819 | 0.5694 | 89 | 41 | 0 | 53 |
| `a1700_adh5x` | 582.5 | 0.8523 | 0.8524 | 0.7813 | 0.8811 | 0.5647 | 93 | 41 | 0 | 53 |
| `a2800_adh5x` | 586.0 | 0.8499 | 0.8671 | 0.7479 | 0.8804 | 0.5694 | 75 | 43 | 0 | 54 |
| `a2000_adh20x` | 609.5 | 0.8111 | 0.8517 | 0.7595 | 0.8756 | 0.5500 | 87 | 39 | **7** | 65 |
| `a2000_adh40x` | 621.5 | 0.8111 | 0.8467 | 0.7595 | 0.8732 | 0.5438 | 91 | 39 | **8** | 67 |

**Hypothesis "adhesion keeps improving above 5×" — supported to 10×, then it
over-merges, exactly as predicted.** 0 → 609.0, 1× → 587.5, 5× → 578.5,
10× → 576.5, **20× → 609.5, 40× → 621.5**. The axis is now bracketed.

**The over-merge tell fired on the column it was supposed to.** `ns_nodes` had
been **0 on every run of the entire campaign** and breaks to **7 at adh20× and
8 at adh40×**, with SEG falling 0.5694 → 0.5500 → 0.5438 and fn_edges rising
53 → 65 → 67. Meanwhile fn *falls* (41 → 39) — the fused blobs do cover more
markers. This is precisely the failure the round-4 spec said to watch for:
**a run that gains detections while `ns_nodes` climbs has not won**, because
MSC cells touch and `MaxParents(1)` cannot undo a fusion at any cost. Ranking
on fn alone would have chosen adh40×, the worst run in the round.

**Hypothesis "adhesion shifts appear's optimum" — supported.** At adhesion 1×
the optimum was 2000; at 5× it is **2400** (569.5), bracketed by 2000 (578.5)
and 2800 (586.0). Re-checking the axis was worth 9 AOGM. The two interact
because both trade fp against fn: adhesion adds coverage, which lets a higher
appear cost prune more fp without losing nodes.

**New best `a2400_adh5x`: AOGM 569.5, TRA 0.8838, TE 0.8523, SEG 0.5694.**
That lands on the ~570 floor predicted from the error anatomy.

One interaction remains untested: `adh10x` was only ever run at `appear 2000`,
and `a2400` only at `adh5x`. Round 5 closes that corner and nothing else.

---

## B8 / `msctrk5` + `msctrk6` — closing the adhesion × appear corner

**`msctrk5`** (5 runs) tested adh10× around appear 2400 and finer appear at
adh5×:

| run | AOGM | TE | DetF1 | TRA | SEG | fp | fn | ns | fn_e |
|---|---|---|---|---|---|---|---|---|---|
| `a2800_adh10x` | 567.5 | 0.8523 | 0.8667 | 0.8842 | 0.5685 | 78 | 41 | 0 | 53 |
| `a2400_adh5x_repro` | 569.5 | 0.8523 | 0.8648 | 0.8838 | 0.5694 | 80 | 41 | 0 | 53 |
| `a2200_adh5x` | 572.5 | 0.8523 | 0.8619 | 0.8832 | 0.5694 | 83 | 41 | 0 | 53 |
| `a2400_adh10x` | 573.5 | 0.8523 | 0.8610 | 0.8829 | 0.5685 | 84 | 41 | 0 | 53 |
| `a2200_adh10x` | 576.5 | 0.8523 | 0.8581 | 0.8823 | 0.5685 | 87 | 41 | 0 | 53 |

`a2800_adh10x` led but sat at the edge of the appear range tested for adh10×,
so **`msctrk6`** (3 runs) closed it:

| run | AOGM | TE | DetF1 | TRA | SEG | fp | fn | ns | fn_e |
|---|---|---|---|---|---|---|---|---|---|
| **`a2800_adh10x`** | **567.5** | **0.8523** | 0.8667 | **0.8842** | 0.5685 | 78 | 41 | 0 | 53 |
| `a3200_adh10x` | 584.0 | 0.8499 | 0.8691 | 0.8808 | 0.5685 | 73 | 43 | 0 | 54 |
| `a4000_adh10x` | 584.0 | 0.8499 | 0.8691 | 0.8808 | 0.5685 | 73 | 43 | 0 | 54 |

**appear/disappear at adhesion 10× is bracketed at 2800** — 2400 (573.5) below,
3200 and 4000 (584.0, identical) above. Both axes converged.

> **The margins at the top are noise-level, and the log should say so.** The
> top five runs of `msctrk5` have **identical TE (0.8523), fn (41), fn_edges
> (53) and ns (0)** and differ *only* in fp, 78 to 87. The whole spread is nine
> false-positive nodes on a 428-node, 15-track movie; 567.5 vs 569.5 is **two
> errors, 0.0004 TRA**. `a2800_adh10x` is taken as the final configuration
> because it wins the stated selection order and both its axes are bracketed —
> **not** because it is meaningfully better than `a2400_adh5x`. Anyone
> reproducing this should expect those two to behave the same.

## PHASE 2 CLOSED — final `01_cells` result

**`tracking/sweeps/msctrk6/runs/a2800_adh10x`**

| | baseline `2d_validation` | **final** |
|---|---|---|
| **AOGM** | 1978.0 | **567.5** |
| TRA | 0.5963 | **0.8842** |
| DET | 0.6051 | 0.8855 |
| LNK | 0.5351 | 0.8822 |
| **TE** | — | **0.8523** |
| **Detection F1** | — | **0.8667** |
| TF | — | 0.7813 |
| SEG | 0.4515 | 0.5685 |
| fp / fn / ns | 40 / 165 / 0 | 78 / **41** / 0 |
| fn_edges / fp_edges | 192 / 0 | **53** / 0 |

**AOGM fell 71 %.** The split of credit is unambiguous: segmentation took it
from 1978 to ~600 (fn_nodes 165 → 42), and the ILP took the remaining ~30 by
pruning fp (97 → 78) through appear/disappear and adhesion.

```toml
seg_result = "sweeps/mscseg3/runs/ft08_n75"   # cellpose flow_threshold 0.8, normalize p[1,75]
flow_result = "flow_base"
drift_distance = [0.0, 0.0]
drift_weight = 100.0 ; drift_constant = -2053.0
area_weight = 0.0 ; area_constant = 0.0
intensity_weight = 0.0 ; intensity_constant = 0.0
curvature_weight = 0.0 ; curvature_constant = 0.0
cohesion_weight = -500.0 ; cohesion_constant = 450.0   # INERT; kept for continuity
adhesion_weight = -1000.0 ; adhesion_constant = 500.0  # the lever
division_weight = 0.0
appear_constant = 2800.0 ; disappear_constant = 2800.0
max_children = 5
divisions = false
min_merge_cost = 0.0 ; max_merge_cost = 1.0
max_edge_distance = 35
size_threshold = 200
```

**Why this is the end of tuning, not a pause.** Of 413 GT edges, 358 are TP
and **zero** were ILP-rejected or absent from the candidate graph — the linking
is optimal given the nodes. 387 of 428 markers match against a pool ceiling of
389. Of the 41 remaining fn, **39 are absent from every union of fragments**.
Every ILP axis is bracketed or measured flat. The next lever is a different
segmenter — the otsu/over-segment arm, which already sees 96 % of cells but
assembles only 56.8 % — not more parameter search.
