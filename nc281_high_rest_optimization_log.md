# NC281-high-resT Tracking Optimization Log

## HANDOFF — 2026-12-03. **The `01_test_t10` hand annotation is COMPLETE and verified.
Train is settled at `hzdw3/runs/k100_sp200`. NOTHING has been evaluated on test yet, and
the open question is which operating point transfers.**

Optimization has been PAUSED since 2026-11-23 and the whole interval was the annotation:
green finished 11-30, red 12-02, combined and curated 12-03.
`01_test_t10/gt/manual/correct_tracks.zarr` holds **17 691 nodes / 17 353 edges over 120
frames, 338 tracks, 0 divisions**; all 165 collision pairs are reviewed and the combine
and curation arithmetic reconciles exactly. Full record in "TEST ANNOTATION COMPLETE" at
the end of this file.

**No test evaluation exists yet** — no eval config under
`scratch_configs/evaluation/NC281-high-resT/01_test_t10*`, and no `evaluation/` directory
under any of the three `01_test_t10*_highz` tracking runs. The first test number has not
been taken, which is the moment to settle the items under "Before the first test number".

For the optimization state read "Results — `hzdw3`" then "BASELINE ADOPTED"; for the
annotation read the last section of this file.

### Conventions (unchanged)

1. **AOGM means the UNWEIGHTED one** — traccuracy's plain `AOGMMetrics`, every weight 1.
   The CTC-weighted `f1_aogm` scalar is for ONE case, a published CTC result we cannot
   recompute (TRIC vs Ultrack). No re-evaluation is ever needed to switch: the six counts
   are weight-independent and unweighted AOGM is their sum.
2. **Rank segmentation sweeps on `forced`** — the only pool column invariant to mask
   size. `over_merge_rate` counts candidates above a FIXED volume cutoff, so anything
   that shrinks masks lowers it without separating a single fused pair. Recall is a gate,
   never a rank; `collect_seg_sweep.py` sorts on it and has ranked the wrong arm first
   five times on this dataset.
3. **And above both: rank a segmentation on a TRACKING result.** Vindicated in the
   strongest terms yet by `hzt1`, and the refit `hzssvm1` then confirmed `hzt1`'s ordering
   against its own stated confound.

### State

| | `01_train_t30` (30 s) | `01_train_t10` (10 s, sparse z) | `01_train_t10_highz` (10 s, dense z) |
|---|---|---|---|
| seg | `sweeps/t30seg1/runs/ss0.6_os1.0` | `otsu_ss0.6_os1.0` | **`sweeps/t10hz1/runs/ss0.6_os1.0`** |
| flow | `flow_l4w25` | `flow_l4w25` | **`hzf_z31`** — screen winner, CONFIRMED on tracking by `hzt2` |
| best | `t30ft2/c6_dw075_curv` TE 0.54779 / AOGMu 1989 — measured best, NOT adopted | `tracking/sweeps/t10ec1/runs/e4_minus0p6` TE 0.60513 / AOGMu 2984 / Det FN 841 — ADOPTED | **BASELINE `tracking/sweeps/hzdw3/runs/k100_sp200`** TE 0.70819 / AOGMu 1996 / TF 0.74871 / purity 0.8766 / fn_nodes 585 — edge constant +2.00, the best TE of 21 arms |
| best REFIT | — | — | `ssvm/sweeps/hzssvm1/runs/s060_r10` TE 0.67529 / AOGMu 2952 / Det FN 1095 — **loses to the transferred vector on both** |
| figure bar | still `r18` hi, NOT moved (standing instruction) | n/a | n/a |

### Test set — chain built, GT finished, nothing scored

| | `01_test_t10_highz` (merged) | `01_test_t10_green_highz` | `01_test_t10_red_highz` |
|---|---|---|---|
| seg / flow | `otsu_ss0.6_os1.0` / `hzf_z31` | same | same |
| tracking run | `t10hz_test_sp120` | `t10hz_test_sp120` | `t10hz_test_sp120` |
| seed nodes | 17 252 | 9064 | 8438 |
| GT (sparse grid) | **`01_test_t10/gt/manual` 17 691 / 17 353** | `01_test_t10_green/gt/manual` 8997 / 8814 | `01_test_t10_red/gt/manual` 8699 / 8544 |
| evaluated | **no** | no | no |

Every test parameter was chosen on train and copied verbatim; the configs live in the
train tree per `scratch_configs/tracking/NC281-high-resT/README_test_datasets.md`. **The
only operating point ever RUN on test is `sp120`** (+1.20, the AOGM minimum), chosen for
annotation-correction effort — *not* the adopted baseline `sp200`.

### Settled on 2026-11-23 — detail later in this file

- **`hzssvm1`, the dense-z SSVM refit** (22/22 fits, 22/22 evals): **`ss0.6` > `ss0.45` on
  TE AND AOGM at all 11 matched regularizer points**, so the dense segmentation is settled
  at `sweeps/t10hz1/runs/ss0.6_os1.0` and the transferred-weight confound is removed. But
  **no dense refit beats the transferred vector** on either metric — segmentation miss is
  a constant 67 everywhere, so the whole gap is selection (solver miss 28 transferred
  against 145-522 refit), and the dense fits price edges 4-11x dearer.
- **`hzdw1`+`hzdw2`+`hzdw3`, the edge-constant axis — CLOSED on both sides.** The lever is
  DEARER edges, which inverted the prediction. TE maximum at +2.00 (0.70819), AOGM minimum
  at +1.20 (1920), collapse at +3.00/+3.60 exactly where mean-edge / track-break parity
  was predicted (s ~ 3.37). `fn_edges` called the turnover first, as pre-registered — use
  it as the early warning on any future edge-budget axis. **The axis was run on the
  TRANSFERRED vector, not on the refit**, so the long-standing "edge constant on the dense
  refit" item was never actually done; it is still item 1 under Next.

### What the 2026-11-20 batch established (unchanged, except as noted)

**Dense z is the real win, and it is now a tracking result.** Same GT, same matcher:
TE **+0.0715**, Detection FN **-54 %** (841 -> 386), AOGM **-30 %**, plus TF, purity and
Edge Recall — with weights never fitted to this movie.

**The pool ranking INVERTED on tracking.** `t10hz2` ranked the dense segs
`ss0.3` > `ss0.45` > `ss0.6` on the fusion floor (25 / 60 / 145); tracking ranks them the
other way by **0.258 TE**. Detection FN does fall monotonically 386 -> 182 -> 112 exactly
as the floor promised, but false positives explode **558 -> 2866 -> 7861** and FN edges
triple: the solver finds the cells and cannot assemble them. The sparse `ss0.4` failure
reproduces at the same place in the fragmentation axis. **The fusion floor is a real
quantity and the right diagnostic for what a cost CANNOT reach — it is not a ranking
criterion.**

**The confound that `hzssvm1` existed to remove — NOW RESOLVED (2026-11-23).** `hzt1`'s
weights were transferred and `cohesion_weight = -6.44` was fit on a 3674-row merge
history against these arms' 3958 and 8722, which structurally disadvantaged `ss0.45`.
The refit settles it in `hzt1`'s favor: **`ss0.6` > `ss0.45` at all 11 matched reg
points, on TE and AOGM both.** `ss0.3`'s collapse and dense-beats-sparse were already
safe.

**The flow screen, confirmed by both scorers independently.** `hzf_z31` wins
(top-1 95.58 / 94.95 in the crowded <30 px bin, lowest residual std 1.5865); the
`hzf_z05` control — `[3d]` transferred unchanged — is worst on every column, so
**rescaling the z window was necessary**. Monotone with window size and the winner is the
LARGEST tested, so the bracket is one-sided; an extension arm (z41/z51) is the open end.
The flow effect measured on tracking is **+0.0065 TE**, ~40x below the segmentation
effect.

### A constraint discovered while writing `hzssvm1` — carry this forward

**The dense segmentation is tight in EXTENT while accurate in POSITION.** Median fragment
338 voxels against a ~560-voxel nucleus, so one fragment covers ~62 % of a hand-drawn
mask. The point matcher the campaign ranks on cannot see this — it is part of why `hzt1`'s
Detection FN looked so strong — but the SSVM fit matches by MASK overlap, so **~5.6 % of
GT cells sit below `iogt_threshold = 0.5` and will not be matched**, against ~0 % on the
sparse movie. 0.5 was kept for comparability; if that 5.6 % matters the knob is
`iogt_threshold` and it must move on BOTH arms or neither.

**Derived GT, and it is not an annotation.** The fit does `gt_seg_t[cand_mask]`, so the GT
volume must share the candidates' grid; the hand GT is 20 slices and the fragments are 80,
and the fit RAISES on the original. `01_train_t10_highz/gt/manual/` is the dense-grid copy
(`logs/nc281_hrt_t10/make_densez_gt_seg.py`, with a `PROVENANCE.md`): annotated slice k is
placed on dense slice 4k, the slices between left EMPTY, `dense[4k] == sparse[k]` verified
bit for bit against the raw. **Do not "fill in" the gaps** — a z-repeat drops GT coverage
by the fragments from 0.94 to 0.58 and starves the matcher. Evaluation is unaffected
either way (point matcher, `segmentation_path=None`).

### Before the first test number — settle these three

1. **Which operating point transfers.** The adopted baseline is `k100_sp200` (+2.00, the
   TE maximum) and this dataset ranks TE first, so that is the formal answer. But
   `k100_sp160` is **0.00008** TE below it with 48 better AOGM and 80 fewer draws — the
   `hzdw3` entry calls `sp200` "dismissible" on exactly that trade — and `k100_sp120`
   (+1.20, the AOGM minimum) is the only point ever RUN on test. A test re-run is cheap
   (359 s). Jennifer's call, and it is a three-way choice, not a two-way one.
2. **The seeding advantage is ASYMMETRIC between train and test, and nothing records it
   yet.** The train GT was seeded from MHAT's old `otsu_ss1.0_os1.0` segmentation, which
   on 2026-11-12 was written up as a caveat for the paper text: MHAT and HOCT both run on
   those fragments and sit ~0.08 um from GT centroids, while TrackMate's own LoG centroids
   sit 0.64 um away (median) — at a 5 um threshold that hardly matters for matching, but
   it is a home-ground advantage in detection that TrackMate does not share. *(That entry
   was dropped by the 2026-12-02 condensation of this file; it is still in git history.)*
   The test GT is a stronger version of the same thing: it was corrected from the CURRENT
   dense `ss0.6` + `sp120` output, so on test MHAT at `sp120` is scored against ground
   truth drawn from its own predictions — an advantage train does not carry to the same
   degree and no competitor shares at all. Decide how it is stated BEFORE the first
   number, not after.
3. **Two things must be quoted with every test number.** (a) Merge costs are normalized
   over the stored merge history and the merged test seg carries **5591 rows against
   train's 3958** (+41 %; green 2261, red 1298), so `cohesion_weight = -6.44` does not
   mean the same thing there. (b) **The test field is harder, not just different**: 147.4
   GT nodes/frame against train's 116.6, and 338 tracks against 227, i.e. 52.3 nodes per
   track against 61.7. TE is an edge-duration fraction, so expect it to fall on test for
   reasons that have nothing to do with the transfer.

**The test eval config is a one-line analogue of the train one** — copy
`01_train_t10_highz/tracking/sweeps/hzdw3/runs/k100_sp200/evaluation/*/eval_config.toml`,
point `gt_tracks` / `gt_seg` at `01_test_t10/gt/manual/`, `output_dir` at
`.../01_test_t10_highz` and `track_result` at the run. Keep `matcher = "point"`,
`point_threshold = 5`, `metrics = ["basic", "f1_aogm", "track_overlap"]` and
`allow_gt_scale_mismatch = true` (a dense prediction against a sparse-grid GT).

### Next — optimization, still paused

1. **The edge-constant axis on the dense REFIT — never run.** `hzdw1-3` ran it on the
   transferred vector instead. Base `hzssvm1/runs/s060_r10`, as tracking runs with
   `weights_from`, no fits. It tests the edge-budget explanation of the refit's
   under-selection directly, and it is the only route to a dense-FITTED operating point.
2. **An `iogt_threshold` arm if 1 falls short — also never run.** GT coverage by the dense
   fragments is 0.616 against 0.94-0.98 on the sparse movie, so ~5.6 % of GT cells sit
   below 0.5 and the fit is trained NOT to select cells that are really there. Refits,
   both arms or neither; `s060` at r10 is 15 min.
3. **The k (drift slope) interaction**, measured only at shift 0 (0.75 ~ 1.00, 1.50
   clearly bad) and never retested at +1.20-2.00. One or two arms close it; marginal, the
   slope axis moved TE by ~0.01 against the level axis's ~0.03.
4. One flow extension arm (z41/z51). The bracket is one-sided: `hzf_z31` is both the
   winner and the largest window tested.
5. **`t30_highZ` does not exist.** The figure
   (`experiments/NC281-high-resT/figures/cadence_sampling_comparison.png`) carries it as a
   `pending` slot; filling it in is a three-value edit in
   `logs/nc281_hrt_t10/cadence_sampling_figure.py`.
6. `01_train_t10` still has no hand-tuned control.
7. The per-channel test GTs (`01_test_t10_green`, `01_test_t10_red`) can each be scored
   against their own dense run, giving two further independent test points beside the
   merged one.

### CLOSED — do not reopen without new information

- **Lower `spot_sigma` on dense z as a goal.** The pool said lower is better; tracking says
  the opposite by 0.258 TE. `ss0.3` is dead, and `ss0.45` was closed by the `hzssvm1`
  refit (2026-11-23) — it loses to `ss0.6` at every matched regularizer point, so the
  transferred-weight confound is no longer a reason to keep it alive.
- **`spot_sigma` below 0.3** — saturated, not collapsing (`ss0.2` ≈ `ss0.3` exactly).
- **`outline_sigma` either side of 1.0** — 2.0 fuses foreground, 0.5 only trims masks.
- **`[3d] levels` above 4** — `hzf_z21_l5` matches `hzf_z21` to 4 decimals on both
  scorers (fields differ by max 0.009 px). The depth the sparse movie could not reach
  buys nothing at 80 slices.
- **Curvature discrimination as a lever** — the CONSTANT is the whole effect; at bonus ~0
  curvature does nothing at either strength.
- **appear/disappear**, in BOTH directions: x2 lost 99 detections, x0.5 is the worst TE in
  `t30ft2`. It trades Det FN against TE either way.
- **Cohesion and adhesion for fusion** — `cohesion` is identically 1 on a FRAGMENT, so no
  signal on 84 % of fused objects; among merges, correct outnumber fused 4.3 : 1.
- **A link-length cost** — the swap is longer by a median 0.25 µm on a 3.6 µm link and is
  SHORTER in 47 % of cases.
- **The edge-constant axis**, knee confirmed at −0.60.
- **A maximum-size pool filter** — 85 % of what it removes are fragments with no children,
  turning 1 TP + 1 FN into 2 FN.
- **Intensity-based seeding for stacked nuclei**, at ANY sampling — the dip is absent in
  the real dense data.
- **Neck-based geometric splitting** — waist ratio 0.956.
- **The extent-based splitter** — it was the alternative to dense adoption and was not
  chosen; much of what it addressed is gone.

### Tooling (all under `logs/`, which is gitignored)

- `nc281_hrt_t10/seg_fragment_floor.py` — GT nodes sharing one FRAGMENT, measured on a
  SEGMENTATION alone, so seg-sweep arms rank before any solve. Validated against
  `t10hz1`'s published numbers.
- `nc281_hrt_t10/make_densez_gt_seg.py` — the derived dense-grid GT above (`--force` to
  rebuild; it replaces only the derived seg).
- `nc281_hrt_t10/cadence_sampling_figure.py` — the cadence x sampling figure, house
  `mhat_vs_competitor` style, FN and AOGM normalized per GT node.
- `nc281_hrt_t30/{flow_rank_by_density,score_flows_rank}.py` — gained `--gt-dataset=NAME`
  and `_match_grid()` (repeat a GT seg onto a finer flow grid, integer ratios only). Both
  inert on every existing dataset, so all earlier numbers stay reproducible.
- `nc281_hrt_t10/merge_level_report.py` — `separable` vs `floor`; **`--stride 1` for any
  number worth quoting.**
- `nc281_hrt_t10/downsample_pred_seg_z.py` — folds each group of 4 dense planes into one
  sparse plane to build an annotation seed; the mirror of `make_densez_gt_seg.py`. `[::4]`
  slicing is NOT usable (drops 2.22 % of nodes, 206 of them interior).
- `nc281_hrt_t10/finalize_combined_gt.py` — combines the two per-channel annotations and
  applies the napari curation pass, writing `FINALIZED_FROM.json` beside the GT.

### `[lsf]` traps, all caught by `--dry-run`

- `launch_sweep.py` reads `queue`; `launch_seg_sweep.py` reads `seg_queue` / `det_queue`
  and **defaults seg to `gpu_a100` with a GPU flag**. Each silently ignores the other's
  key name. Always dry-run and read the `-q`.
- A seg sweep's `--dry-run` DOES write `track/seg_configs` and `logs`, so a dry run leaves
  a directory that looks launched. Never a reason to delete it.
- Anything scoring a dense-z segmentation against the hand GT needs
  `allow_gt_scale_mismatch = true` (the GT declares the sparse scale, stores world µm).
- **Flow jobs: `-n 12` is ~125x over-provisioned** — peak memory was 3.9 GB of 491 GB
  requested. Use `-n 2` on `gpu_a100` next time.

## 2026-11-16 — `01_train_t10` winner recorded, and the otsu sigma sweep for t30

### Winner (Jennifer): `ssvm/sweeps/t10regsweep_k05/runs/regsweep_r07`

`ssvm_reg` 0.00178, effective 156, `max_children` 5, seg `otsu_ss1.0_os1.0`, flow
`flow_l4w25`. TE 0.56148 / AOGM 16 393 / Detection FN 1276 / `fn_edges` 2076 /
Edge Recall 0.84923 / purity 0.8411. Chosen over the literal TE → AOGM reading
(`k08` `r11`, TE 0.56860) because that point is the worst run in either sweep on
AOGM, Detection FN and purity, and over the AOGM minimum (`k08` `r03`) because `r07`
has the best linking in either sweep for 85 rather than 234 extra detection misses.
The HANDOFF block at the top of this file is updated.

### `t30seg1` — otsu `spot_sigma` below 1.0 on `01_train_t30` (written, NOT submitted)

Five arms, the first real test of the standing `spot_sigma` < 1.0 open item on a
combined-channel dataset:

| label | `spot_sigma` | `outline_sigma` | why |
|---|---|---|---|
| `ss1.0_os1.0` | 1.0 | 1.0 | the incumbent, re-run in-sweep as the baseline row; parameter-identical to `segmentation/otsu_ss1.0_os1.0` (diffed) |
| `ss0.8_os1.0` | 0.8 | 1.0 | the green channel's ceiling sweep was monotone and never bracketed |
| `ss0.6_os1.0` | 0.6 | 1.0 | " |
| `ss0.4_os1.0` | 0.4 | 1.0 | end of the measured range; the arm that shattered linking on the green channel |
| `ss0.6_os0.5` | 0.6 | 0.5 | interaction probe — does a tighter outline contain the extra seeds? `os` 0.5 lost at `spot` 1.0, unknown at 0.6 |

Only `spot_sigma` goes down because everything else was already measured on the green
channel (batches 4-5): `outline_sigma` 1.5 bloats the masks, `outline_sigma` 0.5 at
`spot` 1.0 shortens tracks, `spot_sigma` 1.5 starts fusing.

Files: spec `scratch_configs/sweeps/t30seg1_nc281_hrt_01_train_t30.toml`, submit
`scratch_configs/submit_t30seg1_nc281_hrt_01_train_t30.sh` (login node; the sandbox
cannot `bsub`, and the sweep watcher takes only tracking/SSVM sweeps). Otsu, queue
`local`, no GPU, `-n 2`, ~2 min per arm; 11 jobs including the dependent
detectability jobs and the collect. Dry-run clean — its generated seg/eval configs
are already in the sweep directory.

Settings worth knowing:

- **`cell_volume = 140` voxels, measured on this GT**, not borrowed. Median label
  volume over frames 0/10/20/30 of `gt/manual/correct_seg.zarr` is 140 (p25 102,
  p75 183, n = 454). Unlike a CTC marker GT these masks are hand-painted whole
  nuclei, so the GT can supply the number here. It agrees with the geometry
  (5.4 µm nucleus = 82.4 µm³ over a 0.587 µm³ voxel = 140) and with the green
  channel's measured `ss1.0_os1.0` fragment median (146).
- **Pool gates mirror the SSVM config** (`size_threshold` 0, `min/max_merge_cost`
  0.0/1.0), so the recall is the ceiling for the pool the solver actually sees.
- **Scored with the dataset's own matcher**, point / 5 µm against `gt/manual`, no
  `gt_seg` — identical to the canonical `manual_point5` evals.

**Two caveats that belong with the table when it lands.**

1. **Detectability scores the candidate pool and is blind to shattering.** On
   `01_train_t10_green` the finer pool raised the ceiling and cost linking badly: at
   adhesion 0, TP edges fell 6841 → 4808 and genuine ILP-rejected link failures went
   199 → 1196 going `ss1.0` → `ss0.4`, on edges whose *both* endpoints matched. A
   winner here is a candidate for a tracking re-fit, not a result. The weights do not
   transfer either — merge-cost normalization moves with the merge history.
2. **It breaks the cadence comparison until t10 follows.** `r07` stands on
   `otsu_ss1.0_os1.0`, and the whole t10 arm exists because its segmentation is
   identical to t30's.

### `t30seg1` results (2026-11-16) — `spot_sigma` down is monotone on every pool axis

Jobs 155408882-92, all **Successfully completed**, 5/5 segs `completed = true`, collect
clean. `results.csv` and `runs/<label>/detectability/detectability.json` in the sweep dir.
Scored point / 5 µm against `gt/manual`, 4660 markers over 40 frames, `cell_volume` 140 /
ratio 2.0 → over-merge cutoff 280 voxels.

**The baseline arm reproduces the incumbent byte for byte** — `merge_history.csv` is
identical and all three `data.zarr` arrays (`affinities`, `fragments`, `segmentations`)
compare equal against `segmentation/otsu_ss1.0_os1.0`. The sweep is on a sound footing.

| label | recall | miss | collision rate | n coll | over-merge | tight med / p90 (vox) | offset med / p90 (µm) |
|---|---|---|---|---|---|---|---|
| `ss1.0_os1.0` | 0.9882 | 55 | 0.1030 | 236 | 0.1025 | 156 / 285 | 0.09 / 1.91 |
| `ss0.8_os1.0` | 0.9908 | 43 | 0.0876 | 201 | 0.0849 | 154 / 264 | 0.09 / 1.54 |
| `ss0.6_os1.0` | 0.9921 | 37 | 0.0655 | 151 | 0.0686 | 151 / 251 | 0.09 / 1.14 |
| **`ss0.4_os1.0`** | **0.9953** | **22** | **0.0230** | **53** | **0.0334** | 142 / 230 | 0.10 / **0.85** |
| `ss0.6_os0.5` | 0.9893 | 50 | 0.0700 | 161 | 0.0117 | **86** / 144 | 0.29 / 1.14 |

Pool size, the price:

| label | fragments/frame | merges/frame | **merge-tree roots/frame** | candidates |
|---|---|---|---|---|
| `ss1.0_os1.0` | 107.5 | 21.2 | 86.3 | 5151 |
| `ss0.8_os1.0` | 109.4 | 23.2 | 86.2 | 5305 |
| `ss0.6_os1.0` | 116.9 | 30.8 | 86.1 | 5907 |
| `ss0.4_os1.0` | 156.1 | 70.0 | **86.0** | 9044 (+76 %) |
| `ss0.6_os0.5` | 116.1 | 20.8 | **95.3** | 5473 |

**`ss0.4_os1.0` wins every honest column and the sweep is still not bracketed** — recall,
collisions, over-merge and offset p90 all improve monotonically from 1.0 to 0.4, the same
shape the green-channel ceiling sweep had. Collisions fall 4.5x and over-merge 3x.

**The roots/frame column is the reassuring one.** It is flat at 86.0-86.3 across all three
`outline_sigma = 1.0` arms: the extra seeds split the same objects and the merge tree
reassembles to the same ~86 top-level candidates per frame. So the 76 % bigger pool at
`ss0.4` is *entirely* extra interior structure, not extra objects. That does not by itself
mean the solver will behave — the green-channel shattering happened on a pool with the
same property — but it does mean the shattering is a cost/selection problem, not a pool
one, which is an argument for re-fitting rather than for rejecting `ss0.4` outright.

**`ss0.6_os0.5` is confounded — do not read its over-merge number.** Its 0.0117 is the
best in the table only because its masks are far smaller (tight median **86** voxels
against a 140-voxel cell), so almost nothing can exceed the 280-voxel cutoff. The honest
columns say the opposite: recall is *worse* than `ss0.6_os1.0` (0.9893 vs 0.9921), the
centroid offset median triples (0.29 vs 0.09 µm), and roots/frame rises to **95.3** — the
tighter outline leaves ~9 extra top-level objects per frame that the merge tree never
rejoins, i.e. it splits rather than contains. The batch-5 verdict on `outline_sigma` 0.5
holds at `spot_sigma` 0.6. **Axis closed.**

#### The detection floor this implies, and why it is the interesting number

Detectability recall ignores the one-to-one assignment the point matcher makes, so a
collision — two GT markers whose tight candidate is the same node — forces at least one
miss. Outright misses plus forced collision misses give a floor on Detection FN:

| label | misses | markers collided | nodes | forced ≥ | **floor** |
|---|---|---|---|---|---|
| `ss1.0_os1.0` | 55 | 480 | 236 | 244 | **6.42 %** |
| `ss0.8_os1.0` | 43 | 408 | 201 | 207 | 5.36 % |
| `ss0.6_os1.0` | 37 | 305 | 151 | 154 | 4.10 % |
| `ss0.4_os1.0` | 22 | 107 | 53 | 54 | **1.63 %** |

The current t30 operating point (`ssvm/sweeps/t30regsweep/runs/regsweep_r18`) measures
**Detection FN 387 / 4660 = 8.30 %** against a 6.42 % floor on the segmentation it runs
on. So **the segmentation is responsible for about three quarters of the detection loss at
t30, and collisions are nearly all of that** — the solver is only 1.9 pp above its pool.
`ss0.4` drops the floor to 1.63 %.

**Testable prediction, and the next step:** an SSVM refit on `ss0.4_os1.0` should cut
Detection FN substantially (floor 6.42 % → 1.63 %) and, through AOGM's 10x FN-node weight,
cut AOGM — *unless* it pays it back in `fn_edges` the way the green channel did. That is
exactly the trade the refit measures, and nothing short of running it settles it. A reg
sweep on the new seg is the obvious next batch; the flow (`flow_l4w25`) is unaffected,
since it is computed from the raw.

`ss0.4` was the lowest `spot_sigma` run here and on the green channel, so if the refit
pays off, the axis still needs bracketing below 0.4.

### Next batch — SSVM reg sweeps across `spot_sigma` (SUBMITTED 2026-11-16 14:43, jobs 155409795-98)

Jennifer, 2026-11-16: *"the node recall is obviously better at 0.4 but we used 0.4 (or
maybe 0.6) to generate the starting tracks for annotation on one of the channels and
there were vastly more linking errors due to there being so many more candidate nodes. I
imagine the actual tracking optimum will be somewhere in the middle."* So the batch is
built to **find an interior optimum in `spot_sigma`**, not to confirm `ss0.4`.

Four sweeps, 13 quarter-decade `ssvm_reg` points each (0.1 → 0.0001), everything but
`seg_result` held fixed — flow `flow_l4w25` (computed from the raw, so the seg change
does not touch it), `max_edge_distance` 35, `size_threshold` 0, merge costs 0.0-1.0,
`ablate_curvature`, area and intensity on in the fit. Scored point / 5 µm against
`gt/manual`, metrics basic + f1_aogm + track_overlap.

| arm | job | seg | k | candidates | Det FN floor | `n_labeled` (est.) | effective reg span |
|---|---|---|---|---|---|---|---|
| `ss08_k15` | 155409795 | `ss0.8_os1.0` | 15 | 5305 | 5.36 % | **72 429** (~71 900) | 7243 – 7.2 |
| `ss06_k15` | 155409796 | `ss0.6_os1.0` | 15 | 5907 | 4.10 % | **82 045** (~80 100) | 8205 – 8.2 |
| `ss04_k15` | 155409797 | `ss0.4_os1.0` | 15 | 9044 | 1.63 % | **132 095** (~122 600) | 13 210 – 13.2 |
| `ss04_k26` | 155409798 | `ss0.4_os1.0` | **26** | 9044 | 1.63 % | **208 730** (~206 000) | 20 873 – 20.9 |

`n_labeled` in bold is measured from each job's graph build; the bracketed figure is what
this config predicted from the ss1.0 k = 15 graph (69 859 labeled over 5151 candidates,
12.56 edges per node). The prediction was within 0.7-2.4 % on three arms and **7.7 % low
on `ss04_k15`**, in the predicted direction: edges per node rise with pool density (12.56
→ 12.65 → 12.89 → 13.61) because a denser pool truncates fewer of the 15 nearest
neighbors against the 35 µm limit. Every arm's grid brackets the whole band of interest (ss1.0's detection cliff at effective ~221, its AOGM
minimum ~260, its TE argmax ~32, t10's linking optimum ~130-160).

**The ss1.0 arm is not re-run.** The existing `t30regsweep` + `t30regsweep_lo` curves (31
fits at k = 15, all re-scored point / 5 µm on 2026-11-13) are it, and they are valid
because `t30seg1`'s `ss1.0_os1.0` run is byte-identical to the `otsu_ss1.0_os1.0` those
were fit on.

**`ss04_k26` is a control, not a fourth arm, and is droppable.** `max_children` is the
KDTree k over *candidate nodes*, not over nuclei. ss0.4 has 1.76× the candidates and —
since `t30seg1` measured merge-tree roots flat at 86.0-86.3 per frame across every
`outline_sigma = 1.0` arm — the extra ones are **interior fragments of the same objects**.
So 15 nearest candidates on ss0.4 cover a 1.76× smaller spatial radius and may be several
fragments of two or three nuclei where on ss1.0 they spanned ~15 distinct ones. That alone
would manufacture link failures and be misread as "the finer segmentation shatters
tracks". k = 26 = 15 × 1.76 restores the radius. **If `ss04_k26` fixes the linking deficit
`ss04_k15` shows, the finer seg was starved, not shattering, and `max_children` has to be
re-opened per segmentation; if it does not, the shattering is intrinsic to the pool.**
B17's "k = 15 → 25 buys the fit nothing" is not evidence here — there the pool density was
unchanged, so k only widened an already-sufficient neighborhood.

Files: `scratch_configs/ssvm/NC281-high-resT/01_train_t30/ssvm_regsweep_ss0{8_k15,6_k15,4_k15,4_k26}.toml`,
submit `scratch_configs/submit_ssvm_segsweep_nc281_hrt_01_train_t30.sh` (login node; takes
arm names to submit a subset). All four pass `logs/nc281_hrt_t10/preflight_ssvm_config.py`.
Budget: ~40 min / ~45 min / ~1.5 h / ~2.5-3 h in parallel, 8 slots, 24 h walltime.

**Read the results on effective reg** (`ssvm_reg × n_labeled`, per row in each
`regsweep_summary.json`), never on `ssvm_reg` — the same `ssvm_reg` regularizes ~1.8×
harder on ss0.4 than on ss0.8 — and **read Detection FN and `fn_edges` per row**, since
the whole question is whether the finer seg's detection gain is paid back in links.

### Results — `spot_sigma` SSVM reg sweeps (2026-11-17). **`ss0.6_os1.0` wins; the axis has an interior optimum and it is not at 0.4.**

Two arms finished (`ss08_k15` 50 min, `ss06_k15` 7.5 h). **Both `ss0.4` arms were still
running at 19.5 h** and were stopped; the 8 of 13 grid points each had fit were evaluated
by hand afterwards (`run_evals.py --config-dir <sweep>/eval_configs`), so every arm below
is scored, just not to equal grid depth. See "Why the `ss0.4` tail was abandoned".

All numbers point / 5 µm against `gt/manual`, compared at **matched effective reg**:

```
   eff |      ss1.0 k15        |      ss0.8 k15        |      ss0.6 k15        |      ss0.4 k15        |      ss0.4 k26
       |   TE  AOGM   FN  fne  |   TE  AOGM   FN  fne  |   TE  AOGM   FN  fne  |   TE  AOGM   FN  fne  |   TE  AOGM   FN  fne
  4000 | .409  6963  410 1489  | .416  6145  341 1410  | .421  5606  290 1396  | .285 16305 1222 2489  | .276 16367 1223 2543
  2000 | .442  6686  397 1383  | .448  5866  330 1302  | .454  5266  270 1269  | .326 16053 1212 2314  | .328 16015 1210 2291
  1000 | .470  6468  387 1301  | .476  5689  323 1213  | .479  5029  258 1173  | .357 15761 1197 2175  | .365 15997 1221 2158
   500 | .486  6421  385 1263  | .492  5638  322 1169  | .494  4956  255 1131  | .387 15554 1192 2041  | .389 15958 1229 2054
   370 | .490  6401  384 1246  | .500  5634  323 1152  | .499  5073  268 1117  | .401 15251 1171 1973  | .400 15463 1186 1998
   260 | .498  6388  386 1226  | .507  5625  325 1137  | .505  5264  289 1098  | .417 14440 1103 1877  |      -
    25 | .516  7052  459 1181  | .515  6233  389 1102  | .536  5690  340 1054  |      -                |      -
```

`spot_sigma` 1.0 → 0.8 → 0.6 improves **TE, AOGM, Detection FN and `fn_edges` all at
once** at every matched regularizer — there is no detections-for-links trade *between*
these three arms, only the usual one *within* each curve as the regularizer weakens. At
0.4 it collapses. So the optimum is interior, as Jennifer predicted, but it sits between
0.8 and 0.4 rather than at the detectability winner.

#### Pareto front, TE (max) vs AOGM (min), over all 73 scored fits

| arm | sweep | tok | eff | TE | AOGM | Det FN | fn_edges | TF | purity |
|---|---|---|---|---|---|---|---|---|---|
| ss0.6 | `t30seg_ss06_k15` | r05 | 461 | 0.4953 | **4953.0** | 255 | 1128 | 0.5521 | 0.6477 |
| ss0.6 | `t30seg_ss06_k15` | r06 | 259 | 0.5054 | 5266.0 | 289 | 1098 | 0.5558 | 0.6269 |
| ss0.6 | `t30seg_ss06_k15` | r08 | 82 | 0.5234 | 5405.5 | 307 | 1077 | 0.5701 | 0.6210 |
| **ss0.6** | **`t30seg_ss06_k15`** | **r09** | **46** | **0.5329** | **5408.0** | **313** | **1046** | **0.5798** | **0.6090** |
| ss0.6 | `t30seg_ss06_k15` | r10 | 26 | **0.5365** | 5672.5 | 338 | 1053 | 0.5781 | 0.5975 |

**All five non-dominated points are `ss0.6`** — ss1.0 contributes 0 of 31, ss0.8 0 of 13,
ss0.4 0 of 16. The front is narrow (0.041 TE, 720 AOGM end to end), far narrower than the
gap between arms, so **the segmentation choice matters much more than the point chosen on
it.** The old operating point `t30regsweep/regsweep_r18` is dominated by 12 fits, all
`ss0.6`.

#### New operating point: `ssvm/sweeps/t30seg_ss06_k15/runs/regsweep_r09` (Jennifer, 2026-11-17)

`ssvm_reg = 0.000562`, effective 46. **TE 0.5329 / AOGM 5408.0 / Detection FN 313 / TF
0.5798 / purity 0.6090.** Against `r18` (TE 0.5002 / AOGM 6389.0 / Det FN 387) that is
**+0.0327 TE, −981 AOGM and −74 detection misses at once** — a strict improvement, not a
trade.

`r09` is the knee of the front. Marginal cost of TE along it, in AOGM per 0.001 TE:

```
r05 -> r06   +0.0101 TE   +313.0 AOGM    31
r06 -> r08   +0.0180 TE   +139.5 AOGM     8
r08 -> r09   +0.0095 TE     +2.5 AOGM     0.3   <- essentially free
r09 -> r10   +0.0036 TE   +264.5 AOGM    73     <- 240x worse rate
```

The step to the TE argmax (`r10`) buys the last 0.0036 TE at 73 AOGM per 0.001, so `r09`
takes 91 % of the available TE gain for 1 % of the AOGM cost. **This is a deliberate
departure from the bare TE → AOGM rank** — `r10` wins on TE alone — and it is the same
reasoning that put `r18` near ss1.0's AOGM minimum rather than at its TE argmax.
`ss0.6`'s grid brackets its own optimum (`r11` eff 15 and `r12` eff 8 both fall off below
`r10`), so there is no case for extending it downward.

#### Why the `ss0.4` tail was abandoned, and why it cannot change the verdict

Both `ss0.4` jobs stalled, and not from flakiness: fit time grows ~2.5-2.7× per grid step
on that graph (r04 11.8 min → r05 41.4 → r06 155.4 → r07 418.7), and each one parked
inside **a single loss-augmented ILP** — `ss04_k15` reached bundle iteration 7 ninety
seconds in and spent the next 8.9 h there; `ss04_k26` reached iteration 10 and spent 13.7
h. Converged fits on these graphs take **32-38 iterations**. Gurobi had the k15 solve at a
0.27 % gap and could not close it. The remaining five points are ~8 days of serial solve;
the jobs already had 8 cores, and more is sublinear. **A resubmit stalls in the same
place** — the only lever would be an optimality-gap tolerance on the loss-augmented
solve, and `structsvm` builds that `ilpy.Solver` itself (`soft_margin_loss.py:73`) with
no hook from motile's `fit_weights`, so it is a patch to a SHA-pinned dependency *and* a
change to the fitting procedure (an approximate max gives the bundle method an inexact
gradient). Not worth it here, because:

1. The gap is not marginal — at effective 260, TE 0.417 vs 0.505 and AOGM 14440 vs 5264.
2. **`ss0.4`'s deficit is in detections, and detections do not respond to the
   regularizer.** Over two decades its Detection FN moves only 1228 → 1084 and its
   selected node count only 3444 → 3591 (of 4660 GT nodes), while selected *edges* go
   1124 → 3185. The unreachable tail is the linking end of the curve; it would not recover
   ~1100 missing detections, and those are 12 000 of the 14 209 AOGM.
3. The best `ss0.4` point is 2.5× off the front, so extrapolation cannot reach it.

#### `ss04_k26` falsifies the k-starvation hypothesis — the shattering is intrinsic

At matched effective reg the control is **identical** to `ss04_k15` (TE 0.3997 @ 372 vs
0.4007 @ 370; AOGM 15463 vs ~15300). Restoring the spatial radius that 15 nearest
candidates covered on the 1.76× denser pool buys nothing. By the decision rule set when
the control was designed, that is the "more interesting answer": **`max_children` does not
have to be re-opened per segmentation, and the `spot_sigma` axis is settled on tracking,
not on pool density.** It also means `spot_sigma` < 0.4 is not worth bracketing — the axis
has turned over well above it.

#### OPEN — the `ss0.4` detection anomaly, which is a candidate-graph question

`ss0.4` has the **best** candidate pool in `t30seg1` (marker recall 0.9953, 22 outright
misses, lowest over-merge rate 0.0334) and the fit cannot assemble it. Detections lost by
the fit *beyond* the pool's floor:

| arm | pool misses | floor (incl. forced collisions) | best fit Det FN | lost by the fit |
|---|---|---|---|---|
| ss1.0 | 55 | 299 (6.42 %) | 371 | 72 |
| ss0.8 | 43 | 250 (5.36 %) | 320 | 70 |
| ss0.6 | 37 | 191 (4.10 %) | 255 | 64 |
| **ss0.4** | **22** | **76 (1.63 %)** | **1084** | **1008** |

Three arms lose a flat 64-72; `ss0.4` loses 1008. That is a **15× break in an otherwise
flat trend, not an extrapolation of it**, and the selected-node count is pinned near 3500
across two decades of regularization, so it is structural rather than a regularizer
effect. Whatever caps selection there is most likely the same mechanism behind the green
channel's TP edges 6841 → 4808 at `ss0.4`. **This is a candidate-graph question (exclusion
sets, GT annotation under `iogt_threshold`, how fragments compete with their merge-tree
roots), not a regularizer one, and it is not needed to adopt `ss0.6`** — but it should be
understood before the `spot_sigma` axis is written up as closed, since it is the actual
mechanism of the interior optimum.

#### Follow-on work this adopts (in order)

1. **Re-tune nothing else first.** `flow_l4w25`, `max_edge_distance` 35, `size_threshold`
   0 and `ablate_curvature` were held fixed across all four arms, so they transfer.
2. **`01_train_t10` must be regenerated on `ss0.6_os1.0` and `r07` refit.** The two
   cadences are only comparable while their segmentation is identical, and t10's seg was
   pinned to `otsu_ss1.0_os1.0` on purpose. Until that is done, **no t30/t10 comparison in
   this log is valid against the new operating point.**
3. **A `ss0.5_os1.0` k = 15 arm would bracket the optimum properly.** Its pool should sit
   near `ss0.6`'s (~85k labeled), so expect it to run like `ss06_k15` did (~7.5 h, inside
   the 24 h walltime) rather than like `ss0.4`. Worth one job; the optimum is currently
   located only to "0.6 beats 0.8 and 0.4".
4. The `ss0.4` detection anomaly above, if the axis is going in the paper.

Tooling note, and a trap: `ssvm_sweep_table.py` and `compare_k.py` pick a run's eval with
`max(name)`, which is **alphabetical, not chronological**. The `ss1.0` runs carry both a
`t30regsweep_ctc+…` and a `manual_point5_…` eval, and `t` sorts after `m`, so a default
call silently returns **CTC** numbers for the baseline while every other arm returns point
numbers. **Pass `--eval=point5` for anything touching `t30regsweep` / `t30regsweep_lo`.**
With the filter, `r18` reproduces this log exactly (TE 0.50023 / AOGM 6389 / Det FN 387).

### Next batch — `spot_sigma` 0.5 (PREPARED 2026-11-17, not yet submitted)

Brackets the interior optimum from the side the collapse is on. The `t30seg1` sweep gains
a sixth arm `ss0.5_os1.0` (otsu, `outline_sigma` 1.0), and the fit config is
**byte-identical to the `ss0.6` arm but for `seg_result` and `regsweep_id`** — verified by
diff — so the only thing that changes between the curves is the segmentation. Same
13-point quarter-decade grid, `max_children` 15, flow `flow_l4w25`, scored point / 5 µm.

**Benchmark to beat: `t30seg_ss06_k15/regsweep_r09` — TE 0.5329 / AOGM 5408.0 / Det FN
313**, compared at matched effective reg.

- **Rank it on tracking, not on its detectability row.** The row will almost certainly put
  `ss0.5` above `ss0.6` — every pool axis was monotone down to 0.4, and `ss0.4` had the
  best pool of all four arms while being by far the worst on tracking. The table row is
  for the record.
- **The diagnostic signature to look for:** `ss0.4` lost 1008 detections beyond its floor
  with its selected node count pinned near 3500 across two decades of `ssvm_reg`. If
  `ss0.5` shows that — Detection FN in the high hundreds and *flat* in the regularizer —
  it is on the collapsed side and the optimum is between 0.5 and 0.6. If it tracks
  `ss0.6`, the optimum is at or below 0.5 and one more arm is worth it.
- **The tail may not land, and that is fine.** ss0.6 (82k labeled) did 13 points in 7.5 h;
  ss0.4 (132k) got 8 of 13 in 19.5 h. Expect ~10-14 h. **The decision band is r05-r11** —
  the whole ss0.6 Pareto front sat at effective 461 down to 26. If a point stalls, count
  its bundle iterations before resubmitting (32-38 = converged); a resubmit restarts the
  same ILP, and `sweep_ssvm_reg.py` silently skips an existing run dir.

Submit from a **login node** (one command; it chains seg → detectability → collect →
pre-flight → fit grid → evals → `--collect`, with the fit gated on the seg job):

```
bash scratch_configs/submit_ss05_nc281_hrt_01_train_t30.sh
```

Verified from the sandbox before handover: `launch_seg_sweep.py --dry-run --only
ss0.5_os1.0` submits that arm alone and the already-launched-runs guard passes on the five
existing arms; the manifest `seg_job_id` parser returns the right id on a known label; the
`ss0.6` twin config passes `preflight_ssvm_config.py` outright and `ss0.5` fails it only
on the not-yet-created segmentation directory.

**This does NOT change the operating point or unblock the t10 regeneration** — `r09` on
`ss0.6_os1.0` stands until a better arm is measured.

### Batch `t30ft1` — fine-tuning the SSVM fit (SUBMITTED 2026-11-17 15:44, jobs 155487278-89)

Perturbs the operating point `ssvm/sweeps/t30seg_ss06_k15/runs/regsweep_r09` one axis at a
time. `[base]` is its `learned_weights.toml` verbatim minus the fit-only keys, and every
run records `weights_from = "sweeps/t30seg_ss06_k15/runs/regsweep_r09"`. Spec
`scratch_configs/sweeps/t30ft1_nc281_hrt_01_train_t30.toml`, submit
`scratch_configs/submit_t30ft1_nc281_hrt_01_train_t30.sh`. Artifacts
`<D>/tracking/sweeps/t30ft1/`. **Baseline to beat: TE 0.5329 / AOGM 5408.0 / Det FN 313.**

#### The error budget this is aimed at (r09 diagnostics, read 2026-11-17)

| | count | |
|---|---|---|
| **Nodes** | 313 FN of 4660 | |
| matcher miss (one prediction covering two GT nuclei) | 238 | pool's forced-collision floor is 154, so **~84 are avoidable** |
| solver miss | 37 | addressable |
| segmentation miss | 38 | not addressable |
| **Edges** | 1046 FN of 4436 | |
| an endpoint never matched | 489 | follows from the node misses |
| **both endpoints matched** | **557** | the solver had both nodes and did not join them |
| — of which it ended a track instead | 61 | |
| — of which it started one instead | 71 | |

So ~557 edges and ~121 nodes are solver-addressable.

#### Why re-weighting the three fitted edge features cannot be the answer

Against the substitute edge the solver took instead, the correct missed edge is **worse on
all three**: drift_dist 5.92 vs 4.50, area_diff 0.374 vs 0.284, intensity_diff 26.6 vs
20.8. No reweighting reorders a pair where the substitute dominates on every feature.
(These are medians of two populations, not a paired per-edge comparison — see the
diagnostics gap below.) Hence the batch is built around **curvature, the one feature the
fit never saw**: it was ablated for tractability, since 1.06 M edge pairs are unaffordable
across 35 loss-augmented solves but fine for one.

#### Measured cost scale (stats-only pass with r09's weights)

Weight magnitudes look tiny next to hand-tuned configs because the ILP objective is
scale-invariant — only ratios matter.

```
cohesion     5907  mean 0.947  std 0.124   cost mean -5.0  std 2.5
adhesion     5907  mean 0.690  std 0.379   cost mean -0.9  std 0.6
drift_dist  76138  mean 12.818 std 8.061   cost mean  6.3  std 4.8
area_diff   76138  mean 0.678  std 0.499   cost mean  0.3  std 1.2
intensity   76138  mean 38.852 std 31.967  cost mean -0.8  std 0.4
curvature 1061880  mean 18.573 std 10.337  cost 0/0 -- OFF
```

Summed per-edge cost, measured rather than estimated (`logs/huh7_ssvm/edge_cost_stats.py`;
summing the per-term stds is wrong, the terms are correlated): **mean +5.852, std 5.048,
and only 9.1 % of candidate edges carry negative cost.** Nodes are cheap and edges do all
the gating — the mirror image of Huh7's hand-tuned regime.

#### The arms

| run | change | cost effect | aimed at |
|---|---|---|---|
| `r0_repro` | none | — | control; **gates the batch**, see below |
| `r1_curv_neutral` | curvature w 0.10, c −1.857 | mean +0.00, std 1.03 | the variant measured harmful on NC281-Fl2m and MDA231 |
| `r2_curv_encourage` | curvature w 0.10, c −3.857 | mean −2.00, std 1.03 | the slightly-encouraging variant the record calls **untested** |
| `r3_curv_strong` | curvature w 0.25, c −6.643 | mean −2.00, std 2.58 | same mean, 2.5× discrimination |
| `r4_appdis_x2` | appear 7.172 / disappear 6.293 | — | the 132 track breaks, from the other side |
| `r5_edgec_m2` | `drift_constant` −3.300 | edge offset −2.0 | lifts the 9.1 % negative-cost fraction; expect `fp_edges` to rise from 666 |

`CurvatureCost` (`src/mhat/tracking/edge_pairs.py`) charges `w × ||out_offset −
in_offset|| + c` per selected edge pair, in µm, so a positive weight prefers straight
continuations and a negative constant rewards continuing a track at all. The two are
varied independently because the record is ambiguous about which mattered: curvature at a
neutral cost mean was monotonically harmful twice, and the one success (NC281-Fl2m,
+Curvature TE 0.617) used w 100 / c −800 on a different attribute scale.

#### READ `r0_repro` FIRST — it gates everything

1. It must reproduce r09 exactly (TE 0.5329 / AOGM 5408.0 / Det FN 313). `solve_many_weights.py`
   has built, solved and written through `run_tracking.py`'s own functions since
   2026-10-12, so a mismatch means something is wrong before any arm is believed.
2. **It unblocks two diagnostics that are blank for every SSVM fit**, both because a fit is
   not a tracking run:
   - the "ILP Cost Comparison" table reads weights from the run's own `config.toml`, and a
     fit's config holds the **placeholder zeros** — so r09's paired FN-vs-substitute cost
     comparison printed all zeros;
   - **`candidate_edges.npy` is written by `run_tracking.py` / `solve_many_weights.py` and
     not by the fit path**, so the 557 both-matched FN edges could not be split into
     ILP-rejected vs never-a-candidate.
   **That split gates the batch**: if a large share were never candidates, no cost change
   can reach them and the lever is `max_children`, not costs.

#### Held back for batch 2, deliberately

`cohesion_weight` — cost std 2.5, the second-largest term in the model, and the lever on
the ~84 avoidable collisions. More negative favors fragments over merged nodes (the cost
is `num_leaves`-scaled). It is **live here**, unlike NC281-sparse where it was inert
(std 30-50 against drift's 800), but it changes which *nodes* are selected, so it reads
cleanly only after the edge-side arms — and `r0_repro`'s diagnostics may redirect it.

#### Submitted outside the sweep watcher, on purpose

The watcher **rejected** this spec: `[eval] matcher = "point" requires match_threshold`.
It imports its own deployed snapshot of `launch_sweep.py`, and that copy predates the
2026-11-12 threshold rename. Setting `match_threshold` is not a workaround — it is copied
into every eval config and the current `evaluate_tracks.py` raises on it
(`RETIRED_THRESHOLD_KEYS`, `evaluate_tracking.py:173`), so all six tracking jobs would run
and all six evals would crash. **Any point-matcher sweep has been unsubmittable through
the watcher since the rename**, which is why the last watcher-submitted t30 specs are all
still `matcher = "ctc"`. Fix when convenient:

```
bash scripts/cluster_watcher/deploy.sh && bash ~/sweep_watcher/start_watcher.sh
```

(`deploy.sh` will not clobber a tuned `policy.toml`; it writes `policy.toml.new` instead.)
Running `launch_sweep.py` directly on a login node is safe — it imports only stdlib and
`toml`, no motile/ilpy, so the login-node import segfault risk does not apply to it.

**Retested 2026-11-18 14:07 and still rejected, identically.** The watcher service itself
is healthy — it was restarted twice that day (13:13, 13:27) and its heartbeat was 4 s old
— but `t30ft2_20261118-190700` came back with the same
`[eval] matcher = "point" requires match_threshold`. **Restarting the watcher is not the
fix; `deploy.sh` is.** `start_watcher.sh` only relaunches the service, while
`deploy.sh:29` is what copies `scripts/04_tracking/launch_sweep.py` into the deployed
directory, and the watcher imports only that copy. Run them in that order, from outside
the sandbox. (The deployed directory is not visible from inside the agent sandbox by
design, so an agent can neither check nor repair this.) Until then every point-matcher
sweep goes through its own submit script.

#### Also fixed in passing

`logs/huh7_ssvm/edge_cost_stats.py` called `resolve_input_dirs`, renamed to
`resolve_inputs` (and now returning the Dataset and GT paths too). Repaired 2026-11-17 on
first reuse outside Huh7.

---

## Results — `t30ft1` batch 1, 4 of 6 arms (2026-11-18)

`r2_curv_encourage` and `r3_curv_strong` were still solving at 13:00 (48 h walltime, to
11-19 15:47); r2 sat at a 5.8 % gap after 20 h and r3 at **29 %, still at the root node**,
after 17.5 h. Stronger curvature encouragement makes this ILP sharply harder — itself a
result about that axis.

| run | change | TE | AOGM | Det FN | fn_edges | fp_edges | purity | TF |
|---|---|---|---|---|---|---|---|---|
| `r0_repro` | control | 0.53291 | 5408.0 | 313 | 1046 | 666 | 0.6090 | 0.5798 |
| **`r1_curv_neutral`** | curv w 0.10 / c −1.857 | **0.54170** | **5157.5** | **298** | **997** | 627 | **0.6152** | **0.5875** |
| `r4_appdis_x2` | appear/disappear ×2 | 0.54306 | 6278.0 | 397 | 1056 | 688 | 0.5547 | 0.5804 |
| `r5_edgec_m2` | summed edge constant −2.0 | 0.52480 | 5164.0 | 278 | 1058 | 718 | 0.5681 | 0.5674 |

**`r0_repro` reproduces `r09` exactly** (TE 0.5329125 / AOGM 5408.0 / Det FN 313), so the
base is verified and `solve_many_weights.py`'s byte-identity with `run_tracking.py` holds
on this dataset.

**`r1_curv_neutral` is the new best and improves every metric at once** — +0.0088 TE,
−250 AOGM, −15 detection misses, −49 FN edges, +0.006 purity, +0.008 TF. It also strictly
dominates the best point anywhere in the `t30seg_ss06_k15` reg grid (`r10`: TE 0.53652 at
AOGM 5672.5). **The NC281-Fl2m / MDA231 finding that neutral-mean curvature is
monotonically harmful does NOT transfer to this dataset** — the curvature memory's
"slightly-encouraging variant untested" note should be read alongside this.

`r4_appdis_x2` is the detections-for-links trade in pure form: +0.0014 TE over `r1` while
losing 99 detections, 1120 AOGM and 0.06 purity. Under "rank TE then AOGM, read Det FN per
row" it is not a winner. `r5_edgec_m2` buys the fewest detection misses (278) and loses
TE, with fp_edges up 666 → 718: **cheapening edges admits them indiscriminately.**

### What `r0_repro`'s diagnostics settled — the batch gate

```
557 FN edges with both endpoints matched
  -> 540 were candidates and the ILP rejected them
  ->  17 were never candidates
```

**`max_children` = 15 is not the binding constraint; costs are.** That is what licenses
further cost batches. The paired comparison against the substitute the solver took
instead (the version batch 1's header said was missing):

| | correct FN edge | substitute out | substitute in |
|---|---|---|---|
| drift_dist | 6.490 | 4.968 | 5.032 |
| area_diff | 0.469 | 0.366 | 0.361 |
| intensity_diff | 32.866 | 27.656 | 27.794 |
| ILP edge cost | 2.6 | 0.3 | 0.3 |
| edge + target node | −2.5 | −4.7 | — |

Both edges carry negative total cost, so neither is unaffordable — the loss is the
`MaxChildren(1)` / `MaxParents(1)` competition, decided on ~2.2 of cost.

### Why curvature beat flow — the answer, and it is not "curvature carries more signal"

1. **Curvature was never fitted.** `ablate_curvature = true` is set in every
   `t30seg_ss06_k15` fit config — required, not optional, because t30 has 1.06 M edge
   pairs at k = 15. Curvature sat at exactly 0 **by construction**; `r1` is the first time
   it was ever nonzero here. Drift is at a fitted optimum; curvature was at a placeholder.
2. **Curvature is the one feature on which the correct edge can win.** The correct missed
   edge is worse on drift, area AND intensity simultaneously, and `w · drift_dist + c` is
   monotone in `drift_dist` — so **no scaling of `drift_weight` reorders the typical
   competing pair**, and no positive reweighting of the three fitted features does either.
   Curvature (‖out_offset − in_offset‖, charged per selected edge pair) is the straight
   continuation versus the hop to a nearer neighbor, which is exactly the distinction the
   other three get wrong 540 times.

Flow still does the heavy lifting — measured cost std is drift **4.78**, cohesion 2.5,
area 1.2, curvature 1.03, intensity 0.4. **`r1`'s gain is on top of drift, not instead of
it.**

**Refined the same day, and it matters:** the pairs `r0_repro` already selects have
curvature mean 4.59 against the GT's 4.53 — the solver was *already* choosing smooth
continuations, and r1 added 32 pairs rather than straightening crooked ones. So reason 2
above is the mechanism curvature *could* act through, but most of r1's measured gain is
its constant acting as a per-interior-node continuation bonus. See "Queued — `t30ft2`",
which is built to separate the two.

## Queued — `t30ft2`, the curvature factorial (spec written 2026-11-18, not submitted)

`scratch_configs/sweeps/t30ft2_nc281_hrt_01_train_t30.toml`, submit with
`scratch_configs/submit_t30ft2_nc281_hrt_01_train_t30.sh`.

**A drift-axis version of this batch was written and dropped.** The paired diagnostics
show the correct missed edge is worse than its substitute on drift, area *and* intensity
at once, and `w · drift_dist + c` is monotone in `drift_dist`, so no scaling of
`drift_weight` reorders the typical competing pair. Two arms survive, as the interaction
that gives curvature room (`c5`, `c6`). `drift_weight` on its own is closed for this
operating point unless the monotonicity argument is shown wrong.

### The measurements that set the design (2026-11-18)

Curvature is `‖out_offset − in_offset‖` over raw centroids in µm, charged per **selected
edge pair**. On this exact graph (tools `logs/nc281_hrt_t30/{graph_stats,curv_cand,curv_sol}.py`):

| population | n | mean | med | p90 |
|---|---|---|---|---|
| all candidate edge pairs | 1 061 880 | **18.573** (std 10.337) | 16.43 | 32.82 |
| GT continuations | 4225 | **4.533** | 3.59 | 9.19 |
| `r0_repro` selected pairs | 3868 | **4.591** | 3.75 | 9.30 |
| `r1_curv_neutral` selected pairs | 3900 | 4.479 | 3.72 | 9.02 |

**The solver was already picking smooth continuations** — its selected pairs sit at 4.59
against the GT's 4.53, indistinguishable. r1 moved that to 4.48 and the fraction of
selected pairs above the candidate mean from 0.0039 to 0.0015: it cleaned up ~9 curvy
pairs and **added 32**. So r1's +0.0088 TE did not come from straightening a crooked
solution; it came from selecting more pairs at all.

**Which means r1's constant, not its weight, is doing most of the work.** At w 0.10 /
c −1.857 a pair at the selected mean costs `0.459 − 1.857 = −1.40`. r1 is a −1.40 reward
per interior node, conditioned on a smoothness signal that is weak because the pairs it
pays for were already smooth.

### The decomposition, and the missing factorial

- **weight = discrimination.** The cost gap between a smooth continuation and a curvy one
  is `w × Δcurvature`, independent of `c`. This is what flips a pair.
- **constant = continuation bonus.** What a selected pair costs in absolute terms — the
  same job as appear/disappear, charged per pair instead of per track end.

`r1` (w 0.10, bonus −1.40), `r2` (w 0.10, bonus −3.40) and `r3` (w 0.25, bonus −5.49) all
move the bonus and only `r2 → r3` moves the weight at all. The batch fills the grid:

| | bonus ≈ 0 (break-even 4.50) | bonus −1.40 / −2.80 (break-even 18.573) |
|---|---|---|
| discrimination 1.40 | `c2_w010_be045` | `r1_curv_neutral` — **done**, TE 0.5417 |
| discrimination 2.80 | `c3_w020_be045` | `c4_w020_be186` |

plus `c0_repro` (control), `c1_appdis_half` and the two interaction arms `c5_dw050_curv` /
`c6_dw075_curv` (r1's curvature with the drift weight at k = 0.50 / 0.75, mean-compensated
through `drift_constant` so the summed edge cost mean stays at +5.8515).

`c1_appdis_half` is the cheap mechanism test and should be read first: appear/disappear
halved is a continuation reward with **no curvature term and no EdgePairs**. If it
reproduces r1's gain, curvature is not the mechanism and the 1.06 M-binary machinery is
not needed for this result. (`r4_appdis_x2` doubled them and lost 99 detections; halving
is untested.)

### Break-even sets the solve time — the operational rule

Break-even curvature is `−c/w`; below it a pair is rewarded. The fraction of the 1 061 880
binaries carrying negative cost follows directly, and **it orders the observed solve times
exactly**:

| break-even | negative fraction | observed |
|---|---|---|
| 4.50 (GT/selected mean) | 2.9 % | `c2`, `c3` — expected fast |
| 18.573 (candidate mean) | 58.5 % | `r1` — converged in 13.4 h |
| ~26.6 | ~80 % | `r3` — still at the **root node**, 29 % gap, 17.5 h |
| 38.57 | 95.0 % | `r2` — 5.8 % gap after 20 h |

A near-free binary is a weak LP relaxation. **Treat the negative fraction as the cost
estimate for any curvature arm, and do not push the break-even above the candidate mean
again** — r2 and r3 cover that region and may not land. If `c2`/`c3` are *not* fast, this
rule is wrong and that is worth knowing on its own.

### Why the gains are small — a margin estimate

On the 540 rejected FN edges the substitute beats the correct edge by 0.90 of drift cost,
0.24 of area and 0.07 of intensity = **1.21 against**. r1's curvature contributes about
**+1.40** for the correct edge *if* the substitute's curvature is near the candidate mean.
Net margin ≈ +0.2 — and r1 recovered 49 of 1046 FN edges, which is what a margin that thin
looks like. At w 0.20 the curvature term is +2.80 and the net margin ≈ +1.6.
**Caveat: the substitute's own curvature has never been measured** (the diagnostics do not
report it), so 18.573 is a proxy. If `c3`/`c4` do not move, measure it rather than trying
another weight.

## `t30seg_ss05_k15` — fits done, evals never ran (2026-11-18)

The `spot_sigma` 0.5 arm segmented and is in the `t30seg1` table: recall 0.9936, misses
30, over-merge 0.0529 — between ss0.4 and ss0.6 on every pool axis, as expected, and
**ranked above ss0.6 by detectability, which means nothing here** (ss0.4 had the best pool
of all four arms and was by far the worst on tracking).

The reg sweep finished **10 of 13 fits** (r00–r09, `n_labeled` 99 626, effective reg
9963 → 56) and **r10 stalled** in the known way: started 20:07 on 11-17, still logging
Gurobi at 13:25 on 11-18 at a 0.04 % gap, ~10 bundle iterations against the 32–38 a
converged fit prints. **Do not resubmit it** — see the stall entry; a resubmit under the
same `regsweep_id` skips r00–r09 and restarts the identical solve.

**The consequence is the thing to notice:** the job body is one `&&` chain
(`preflight && sweep_ssvm_reg.py && run_evals.py && --collect`), so the 24 h walltime kill
at 14:02 on 11-18 landed inside the fit step and **`run_evals.py` never ran**. All 10
finished fits have outputs and no metrics, including the whole r05–r09 decision band
(effective 560 → 56, which is where ss0.6's entire Pareto front sat). Recovered by a
standalone job: `scratch_configs/submit_ss05_evals_nc281_hrt_01_train_t30.sh` runs
`run_evals.py --config-dir` over the 10 eval configs the fit already wrote, then
`--collect`; it gates itself on `ended(155478679)` if that job is still alive, and
`--skip-existing` makes it idempotent. **A future sweep job should run its evals in a
separate job rather than chaining them behind the fits**, exactly for this reason.

## Results — `t30ft2` curvature factorial, first 3 arms (2026-11-18 14:15)

Submitted by Jennifer with `scratch_configs/submit_t30ft2_nc281_hrt_01_train_t30.sh` at
14:09 (the watcher rejected it; see the watcher entry below). `c3`–`c6` still solving.

| run | what | TE | AOGM | Det FN | fn_edges | purity |
|---|---|---|---|---|---|---|
| `c0_repro` | control | 0.53291 | 5408.0 | 313 | 1046 | 0.6090 |
| `c1_appdis_half` | appear/disappear × 0.5 | 0.49842 | **5066.5** | **268** | 1139 | **0.6673** |
| `c2_w010_be045` | curv w 0.10, bonus removed | 0.53539 | 5593.0 | 339 | 1040 | 0.6447 |
| `r1_curv_neutral` *(t30ft1)* | curv w 0.10, bonus −1.40 | **0.54170** | 5157.5 | 298 | **997** | 0.6152 |

`c0_repro` reproduces `r09` exactly — the control passes.

### The break-even rule is confirmed, and it is a big practical win

**`c2` solved in ~2 minutes.** `r1` has the same curvature weight and took **13.4 h**. The
only difference is the constant, i.e. where the break-even sits: 2.9 % of the 1.06 M
EdgePairs binaries carry negative cost at break-even 4.50 against 58.5 % at 18.573. So the
negative fraction, not the weight, is the cost driver — a curvature arm with the
break-even at the GT/selected curvature mean is essentially free to solve.

### Correction — `c1_appdis_half` was designed on a backwards premise

The spec called it "a continuation reward with no curvature term". **That is wrong:
halving appear/disappear makes starting and ending a track cheaper, so it rewards
fragmentation.** The cheap analogue of r1's per-pair bonus is appear/disappear going *up*,
which is `r4_appdis_x2` and had already been run. c1's numbers are the fragmentation
signature exactly — TE down 0.034, fn_edges up to 1139, purity up to 0.667, Det FN down to
268 (short pure tracks keep more detections). The arm is still informative: the
appear/disappear axis is **monotone in TE**, half 0.498 → base 0.533 → double 0.543.

### What the mechanism question now looks like

The comparison that actually answers it is **r1 vs r4**, both already in hand:

| | TE | AOGM | Det FN |
|---|---|---|---|
| `r1_curv_neutral` (bonus conditioned on smoothness) | 0.5417 | **5157.5** | **298** |
| `r4_appdis_x2` (blanket continuation bonus) | 0.5431 | 6278.0 | 397 |

**Both raise TE by ~0.01; the blanket version pays 84 extra detection misses and +1120
AOGM, the conditioned version pays nothing and improves both.** And `c2` adds the other
half: discrimination *without* the bonus is worth only +0.0025 TE, against r1's +0.0088,
with AOGM and Det FN going the wrong way.

So the honest mechanism statement is: **r1 is mostly a continuation bonus, and the
smoothness conditioning is what makes that bonus free of the detection cost a blanket one
charges.** Neither "curvature helps" nor "it is just a bonus" is right on its own.
`c3` (double discrimination, no bonus) and `c4` (double both) are the remaining tests.

## The sweep watcher — TWO watchers were running (diagnosed 2026-11-18 14:14)

`deploy.sh` and `start_watcher.sh` were both re-run, and the request was still rejected
with the pre-rename message `[eval] matcher = "point" requires match_threshold` — a string
that **does not exist anywhere in the current `launch_sweep.py`** (it now says
`requires point_threshold (formerly match_threshold)`), so the rejection came from an old
snapshot.

**The cause: two watcher processes were alive at once, and the older one answered.**
`sweep_queue/status/_watcher.toml` is rewritten by whichever watcher polls, and its `pid`
field **alternates**:

```
14:13:50  pid = 940413   14:14:00  pid = 776619   14:14:10  pid = 940413   (same host)
```

while `sweep_queue/watcher.pid` names only 940413. Reading `watcher.log`: a watcher took
over a stale pidfile at 13:13:00 (→ 776619, the lower pid, started **before** the deploy),
and a second started cleanly at 13:26:59 (→ 940413, after it). Both poll
`sweep_queue/requests/`, whichever gets there first wins, and 776619 is still running the
pre-deploy launcher.

**The mechanism (corrected 2026-11-18 — an earlier version of this entry blamed
`start_watcher.sh` line 31, which is wrong: that line checks the pid it just spawned).**
The guard is `acquire_pidfile()` in `sweep_watcher.py`, and it has two gaps:

1. It treats a pidfile as live only when `host == socket.gethostname()`. **A watcher
   starting on a different host cannot check the recorded one, logs `stale pidfile ...
   taking over`, and proceeds** — which is precisely the 13:13:00 line, taking over
   `h06u04`'s pid from `h06u05`.
2. When it *does* detect a live watcher, its message was
   `another watcher (pid N) is running on H; remove <path>/watcher.pid if it is stale` —
   **it recommended deleting the pidfile**, with no way to tell whether it was stale and
   no mention that deleting it does not stop the other process. Jennifer followed it, and
   that produced the second watcher on the same host.

Both messages were rewritten on 2026-11-18 (see below).

**Fix: kill 776619 (the lower pid), keep 940413.** Then resubmit. **Do not test by
resubmitting first** — the race is nondeterministic, so a request can land on the good
watcher and succeed, which looks like "fixed" and is not.

**Check for this whenever the watcher behaves inconsistently:** read
`sweep_queue/status/_watcher.toml` a few times 10 s apart and compare `pid` against
`sweep_queue/watcher.pid`. A changing `pid`, or one that disagrees with `watcher.pid`,
means more than one watcher. The agent sandbox has its own PID namespace, so `ps` from
inside shows nothing and is not evidence either way.

### Resolved 2026-11-18 14:35 — one watcher, on a submit node, current launcher

Jennifer killed both watchers and started one from **`e02u30`, a submit host**, instead of
a compute node. Verified from inside the sandbox:

- **One watcher.** `status/_watcher.toml` held `pid = 2389539` across 7 samples over 60 s
  with no alternation, and it agrees with `sweep_queue/watcher.pid` — the disagreement
  between those two files was the original symptom.
- **Current launcher, proven end to end.** A throwaway probe spec
  (`matcher = "point"` + `point_threshold`, plus a deliberate bogus override key) was
  submitted: validation in `launch_sweep.py` runs the eval-threshold check (~line 245)
  *before* the override-key check (~line 269), so an old snapshot would have rejected it
  with `requires match_threshold`. It instead came back with
  `run 'probe' sets 'probe_sentinel_key', which is neither in [base] nor a known optional
  key`, i.e. it got past the threshold check. **Point-matcher sweeps go through the
  watcher again.** The probe is rejected before any directory is created or any `bsub`
  runs, so it submits nothing; it was deleted afterwards.

**RETRACTED 2026-11-18, same day — the submit host is NOT its home.** Claude suggested
moving it there to stop it dying with each compute allocation, arguing from the hints
page's "job submission commands and lightweight orchestration scripts that manage, monitor,
or submit jobs". **The cluster admins terminated it and emailed Jennifer: no Python on a
submit host at all.** The watcher only polls a directory every 20 s and shells out to
`bsub`/`bjobs`/`bkill`, and that did not matter. The page says *scripts* — invoked and
finished — and is silent on persistent daemons; reading that silence as permission was the
error. **The watcher belongs on a compute node under an LSF allocation, where it already
was.** The repeated `stale pidfile ... taking over` lines across `h06u01`/`h06u04`/`h06u05`
are the cost of that, not a problem to fix by relocating it; if the churn is worth fixing,
fix it with a long-walltime interactive job. Recorded in memory under
`feedback_no_compute_on_login_node.md`.

**Still worth watching:** an earlier submit-host attempt (pid 2385099, 14:31:19) was
already stale by 14:33:11, i.e. it died within two minutes. If the current one was not
started detached (`nohup`/`setsid`/`tmux`), it will die when that shell exits. Re-check
`status/_watcher.toml` is still advancing after logging out.

### Watcher script changes, 2026-11-18 — NOT YET DEPLOYED

Jennifer's call, both in `scripts/cluster_watcher/`. **Neither takes effect until
`bash scripts/cluster_watcher/deploy.sh` is re-run and the watcher restarted** — the
running watcher only ever uses its deployed snapshot, which is the same trap that cost
today's afternoon. Neither touches `policy.toml` or any limit.

- **`start_watcher.sh` now REFUSES to start outside an LSF job on its first execution
  host**, where it previously printed a warning and carried on. Rationale in the file: on
  a login node or submit host the admins terminate it (e02u30, 2026-11-18). The message
  prints `hostname` / `LSB_JOBID` / `LSB_HOSTS` and the `bsub -Is` recipe. The host test
  was also simplified — `${LSB_HOSTS%% *}` already handles the repeated-per-slot form, so
  the extra `-a` clause went, and it is split over two assignments so `set -u` cannot trip
  on an unset `LSB_HOSTS`. Verified both ways: passes inside this LSF session, refuses
  with `LSB_JOBID`/`LSB_HOSTS` unset.
- **`acquire_pidfile()`'s refusal no longer tells you to delete the pidfile.** It now says
  not to, explains that deleting it does not stop the other watcher and yields two that
  take turns answering requests with different `launch_sweep.py` snapshots, and gives
  `pgrep -af sweep_watcher.py` / `kill <pid>` instead. It also notes that a pidfile from a
  dead watcher is taken over automatically, so it never needs removing by hand.
- **The cross-host `stale pidfile ... taking over` warning now says it is a guess**, names
  both hosts, and tells you to check with `ssh <host> pgrep -af sweep_watcher.py` — gap 1
  above is unfixable from a different host, so the message is the only mitigation.

## Results — `spot_sigma` 0.5 (`t30seg_ss05_k15`), and the axis closes (2026-11-18)

Jennifer submitted the recovery job (`155548232`); it scored all 10 finished fits in
466 s and wrote `regsweep_summary.json`. r10-r12 are `missing` — r10 is the stalled fit,
r11/r12 never started. **The missing tail does not matter, and the sweep says so itself:
ss0.5's TE turned over at r08** (0.52953) and fell at r09 (0.52908), so it is past its
optimum, not truncated short of one.

| | ss0.5 best (`r08`, eff 100) | ss0.6 best TE (`r10`, eff 26) | ss0.6 operating point (`r09`, eff 46) |
|---|---|---|---|
| TE | 0.52953 | **0.53652** | 0.53291 |
| AOGM | 5803.5 | 5672.5 | **5408.0** |
| Det FN | 348 | 338 | **313** |

**`spot_sigma` 0.6 stands. ss0.5 is worse.** At matched effective reg ss0.6 wins **AOGM at
every one of the 9 paired points** (5803.5 vs 5405.5 at eff ~100; 6009.5 vs 4953.0 at eff
~500) and **Det FN at every point** (348 vs 307; 357 vs 255). TE is the only mixed column —
ss0.5 leads by 0.006-0.013 through the middle of the grid (r05-r08) — but it peaks lower,
and ss0.6 overtakes it from r09 down.

**The axis is now bracketed on both sides**: 1.0 → 0.8 → 0.6 improves TE, AOGM, Detection
FN and `fn_edges` together; **0.5 is worse on AOGM and detections everywhere and peaks
lower on TE**; 0.4 collapses. The interior optimum is located to **[0.5, 0.8] with 0.6 the
best measured point**, which retires the "`spot_sigma` 0.5 and 0.7 are unmeasured" item.
**0.7 remains unmeasured** and is the only refinement left on this axis; it sits between
two points that are both worse than 0.6, so the expected gain is small — not worth a 7.5 h
arm unless something else makes the segmentation worth revisiting.

Detectability ranked ss0.5 **above** ss0.6 (recall 0.9936 vs 0.9921, misses 30 vs 37,
over-merge 0.0529 vs 0.0686) and was wrong again, in the same direction as ss0.4. That is
now three arms where the pool ranking inverts against tracking — **the detectability table
is a record, not a ranking, on this dataset.**

**Operational note for the next sweep job.** This cost a day: the sweep ran
`fits && evals && --collect` as one `&&` chain, so the walltime kill landed inside the fit
step and the 10 finished fits sat unscored. **Submit the evals as a separate job** gated on
`ended(<fit job>)`, the way `scratch_configs/submit_ss05_evals_nc281_hrt_01_train_t30.sh`
does, so a killed fit step never costs the scoring of what did finish.

---

## Results — `01_train_t10` regenerated at `ss0.6_os1.0` (2026-11-19)

Seg `segmentation/otsu_ss0.6_os1.0`, 218 s on 4 `local` slots, 10.2 GB peak (the 14.9 GB
seen on `01_train_t10_green` did not recur; 4 slots was ample). Parameter-identical to
t30's adopted `sweeps/t30seg1/runs/ss0.6_os1.0` — `diff` of the two configs shows only
`raw_path`, `output_dir` and `exp_uid`. Detectability scored under the dataset's own eval
rule (point / 5 um against `gt/manual`), pool gates mirroring `regsweep_r07`
(`size_threshold` 0, merge cost 0.0-1.0), `cell_volume` 140 voxels measured on this
dataset's own GT (median over frames 0/30/60/90, n = 454 — the same number t30 uses,
because t30's GT is these frames).

**The t10 pool moves exactly as t30's did.** 13,996 GT nodes over 120 frames:

| | pool recall | undetectable | collisions | over-merge | offset p90 | cand. volume med / p90 |
|---|---|---|---|---|---|---|
| `otsu_ss1.0_os1.0` | 0.9867 | 186 | 1426 (0.1019) | 1494 (**0.1082**) | 1.95 | 157 / 289 |
| **`otsu_ss0.6_os1.0`** | **0.9924** | **106** | 920 (**0.0657**) | 984 (**0.0708**) | 1.20 | 152 / 250 |

Per-node diff vs the ss1.0 baseline: **+86 gained / −6 lost = net +80**. On both segs all
undetectable nodes are genuinely absent from every union of fragments — 0 would be
rescued by ungating the merge tree, so this is a segmentation limit, not a filter one.
75 of the remaining 106 are near misses.

Side by side with t30's arm of the same axis (4663 GT nodes, 40 frames):

| | recall ss1.0 → ss0.6 | misses | over-merge | gained / lost |
|---|---|---|---|---|
| `01_train_t30` | 0.9882 → 0.9921 | 55 → 37 | 0.1025 → 0.0686 | +22 / −4 |
| `01_train_t10` | 0.9867 → 0.9924 | 186 → 106 | 0.1082 → 0.0708 | +86 / −6 |

The two cadences agree on every column, which is the expected result and not a new
finding: t30 is t10 subsampled stride 3, so the same parameters segment the shared frames
identically. The small residual differences (t10 slightly lower recall and slightly higher
over-merge at ss1.0) come from the two intermediate frames t30 never sees and from merge
costs being normalized over 120 frames rather than 40.

**The merge tree grew modestly, not explosively** — fragments per frame 97/108/117 →
105/119/127 at t = 0/60/119 (+9 %), merge-history rows 2550 → 3675 (+44 %). That is the
signature of 0.6 as an interior optimum, against the near-doubling `ss0.4` produced on the
green channel.

**This changes no t10 RESULT yet, and the table above must not be read as one.**
Detectability scores the pool; it has ranked the wrong arm first three times on this
dataset. The t10 operating point remains `ssvm/sweeps/t10regsweep_k05/runs/regsweep_r07`
on `otsu_ss1.0_os1.0` until the reg sweep is re-run against the new segmentation.

Artifacts: `scratch_configs/segmentation/NC281-high-resT/01_train_t10/otsu_ss0.6_os1.0.toml`,
`scratch_configs/evaluation/NC281-high-resT/01_train_t10/detectability_point5.toml`,
`scratch_configs/submit_seg_ss06_nc281_hrt_01_train_t10.sh`;
`detectability.json` + `detectability_vs_baseline.json` under each seg run.

---

## Results — `01_train_t10` refit on `ss0.6` (`t10seg_ss06_k05`, 2026-11-19)

Fits job 155600105: 13/13, `Successfully completed`, **5110 s (1.42 h) at 4.6 GB**, no
stall anywhere on the grid — t30's pathology (fit time growing ~2.5x per quarter-decade
step, weakest points parked 9-14 h in one ILP) did **not** appear on this graph. Evals as
a separate job gated on `ended()`, 2708 s, 26/26 scored. Candidate graph 17674 nodes /
83393 edges against ss1.0's 15437 / 72362; `n_labeled` 101k against 87,799, so equal
`ssvm_reg` regularizes ss0.6 ~15 % harder — under a tenth of a grid step, which is why
the matched-`ssvm_reg` and matched-effective readings agree.

**`ss0.6` dominates `ss1.0` at every one of the 13 matched points**, on TE, AOGM,
Detection FN, `fn_edges` and Edge Recall simultaneously. Not a trade: a sweep.

| | TE | AOGM | Det FN | Det FP | fn_edges | EdgeRec |
|---|---|---|---|---|---|---|
| ss1.0 `r07` (old operating point) | 0.56148 | 16393.0 | 1276 | 29 | 2076 | 0.84923 |
| ss1.0 best TE (`r08`) | 0.56250 | 16635.5 | 1296 | 25 | 2093 | 0.84799 |
| **ss0.6 `r06`** (recommended) | **0.60142** | **11281.5** | **843** | 145 | 1557 | 0.88692 |
| ss0.6 TE argmax (`r10`) | 0.60956 | 12877.0 | 999 | 44 | 1612 | 0.88293 |
| ss0.6 AOGM min (`r02`) | 0.55008 | 10856.5 | 755 | 297 | 1753 | 0.87269 |

**Why the AOGM gap is ~30 % while Det FP goes the other way:** ss0.6 trades a few FP
detections for many fewer FN, and the CTC weights price FN at 10 and FP at 1. At `r06`,
433 fewer FN (843 vs 1276) saves 4330 while 112 extra FP costs 112.

**THE OPERATING POINT IS NOT YET CHOSEN — Jennifer's call.** Strict TE-then-AOGM gives
**`r10`** (TE 0.60956). But TE is a **plateau from `r06` to `r12`** — 0.60142, 0.59910,
0.60295, 0.60694, 0.60956, 0.60731, 0.60338, a spread of 0.008.

**REVISED 2026-11-19 to the UNWEIGHTED AOGM** (the house metric; see the AOGM section at
the end of this log). The two weightings disagree about where AOGM bottoms, because CTC's
10:1 FN-node premium pulls toward strong regularization while the unweighted sum lets the
steeply falling FP terms (`fp_nodes` 328 → 30 across the grid) pay for rising FN:

| | AOGM min | TE there |
|---|---|---|
| CTC-weighted | `r02` (10856.5) | 0.55008 — 0.05 BELOW the plateau |
| **unweighted** | **`r07` (2888)** | 0.59910 — inside the plateau |

**`r07` is the recommendation**: it is the unweighted-AOGM minimum of the whole grid AND
sits in the TE plateau. `r06` (2916) and `r08` (2907) are within 1 % of it, so the choice
among those three is not load-bearing; `r10` (TE argmax) costs +192 unweighted AOGM and
156 extra detection misses for +0.008 TE. The earlier `r06` recommendation was made on
the CTC-weighted AOGM and is superseded.

`ss0.6` still dominates `ss1.0` at every matched index under the unweighted AOGM too —
best-to-best 2888 against 3860, and the ss1.0 unweighted minimum sits at `r05` (3860).

**The cadence comparison is now possible again**, on parameter-identical segmentations
(t10 `otsu_ss0.6_os1.0`, t30 `sweeps/t30seg1/runs/ss0.6_os1.0`; `max_children` 5 vs 15 is
structural and intended). Against t30's operating point
`t30seg_ss06_k15/regsweep_r09` (TE 0.5329 / AOGM 5408.0 / Det FN 313), at t10 `r06`:

| | TE | AOGM / GT node | Det FN rate |
|---|---|---|---|
| `01_train_t30` (30 s, 4663 GT nodes) | 0.5329 | 1.160 | 0.0671 |
| `01_train_t10` (10 s, 13996 GT nodes) | **0.60142** | **0.806** | **0.0602** |

**Raw AOGM and Det FN must be normalized before any cadence comparison** (t10 has 3x the
GT nodes); TE is already an edge-duration fraction and compares directly. On all three,
10 s beats 30 s, which is the expected direction — smaller inter-frame displacement —
and is now measured rather than assumed.

Still open: this is TRAIN only. There is no hand-tuned t10 control, so "SSVM beats
hand-tuning" remains untested at 10 s, and **no `01_test_t10` exists at all**.

### Where the remaining error is, at `t10seg_ss06_k05/regsweep_r06` (2026-11-19)

Error counts: `ns_nodes` 0, `fn_nodes` 843, `fp_nodes` 145, `fp_edges` 371,
`fn_edges` 1557, `ws_edges` 0. **Unweighted AOGM = 2916** (CTC-weighted: 11281.5).

| term | count | share of UNWEIGHTED | share of CTC-weighted |
|---|---|---|---|
| fn_edges | 1557 | **53.4 %** | 20.7 % |
| fn_nodes | 843 | 28.9 % | **74.7 %** |
| fp_edges | 371 | 12.7 % | 3.3 % |
| fp_nodes | 145 | 5.0 % | 1.3 % |
| ns_nodes / ws_edges | 0 | 0 % | 0 % |

**The weighting changes the headline.** Under CTC weights the answer is "missing
detections, 74.7 %"; under the unweighted AOGM it is "missing links, 53.4 %", because
CTC's 10:1 FN-node premium is what made nodes dominate. **The unweighted reading is the
one that counts here.**

**But the CAUSE is the same either way — it is one error counted twice.**
`fn_nodes_report.txt` classifies the 843 node misses as **109 segmentation** (no
candidate within 5 um), **51 solver** (candidate existed, not selected) and **683
matcher** (an object WAS selected within 5 um but could not be paired). And
`diagnostics_summary.json` splits the 1557 FN edges into **1254 with an unmatched
endpoint** and only **303 with both endpoints matched**. So, on the unweighted AOGM:

- **71.9 % traces to unmatched GT nodes** (843 nodes + 1254 of the FN edges = 2097/2916).
- **Genuine link failures: 10.4 %** (303 edges with both endpoints matched).
- **Solver-addressable rises to ~29.8 %** under unweighted (303 + 51 + 371 + 145 = 870),
  against ~8.5 % under CTC weights. The difference is entirely the FP terms, which CTC
  discounts 10:1 against FN nodes and which the solver CAN trade away with cost changes.
  So dropping the CTC weighting roughly triples the share of the error that cost tuning
  can reach — though segmentation is still the larger half.

**The matcher misses are two nuclei sharing one predicted object.** Measured directly on
`pred_seg.zarr` (15 frames, every 8th, 1746 GT nodes, GT centroids mapped world -> voxel
with the geff axis scales, 3^3 fallback): **88 predicted labels are claimed by 2+ GT
nodes, holding 179 GT nodes, so 91 GT nodes (5.21 %) are structurally unmatchable** -
against an overall FN rate of 843/13996 = 6.02 %. That is **87 % of all detection
misses**. The same sample puts 1.20 % of GT nodes on no predicted label at all, against
the report's (109+51)/13996 = 1.14 %. The two independent accounts agree.

**There is real solver headroom hiding inside the "matcher" class.** Detectability put
the POOL collision rate at 920 GT nodes in 456 blobs, i.e. 464 nodes (3.32 %) that no
selection could separate because their *tight* candidate is already shared. The solution
shows 5.21 %. The ~1.9 pp gap (~265 nodes) is the solver choosing a COARSER merge-tree
node than the pool required - those are counted as matcher misses, not as the 51 "solver
misses", so the solver-addressable share is larger than that 51 suggests. Caveat: pool
collision is defined on the tight candidate and this is defined on the selected object,
so treat ~265 as an estimate, not a measurement of the same quantity.

**Implication for what to try next.** The lever is splitting fused nuclei, not costs.
`spot_sigma` 1.0 -> 0.6 already cut pool collisions 0.1019 -> 0.0657, and t30 showed 0.4
collapses, so more `spot_sigma` is not it. The candidate-graph / merge-tree question (why
a fused root beats its split children in the ILP, and whether cohesion/adhesion is
paying for it) is the one with ~265 nodes behind it.

### AOGM: the UNWEIGHTED one is the default (Jennifer, 2026-11-19)

`evaluate_tracking.py` registers two AOGMs and **they are not interchangeable**:

| config key | class | weights |
|---|---|---|
| `"aogm"` | traccuracy `AOGMMetrics` | **all weights 1** — the plain error count |
| `"f1_aogm"` | `F1AOGMMetrics` | CTC: ns 5, fn_node 10, fp_node 1, fp_edge 1, fn_edge 1.5, ws 1. Equals `CTCMetrics.AOGM` |

**THE RULE.** The **unweighted** AOGM is the one we optimize and plot. The CTC-weighted
one is reported only where the comparison is against a **published CTC result we cannot
recompute** — expected to be TRIC vs Ultrack. Everywhere else the competitor results
were generated in house, so there is no published number to match and no reason to adopt
CTC's 10:1 FN-node premium.

**No re-evaluation is ever needed to switch.** `F1AOGMMetrics` emits all six raw counts
(`ns_nodes`, `fn_nodes`, `fp_nodes`, `fp_edges`, `fn_edges`, `ws_edges`) alongside the
weighted scalar, and the counts are weight-independent. Unweighted AOGM = their sum.

**Audit of what the repo actually plots (2026-11-19):**
- `scratch_configs/evaluation/Fluo-C3DL-MDA231/mhat_vs_competitor_mda231_02.toml` had an
  AOGM panel on `["F1AOGMMetrics", "AOGM"]` (CTC). **FIXED** — now six `json_paths`
  summed, no weights. `mhat_vs_competitor_mda231.py` sums `json_paths` unweighted, so no
  code change was needed.
- `scripts/05_evaluation/collect_gt_amount.py:81` reads `("aogm", ["CTCMetrics", "AOGM"])`,
  which feeds the GT-amount curve. **STILL CTC-WEIGHTED — open, needs Jennifer's go-ahead**
  (tracked script; switching means re-running `--collect`, not re-running any eval).
- Clean already: `configs/evaluation/trackmate_vs_mhat.toml` and
  `ultrack_vs_mhat_nk_cells.toml` (TE/TF/recalls, no AOGM); `merge_ablation_f1aogm.py`
  (AOGM panel dropped 2026-10-19); `mhat_vs_competitor_huh7.py` and
  `..._nk_cells.py`, which read COUNTS only — but note `mhat_vs_competitor_nk_cells.py`
  documents a `weights = [10.0, 5.0, 1.5, 1.0]` CTC example and its spec is no longer on
  disk, so if that figure is rebuilt, **omit `weights`** (it defaults to 1).
- `primary_nk_cells` evals (`nknone`/`nkabl`/`nkadd`) already use `metrics = [..., "aogm"]`,
  i.e. the unweighted one — verified: `nknone/runs/drift_only_repro` reports 26596, the
  exact unweighted sum, against 27031.0 CTC-weighted. That is now the house standard
  rather than the exception.
- A grep for `"aogm"` in `configs/` hits `solver_ablation.toml` / `solver_addition.toml`,
  but those are **false positives** — the match is inside eval DIRECTORY names like
  `wzff_basic+f1_aogm+track_overlap_...`.

### Next batch prepared: `t10ft1` — split the wrong-merge-level nodes (2026-11-19)

**Not yet submitted.** Spec `scratch_configs/sweeps/t10ft1_nc281_hrt_01_train_t10.toml`,
submit `scratch_configs/submit_t10ft1_nc281_hrt_01_train_t10.sh`. 8 arms off
`t10seg_ss06_k05/regsweep_r07`'s fitted weights, one axis each. Dry run clean against the
repo launcher. **This one IS watcher-submittable** (it is a `launch_sweep` spec), with the
caveat that the watcher's snapshot rejected `point_threshold` on 11-17 and 11-18.

**New diagnostic: `logs/nc281_hrt_t10/merge_level_report.py`.** The standard table cannot
see this failure — a nucleus fused with its neighbour inside one selected object scores
as an ordinary Detection FN. The script maps GT centroids into `pred_seg.zarr` (geometry
join, geff axis scales, 3^3 fallback) and splits the collisions into:
- **forced**, the pool's own floor, `(n_markers_collided − n_collisions) / n_gt` from
  `detectability.json` — **0.0332** at ss0.6. Note this is the EXCESS, not
  `collision_rate` (0.0657), which counts every node in a blob although one of them can
  still match; using the raw rate makes a perfect solver look twice as good as the floor.
- **avoidable**, rate − floor: the solver took a coarser merge-tree node than it had to.

| run | merge-level rate | avoidable | ≈ nodes |
|---|---|---|---|
| `regsweep_r06` | 0.0521 | **+0.0190** | ~265 |
| `regsweep_r07` | 0.0533 | **+0.0201** | ~281 |

(`r06` is slightly better on merge level while worse on unweighted AOGM — noted, not
acted on. Stride 8, 1746 of 13 996 GT nodes.)

**Why the arms scale WEIGHTS and never constants.** `LeavesScaledNodeSelection` charges
`num_leaves * (weight * attribute + constant)` and leaf counts add up the tree, so **the
constant is exactly leaf-neutral**: it cancels between a parent and its children and
cannot move the merge level at all. Only `weight * attribute` discriminates. cohesion =
`1 - last_merge_cost` (fragments 1), so an over-merged parent has LOW cohesion and its
children HIGH; with the fitted `w_coh = -2.081` negative, a **more negative** `w_coh` is
the direct "prefer the split" lever.

**Sizing, from the graph's own attributes under r07's weights** (derived — the fit log
prints the table with placeholder zero weights):

| | attr mean / std | cost mean | cost std |
|---|---|---|---|
| cohesion (per leaf) | 0.953 / 0.108 | −2.752 | 0.225 |
| adhesion (per leaf) | 0.678 / 0.389 | −0.627 | 0.081 |
| drift_dist | 7.082 / 6.210 | +4.811 | 5.678 |
| area_diff | 0.585 / 0.472 | −0.450 | 0.980 |
| intensity_diff | 30.928 / 27.992 | −1.303 | 0.327 |
| **summed per edge** | | **+3.06** | (stds do not add) |

An over-merged parent ~2 sigma low in cohesion gives Delta_coh ~ 0.26, worth only
2.081 x 0.26 = **0.54 per leaf**, while splitting buys ~one extra selected edge per frame
at **+3.06** each. Hence `w_coh` must reach ~11.5 (**~5.5x** the fitted value) before the
discrimination is worth one edge — so x2/x4 would have been too timid. Arms: `f0_repro`,
`f1_cohw_x2`, **`f2_cohw_x6`** (the sized estimate), `f3_cohw_x16` (deliberate
overshoot), `f4_adhw_x4`, `f5_coh6_adh4`, `f6_appdis_half`, `f7_edgec_m1`.

**CORRECTED 2026-11-19 (Jennifer): `f6_appdis_half` tests the WRONG DIRECTION for TE,
and two upward arms were added mid-flight** (`f8_appdis_x2`, `f9_appdis_x4`, submitted
with `--only` so the running arms are untouched; the sweep is now 10 arms).
`target_effectiveness` scores the longest CONTIGUOUS matched stretch of each GT track
over that track's length, so **one break costs far more than a wrong link**, and RAISING
appear/disappear lengthens tracks. t30 already measured the axis as monotone in TE —
half 0.498 → base 0.533 → double 0.543 (`t30ft1/r4_appdis_x2`, the best TE in that
batch) — bought with +84 detection misses and +1120 AOGM. This dataset ranks TE first
and AOGM second, so that is the trade worth measuring. `f9` brackets above t30's 2x,
which was never exceeded there, because 10 s displacements are smaller and breaks rarer,
so the optimum may sit higher.

**[SUPERSEDED 2026-11-19 — see "CORRECTIONS" at the end of this log. Appear/disappear is
NOT irrelevant to the merge level: it is one of the strongest levers measured, in the
UNHELPFUL direction (raising it increases fusion 734 -> 882). The reasoning below is
wrong on both the sign and the mechanism.]**

**APPEAR/DISAPPEAR PULLS AGAINST THE MERGE-LEVEL GOAL — keep the two questions apart.**
Splitting a fused node yields two tracks where there was one, so it pays an extra appear
AND disappear: cheap appear/disappear helps splitting, dear helps TE. The knob cannot
serve both. Read `f6`/`f8`/`f9` on TE only and do NOT count them toward `avoidable`;
read the cohesion arms on `avoidable`. The original note below stands for the
merge-level question specifically and is why `f6` was placed in this batch at all:

**[FALSIFIED 2026-11-19 — measured, see CORRECTIONS. Raising appear/disappear moves
fusion monotonically 734 -> 776 -> 830 -> 882. Not inert; strongly harmful.]**

**Falsifiable prediction: appear/disappear is near-inert for THIS target.** Splitting a
pair fused for the whole movie costs one extra appear + disappear = **4.91 once**, against
~1 extra edge per frame x 120 x 3.06 = **~367**. That is 1.3 %. `f6` is in the batch
because the axis was asked for and is cheap, not because it should win; on t30,
`c1_appdis_half` cost 0.035 TE by rewarding fragmentation generally. `f7` tests the other
half: if edges are what make splitting unaffordable, a cheaper edge constant moves the
merge level with cohesion untouched — which would redirect the campaign from node costs
to the edge budget.

**What counts as a failure rather than a null:** if every arm leaves `avoidable` near
+2.0 pp while TE/AOGM move, the merge level is not cost-reachable and the next step is the
candidate graph (exclusion sets, `iogt_threshold` annotation), not more weights.

**`[lsf]` TRAP, found by the watcher on 2026-11-19.** `launch_sweep.py` reads
`lsf.get("queue", "local")` and **silently ignores every other `[lsf]` key**, so a spec
written with `track_queue` / `eval_queue` passes `--dry-run` and prints `-q local` — from
the DEFAULT, not from the spec. Had the intended queue been anything but `local`, the
sweep would have run on the wrong queue with no warning anywhere. The sweep watcher
rejects unknown `[lsf]` keys, which is the only reason this surfaced. Use a single
`queue`. **`t30ft1` and `t30ft2` carry the same latent mistake** (harmless there, since
they wanted `local` too, and both were rejected on an earlier check before reaching it).

Also worth recording because it contradicts what this log said on 2026-11-18: **the
watcher's snapshot is NOT stale on the threshold rename.** It accepted `point_threshold`
here and only then complained about `[lsf]`, so the earlier `t30ft1`/`t30ft2` rejections
(`matcher = "point" requires match_threshold`) came from a snapshot that has since been
redeployed. Nothing needs renaming to suit it.

**A `--dry-run` DOES write `track_configs/`, `eval_configs/` and `logs/`** — it withholds
only `runs/` and `manifest.toml`. So a dry-run leaves a sweep directory behind that looks
launched and is not. It does not block the real launch (the refusal checks `runs/`), and
it is never a reason to delete the directory.

## Results — `t10ft1`, the wrong-merge-level batch (2026-11-19)

`f0_repro` reproduces `regsweep_r07` **bit-identically** (TE 0.59910 / AOGMu 2888 /
fn 860 / fp 109 / fn_edges 1542 / fp_edges 377 / purity 0.8442), so the batch is
readable. AOGM below is the UNWEIGHTED one. `f8`/`f9` still running.

| arm | TE | AOGMu | fn_nod | fp_nod | fn_edg | fp_edg | purity | **avoidable** |
|---|---|---|---|---|---|---|---|---|
| `f0_repro` = r07 | 0.59910 | 2888 | 860 | 109 | 1542 | 377 | 0.8442 | +0.0201 |
| `f1_cohw_x2` | 0.59656 | **2868** | 782 | 169 | 1539 | 378 | 0.8456 | +0.0178 |
| `f2_cohw_x6` | 0.58370 | 3010 | 741 | 285 | 1597 | 387 | 0.8435 | +0.0167 |
| `f3_cohw_x16` | 0.54507 | 3372 | 717 | 553 | 1715 | 387 | 0.8391 | **+0.0155** |
| `f4_adhw_x4` | 0.59757 | 2896 | 846 | 129 | 1542 | 379 | 0.8429 | +0.0178 |
| `f5_coh6_adh4` | 0.57673 | 3065 | 736 | 327 | 1613 | 389 | 0.8394 | +0.0167 |
| `f6_appdis_half` | 0.58167 | 2925 | 774 | 210 | 1609 | 332 | **0.8702** | +0.0172 |
| **`f7_edgec_m1`** | **0.59975** | 2874 | 826 | 130 | 1526 | 392 | 0.8333 | +0.0184 |

### The cohesion lever WORKS, and is not worth using

Every prediction about the mechanism held. `cohesion_weight` moves the merge level
monotonically — avoidable 0.0201 -> 0.0178 -> 0.0167 -> 0.0155 and fn_nodes
860 -> 782 -> 741 -> 717 across x1/x2/x6/x16 — so stronger negative cohesion really
does split over-merged nodes. **But it is UNSELECTIVE**, and that is the finding:

- **fp_nodes 109 -> 169 -> 285 -> 553.** From base to x16, 143 detections are recovered
  and **444 false positives created: about 3 bad splits per good one.**
- In the sampled frames only **8 fewer GT nodes share an object (93 -> 85)**, ~64
  movie-wide of the ~281 avoidable, while 444 FPs appear. The solver is overwhelmingly
  splitting nodes that were already correct.
- x16 closes **23 % of the gap** and costs **0.054 TE**. TE falls monotonically the whole
  way; nothing on this axis is free.

Cohesion has no idea WHICH merge is wrong. It globally prefers tighter nodes, so the
price of reaching the few genuinely fused ones is shattering many correct ones. **Do not
pursue cohesion as a merge-level lever.**

### Two things that contradicted the predictions

- **Adhesion was NOT inert.** `f4_adhw_x4` reaches the same avoidable as `f1_cohw_x2`
  (+0.0178) far more cheaply — +20 fp_nodes against +60, TE −0.0015 against −0.0025 —
  despite its cost spread being 0.081/leaf against cohesion's 0.225. Per unit of
  merge-level improvement adhesion is the more efficient of the two node attributes.
  The header's "its fitted weight may simply be under-weighted" guess looks right, and
  adhesion x8/x16 is the untested direction.
- **`f7_edgec_m1` is the only arm that beats the base on EVERYTHING**: TE 0.59975
  (best in batch), AOGMu 2874, avoidable +0.0184, fn_edges 1526 (best). A −1.0 shift on
  the edge constant against a mean of +3.06 improves detection, linking AND merge level
  at once. Small, but free — where every cohesion arm paid.

### What this says about the next step

The spec's own failure criterion was "if every arm leaves avoidable near +2.0 pp while
TE/AOGM move, the merge level is not cost-reachable". The outcome is the partial version:
avoidable IS reachable, but only weakly and never cheaply — best case 23 % of the gap for
0.054 TE. **So node costs are not the route to those ~281 nodes, and the candidate graph
is** (exclusion sets, `iogt_threshold` annotation, whether a fused root should be
mutually exclusive with its split children rather than merely more expensive).

The cheap follow-on is the OTHER axis: `f7` says the edge budget is under-tuned at the
fitted point, and it was a single untuned step. A short edge-constant sweep
(−0.5 / −1.0 / −2.0 / −3.0) is the highest value-per-job left on this operating point.
`f1_cohw_x2` is also worth remembering as the **AOGMu minimum of the batch** (2868) if
the selection metric ever moves from TE-first to AOGM-first.

### The appear/disappear axis — Jennifer's hypothesis confirmed, with an interior optimum

| appear/disappear | TE | AOGMu | fn_nod | fp_nod | purity | TF |
|---|---|---|---|---|---|---|
| x0.5 (`f6`) | 0.58167 | 2925 | 774 | 210 | 0.8702 | 0.6461 |
| x1 (`f0` = r07) | 0.59910 | 2888 | 860 | 109 | 0.8442 | 0.6641 |
| **x2 (`f8`)** | **0.60760** | 3103 | 957 | 55 | 0.7860 | 0.6602 |
| x4 (`f9`) | 0.59859 | 3498 | 1086 | 25 | 0.7051 | 0.6444 |

**Raising appear/disappear raises TE, exactly as predicted from what TE measures** — it
scores the longest CONTIGUOUS matched stretch per GT track, so a break costs far more
than a wrong link, and dearer track ends mean fewer breaks. The axis is monotone up to
x2 and turns over by x4, so the t30 reading ("monotone in TE") was only monotone because
it was never swept past x2. **Optimum is bracketed at x2 on t10.**

The price is detections, cleanly: fn_nodes 860 -> 957 -> 1086 while fp_nodes falls
109 -> 55 -> 25, i.e. the solver keeps tracks alive through gaps instead of ending them,
and AOGMu rises 2888 -> 3103 -> 3498. Purity falls hard (0.8442 -> 0.7051) because longer
tracks absorb more foreign fragments. **Pure TE-first selection picks `f8`; TE-then-AOGM
picks the base**, so this axis is where the metric order actually bites.

**IT IS PARTLY REDUNDANT WITH `ssvm_reg`.** `f8` (TE 0.60760 / AOGMu 3103 / fn 957 /
fp 55) is nearly the same point as `t10seg_ss06_k05/regsweep_r10` (TE 0.60956 /
AOGMu 3080 / fn 999 / fp 44), which the reg sweep reached by weakening the regularizer
instead. Both trade detections for continuity, and the reg grid got there very slightly
cheaper. So do NOT treat an appear/disappear gain as additive with a move down the reg
grid without re-measuring — and prefer whichever is already in hand.

### OPERATING POINT MOVED TO `regsweep_r10` (Jennifer, 2026-11-19)

Fine-tuning sweeps now sit on the reg sweep's **TE winner**, `regsweep_r10`
(ssvm_reg 0.000316, effective 31.9): TE 0.60956 / AOGMu 3080 / Det FN 999 / fp 44.
That is this dataset's stated rule — TE first, then AOGM. The `regsweep_r07` base used
by `t10ft1` came from a judgment call about the TE plateau and is **not** the protocol
answer; `t10ft1`'s arms stand as mechanism, but no operating point may be carried over
from them without re-measuring on this base.

**r10's cost scale is ~3x r07's and absolute shifts do NOT transfer.** The ILP objective
is scale-invariant, so a weaker regularizer inflates every weight:

| | r07 | r10 |
|---|---|---|
| summed per-edge cost mean | 3.06 | **9.682** |
| appear / disappear | 2.514 / 2.394 | 9.119 / 8.430 |
| appear / per-edge mean | 0.82 | **0.94** |
| cohesion cost/leaf (mean, std) | −2.752, 0.225 | −7.707, 0.696 |
| adhesion cost/leaf (mean, std) | −0.627, 0.081 | −0.387, 0.678 |

The −1.0 step that won in `t10ft1` is 33 % of r07's edge budget but only 10 % of r10's,
so **any further fine-tuning grid on this base must be expressed as a FRACTION of the
per-edge cost mean**, not as an absolute shift.

**Two consequences, both measured:**
- **r10 is already in the long-track regime**, which is why `f8_appdis_x2` on r07
  (TE 0.60760 / AOGMu 3103 / fn 957 / fp 55) nearly reproduces r10 (0.60956 / 3080 /
  999 / 44) by a different knob. Its appear/disappear-to-edge ratio is 0.94 against
  r07's 0.82. **Do not expect the appear/disappear axis to pay again on this base.**
- **r10 is WORSE on merge level than r07** — `avoidable` **+0.0253** against +0.0201
  (rate 0.0584 vs 0.0533, forced floor 0.0332), i.e. ~354 nodes rather than ~281. Longer
  tracks tolerate more fusion. So moving to the TE winner enlarges the wrong-merge-level
  problem, and the `t10ft1` conclusion ("node costs are not the route") is now being
  tested against a bigger target with more headroom.

### Next batch prepared: `t10ec1`, the edge-constant axis (NOT yet submitted)

Spec `scratch_configs/sweeps/t10ec1_nc281_hrt_01_train_t10.toml`, 7 arms on the **r10**
base, dry run clean. `f7_edgec_m1` was the only arm in `t10ft1` to beat its base on TE,
AOGMu, fn_edges AND `avoidable` at once, from a single untuned step with no bracket
either side. Shifts are **fractions of r10's 9.682 per-edge cost mean**: +0.30, 0,
−0.15, −0.30 (the fractional equivalent of the step that won on r07), −0.60, −1.00
(per-edge mean lands at exactly 0, about half the candidate edges negative) and −1.30
(past it, to find the over-linking turnover). The three edge constants are degenerate so
only `drift_constant` moves. The +0.30 arm exists so the fitted point is not assumed to
be on the correct slope; it takes `drift_constant` positive, which is fine — it is a cost
offset, not a distance. Control `e0_shift0` must reproduce r10 exactly.

**The question beyond TE:** `avoidable` moved for free on this axis in `f7` and on no
other. If it keeps moving as edges get cheaper, the wrong-merge-level nodes are an
EDGE-BUDGET problem — the second track was unaffordable — rather than a node-attribute
one, which would redirect the campaign away from the candidate-graph work that `t10ft1`
otherwise points at.

## Results — `t10ec1`, the edge-constant axis on `regsweep_r10` (2026-11-19)

`e0_shift0` reproduces `regsweep_r10` bit-identically (TE 0.60956 / AOGMu 3080 / fn 999 /
fp 44 / merge-level 0.0584), so the batch is readable. Shifts are fractions of this
base's 9.682 per-edge cost mean. AOGM is the UNWEIGHTED one.

| shift | TE | AOGMu | fn_nod | fp_nod | fn_edg | fp_edg | purity | TF | **avoidable** |
|---|---|---|---|---|---|---|---|---|---|
| +0.30 | 0.60367 | 3508 | 1256 | 15 | 1832 | 405 | **0.8229** | 0.6446 | +0.0361 |
| **0.00** (= r10) | **0.60956** | 3080 | 999 | 44 | 1612 | 425 | 0.8118 | 0.6577 | +0.0253 |
| −0.15 | 0.60462 | 3071 | 953 | 61 | 1602 | 455 | 0.7999 | 0.6554 | +0.0230 |
| −0.30 | 0.60404 | 3018 | 907 | 74 | 1574 | 463 | 0.7936 | 0.6564 | +0.0230 |
| **−0.60** | 0.60513 | **2984** | 841 | 103 | 1552 | 488 | 0.7869 | **0.6702** | +0.0207 |
| −1.00 | 0.59656 | 3135 | 805 | 178 | 1610 | 542 | 0.7674 | 0.6593 | +0.0195 |
| −1.30 | 0.58494 | 3186 | 786 | 214 | 1625 | 561 | 0.7528 | 0.6474 | **+0.0184** |

### THE SSVM GOT THE EDGE BUDGET RIGHT FOR TE

**Shift 0 is the TE maximum, bracketed on both sides** (+0.30 -> 0.60367, 0 -> 0.60956,
−0.15 -> 0.60462), and the TE band from −0.15 to −0.60 is flat at ~0.6045, a real step
below the fitted point rather than noise. That is a genuine validation of the fit on this
axis, and it is the opposite of what `t10ft1/f7` implied on the r07 base — **`f7`'s free
win was a property of the edge-GATED r07 regime, not of the method.** Do not generalize a
fine-tuning result across operating points on this dataset.

**Dearer edges are strictly bad.** `+0.30` is worse on TE, AOGM, TF and merge level at
once (fn_nodes 999 -> 1256, avoidable 0.0253 -> 0.0361); its only gain is purity 0.8229,
which is what starving the solution of links always buys. The axis does not want
extending upward.

### The edge budget IS the efficient merge-level lever

`avoidable` falls monotonically as edges get cheaper, 0.0253 -> 0.0184, which **confirms
the edge-budget hypothesis**: the fused nodes were held together because the second track
was unaffordable, not by the node attributes. And it is far cheaper than the node route.
For an IDENTICAL merge-level gain of **Δavoidable = −0.0046**:

| | ΔTE | ΔAOGMu |
|---|---|---|
| `t10ft1/f3_cohw_x16` (cohesion x16, r07 base) | **−0.054** | **+484** |
| `t10ec1/e4_minus0p6` (edges −0.60, r10 base) | **−0.0044** | **−96** |

Same gain, ~12x cheaper in TE, and AOGM improves instead of degrading. (Caveat: different
bases, so not strictly controlled — but an order of magnitude is well beyond what the
base difference explains.) **This revises the `t10ft1` conclusion**: node costs are not
the route, but the candidate graph is not the only remaining one either — the edge budget
is a route, and the efficient one.

### The operating-point choice is now a real trade — Jennifer's call

- **Strict TE-then-AOGM keeps `r10` unchanged** (shift 0): TE 0.60956, and nothing here
  beats it on TE.
- **`e4_minus0p6` wins on everything else**: best AOGM of either sweep (**2984** against
  r10's 3080 and r07's 2888 — note r07 is still the global AOGMu minimum), best TF
  (**0.6702** against 0.6577), and merge level 0.0207 against 0.0253, for a TE cost of
  **0.0044**.

Given that `track_fractions` is one of this project's general targets alongside AOGM, and
that −0.60 improves AOGM, TF and merge level simultaneously for a sub-0.005 TE loss,
**`e4_minus0p6` looks like the better operating point** — but it loses on the dataset's
stated primary metric, so adopting it is a deliberate choice, not a follow-on.

### Next

1. **Decide the operating point** (`r10` vs `e4_minus0p6`).
2. The merge-level axis is still open at −1.30 (`avoidable` 0.0184 and falling) but the
   TE cost is climbing steeply there; a −0.8 / −0.9 arm would locate the knee between
   −0.60 and −1.00 cheaply if the merge level is judged worth more TE.
3. The candidate-graph question (exclusion sets, `iogt_threshold`) is now LOWER priority
   than it looked after `t10ft1`, since the edge budget reached a third of the avoidable
   gap for almost nothing.

## OPERATING POINT ADOPTED: `t10ec1/runs/e4_minus0p6` (Jennifer, 2026-11-19)

`regsweep_r10`'s fitted weights with the edge constant shifted **−0.60 x the per-edge
cost mean** (`drift_constant` −7.4905573956, the other two edge constants left at the
fitted −1.6811809528822255).

**TE 0.60513 / AOGMu 2984 / Det FN 841 / fp 103 / fn_edges 1552 / TF 0.6702 /
purity 0.7869; merge-level rate 0.0538, avoidable +0.0207.**

Chosen over `r10` (shift 0) deliberately: `r10` holds TE (0.60956) but `e4` wins AOGM
(2984 vs 3080), `track_fractions` (0.6702 vs 0.6577) and merge level (+0.0207 vs
+0.0253) for a TE cost of 0.0044. `r07` still holds the global AOGMu minimum (2888) but
is 0.006 below on TE and sits on a different fit.

**The whole t10 chain, for the record:** seg `otsu_ss0.6_os1.0` (regenerated 2026-11-19
to match t30) -> flow `flow_l4w25` -> SSVM `t10seg_ss06_k05/regsweep_r10` (k = 5,
ssvm_reg 0.000316) -> edge constant −0.60.

### Next batch submitted: `t10ml1`, the merge-level push (8 arms)

Spec `scratch_configs/sweeps/t10ml1_nc281_hrt_01_train_t10.toml`, request
`t10ml1_20261119-193757`.

**It does NOT push the edge constant further, because −0.60 is the knee.** Merge-level
gain per unit TE lost, from `t10ec1`:

| | ratio |
|---|---|
| cumulative to −0.60 | **1.04** |
| cumulative to −1.00 | 0.45 |
| cumulative to −1.30 | 0.28 |
| segment −0.60 -> −1.00 | 0.14 |
| segment −1.00 -> −1.30 | 0.09 |

Efficiency falls 7-11x past −0.60: another 0.0023 of `avoidable` costs 0.02 TE down
there against 0.0046 for 0.0044 TE above it. One arm (`m7_edgec_m0p8`) pins the knee and
that is all the edge axis gets.

**The hypothesis: are the node attributes usable once a split is AFFORDABLE?** On r07
they were unselective (cohesion x16 = 143 detections gained, 444 FPs created, ~3 bad
splits per good one) — but r07 was edge-gated, so only brutal weights fired at all and
they fired everywhere. On this base the edge budget is no longer binding. Adhesion gets
three arms (x2/x4/**x8**, never tested on any base) because it was the efficient
attribute on r07, and under r10's weights it is no longer the small term it was there:
cost/leaf std 0.678 against cohesion's 0.696, where at r07 it was 0.081 against 0.225.
Cohesion gets two, plus one interaction.

**The diagnostic that decides it:** a merge-level gain with **fp_nodes roughly flat**
means the attributes can be selective when splits are affordable. fp_nodes climbing in
step with the gain means they cannot — and that is the null that finally sends the
campaign to the candidate graph (exclusion sets, `iogt_threshold` annotation).

## Results — `t10ml1`, the merge-level push (2026-11-19)

`m0_repro` reproduces the adopted `e4_minus0p6` bit-identically. AOGM unweighted.

| arm | TE | AOGMu | fn_nod | fp_nod | fn_edg | fp_edg | purity | TF | avoidable (stride 8) |
|---|---|---|---|---|---|---|---|---|---|
| `m0_repro` = e4 | 0.60513 | **2984** | 841 | 103 | 1552 | 488 | 0.7869 | **0.6702** | +0.0207 |
| `m1_adhw_x2` | 0.60004 | 3084 | 841 | 156 | 1589 | 498 | 0.7807 | 0.6498 | +0.0190 |
| `m2_adhw_x4` | 0.59278 | 3205 | 872 | 186 | 1637 | 510 | 0.7740 | 0.6366 | +0.0190 |
| `m3_adhw_x8` | 0.57484 | 4002 | 1270 | 176 | 2022 | 534 | 0.7579 | 0.5757 | +0.0172 |
| **`m4_cohw_x2`** | **0.60571** | 3022 | 788 | 157 | 1569 | 508 | **0.7878** | 0.6703 | +0.0195 |
| `m5_cohw_x4` | 0.59038 | 3083 | 747 | 237 | 1596 | 503 | 0.7905 | 0.6550 | +0.0172 |
| `m6_adh4_coh2` | 0.58479 | 3169 | 778 | 257 | 1620 | 514 | 0.7779 | 0.6438 | +0.0178 |
| `m7_edgec_m0p8` | 0.60673 | 3042 | 826 | 140 | 1573 | 503 | 0.7764 | 0.6695 | +0.0207 |

**Exact merge level, STRIDE 1 (13 996 GT nodes, not the stride-8 sample):**

| arm | shared nodes | avoidable | recovered vs base |
|---|---|---|---|
| `m0_repro` = e4 | 765 | +0.0215 | — |
| `m4_cohw_x2` | 749 | +0.0204 | 16 |
| `m5_cohw_x4` | 724 | +0.0186 | **41** |
| `m3_adhw_x8` | 726 | +0.0187 | 39 |
| `m7_edgec_m0p8` | 762 | +0.0213 | 3 |

**Use stride 1 for any final number.** Arm-to-arm gaps at stride 8 are 2-3 sampled nodes
and the stride-8 estimate of the base (+0.0207) is biased against its exact value
(+0.0215). Stride 8 is for screening only.

### The over-sizing diagnosis was right, and it does not rescue the attributes

The fusion-duration measurement (below) showed a fix costs ~2 edges for a median ONE
frame, not a movie-long parallel track, so `t10ft1`'s cohesion grid was ~2 orders of
magnitude too aggressive. At the corrected scale the trade is transformed — and still
not a win:

| | FN recovered | FP created | ratio |
|---|---|---|---|
| `t10ft1/f3_cohw_x16` (over-sized, r07) | 143 | 444 | **3.1 bad per good** |
| `t10ml1/m4_cohw_x2` (correct scale, e4) | 53 | 54 | **1.0** |

So most of the earlier damage WAS the sizing. But 1:1 is a wash in unweighted AOGM
(2984 -> 3022), TE moves +0.0006 (inside the noise of this region), and only 16 of the
53 recovered detections were actually fusions. **Cohesion at the right scale is
cost-neutral, not useful.**

### Adhesion is already at its optimum on this base — the r07 reading did not transfer

Every adhesion arm is worse, monotonically: TE 0.60513 -> 0.60004 -> 0.59278 -> 0.57484.
`m3_adhw_x8` is destructive rather than selective — it recovers 39 fused nodes while
fn_nodes rises **429** and AOGMu by 1018. On r07 adhesion looked like the efficient
attribute (`f4_adhw_x4`); under r10's weights the fit has already set it high (cost/leaf
std 0.678 against r07's 0.081) and there is no headroom. **Another case of a
fine-tuning result not transferring across operating points.** `m6` confirms the
interaction is non-additive in the bad direction, as `f5` did on r07.

### The edge knee is CONFIRMED and the axis is closed

`m7_edgec_m0p8` recovers **3 nodes of 765** over `-0.60` while costing 58 AOGMu. Between
−0.60 and −1.00 there is essentially nothing. −0.60 stands.

### Where the campaign now stands on the merge level

**[The `avoidable` figures below OVERSTATE the solver-addressable share by ~6x — see
CORRECTIONS. 84 % of fused objects are single FRAGMENTS with no split in the pool at all.
The genuinely addressable count is ~50 nodes movie-wide, not ~300.]**

Avoidable nodes, exact: **r10 ~354 -> e4 ~301 -> best node arm ~260.** All the cost
tuning in three batches has taken about a quarter of the gap, and the remaining ~260
will not move without wrecking TE or AOGM. **That is the null the batch was designed to
produce, so the candidate graph is now the indicated route** — exclusion sets,
`iogt_threshold` annotation. **[The "mutually exclusive" suggestion that stood here was
WRONG and is retracted — `solve_with_motile.py:286` already applies
`motile.constraints.ExclusiveNodes(exclusion_sets)` with merge-tree conflict sets, so a
parent already conflicts with all its descendants. See CORRECTIONS.]**

**Operating point unchanged: `e4_minus0p6` still wins.** `m4_cohw_x2` ties it on TE
(+0.0006) and TF, improves merge level by 16 nodes, and loses 38 AOGMu — not enough to
move, but it is the one node-cost arm worth remembering.

## Fusion durations — fusions are TRANSIENT (2026-11-19)

`logs/nc281_hrt_t10/fusion_duration.py`, stride 1 on `e4_minus0p6`. 435 fusion episodes
over 326 distinct GT track pairs, 807 fused pair-frames, 765 fused node-frames.

| episode length | episodes | % episodes | pair-frames | % frames |
|---|---|---|---|---|
| 1 frame | 260 | **59.8 %** | 260 | 32.2 % |
| 2 | 83 | 19.1 % | 166 | 20.6 % |
| 3-5 | 81 | 18.6 % | 296 | 36.7 % |
| 6-10 | 10 | 2.3 % | 71 | 8.8 % |
| 11-20 | 1 | 0.2 % | 14 | 1.7 % |
| >20 | 0 | 0 % | 0 | 0 % |

Median episode **1 frame**, mean 1.86, max 14 of 120. **52.8 % of fused frames sit in
episodes of <= 2 frames; 1.7 % in episodes > 10.** No pair is fused for anything like the
whole movie.

**This corrects the cost model used to size `t10ft1`.** A transient fusion has both GT
tracks present on either side, so splitting it adds **no appear and no disappear** — the
tracks continue. The fix costs one extra node that frame (roughly neutral: node costs are
leaf-scaled, so the leaves merely redistribute) plus **two extra edges**, the second
object's in-edge and out-edge: about **+7.75** at e4's per-edge mean of 3.873, against
the ~367 that `t10ft1` assumed for a movie-long parallel track.

Consequences:
- **appear/disappear is irrelevant to the merge level** — **WRONG, superseded
  2026-11-19 (see CORRECTIONS).** Merging DOES pay an appear + a disappear, because
  `MaxParents(1)`/`MaxChildren(1)` force one neighbouring track to end and another to
  start. The conclusion was wrong as well as the reasoning. There is no one-off track-start cost at all, rather than a small one.
- **It explains why the EDGE constant worked and worked cheaply**: the binding constraint
  is literally two edges for one frame, which is exactly what cheapening edges relieves.
- **It explains cohesion's unselectivity mechanically.** Cohesion is a STATIC property of
  a node's merge history, but whether a merged object is wrong is a PER-FRAME fact about
  whether two cells happen to be touching at that instant. The attribute cannot see the
  difference, which is why it splits correct and incorrect merges alike.

---

## CORRECTIONS, 2026-11-19 (late) — read these before acting on anything above

Three conclusions from earlier today were wrong. All three were caught by Jennifer
questioning them, and all three are settled by measurement, not argument.

### 1. Appear/disappear is NOT irrelevant to the merge level — it is one of the strongest levers, in the wrong direction

**The topology I missed:** `solve_with_motile.py:278-279` applies `MaxParents(1)` and
`MaxChildren(1)` unconditionally. So a selected merged node takes at most one in-edge
and one out-edge. With two separate tracks on either side, choosing the merged node for
a single frame forces **one incoming track to end and one outgoing track to start** —
**merging pays an appear + a disappear; splitting avoids them.** I had asserted the
opposite ("splitting adds no appear/disappear", true but the wrong comparison).

**But the measured sign is the opposite of what that topology predicts** (stride 1,
13 996 GT nodes, `t10ft1` arms on the r07 base):

| appear/disappear | shared | **separable** | floor | fp_edges | track ends | track starts | TE |
|---|---|---|---|---|---|---|---|
| x0.5 | **734** | **58** | 676 | 332 | 193 | 195 | 0.58167 |
| x1 (base) | 776 | 101 | 675 | 377 | 82 | 79 | 0.59910 |
| x2 | 830 | 156 | 674 | 483 | 38 | 42 | **0.60760** |
| x4 | **882** | **208** | 674 | 620 | 19 | 28 | 0.59859 |

**All of it lands in the solver-addressable part.** The segmentation floor is flat at
674-676 across the series — as it must be, since appear/disappear cannot change which
cells share a fragment — while `separable` spans **58 -> 208, a 3.6x range**. That makes
appear/disappear **the strongest lever on solver-addressable fusion measured anywhere in
this campaign**, and it is almost exactly as strong as the best node arm: halving it
takes separable 101 -> 58 (-43) on this base, against cohesion x4's 89 -> 48 (-41) on
the e4 base, at a similar TE cost (-0.017 against -0.015).

**So the TE/fusion tension is exact and roughly linear.** The direction TE wants (x2,
the campaign's best TE at 0.60760) is the direction that doubles solver-addressable
fusion, 101 -> 156. There is no setting of this knob that serves both.

**Why: the orphaned track does not end, it makes a WRONG LINK.** Track ends collapse
193 -> 19 while fp_edges nearly doubles 332 -> 620. The orphan pays ~one edge (~3.9)
instead of appear+disappear (~17.6 at e4), so merging never actually incurs the cost the
topology predicts. Raising appear/disappear therefore does not penalise merging at all —
it penalises the **gap**, and the gap is merging's real competitor. When the split is not
affordably available the choice is "merged node carries one track through" versus "both
tracks break", and merging saves one appear+disappear against that. Dearer track ends
make merging MORE attractive.

This also explains fp_nodes FALLING (109 -> 55 -> 25) while fp_edges climbs: the solver
selects fewer objects and stitches them into longer tracks with wrong links.

**Consequence:** to make the appear/disappear argument bite, the wrong-link escape must
be closed first — a tighter `max_edge_distance`, or an edge cost that separates a
plausible link from a desperate one. **And TE and merge level are directly opposed on
this knob:** x2 gives the best TE in the whole campaign and the worst fusion of any arm.

### 2. The fused root is ALREADY mutually exclusive with its children — retracted

`solve_with_motile.py:286` applies `motile.constraints.ExclusiveNodes(exclusion_sets)`,
and `create_multihypo_graph.compute_conflicts` builds those sets so a parent conflicts
with every descendant. The "make it exclusive rather than merely expensive" suggestion
was incoherent. What is actually open is the pool's COMPOSITION: `min_merge_cost` 0.0 /
`max_merge_cost` 1.0 admit the whole tree, and `size_threshold` is a MINIMUM only —
there is no maximum-size filter anywhere in `create_multihypo_graph.py`.

### 3. Why cohesion/adhesion cannot work, and why a max-size cap also cannot

Fragment composition of the solution (`m0_repro` = the adopted operating point, every
4th frame, 3310 selected objects):

| | n | merged (>=2 fragments) | leaves 1 / 2 / 3 |
|---|---|---|---|
| all selected | 3310 | **4.6 %** | 3158 / 138 / 14 |
| correct (1 GT) | 3099 | 3.9 % | 2978 / 110 / 11 |
| **fused (>=2 GT)** | 175 | **16.0 %** | **147** / 25 / 3 |

**84 % of fused objects are single FRAGMENTS — they were never merged.** Two consequences
that together close the cohesion/adhesion axis for good:

- **No signal.** `cohesion = 1 - last_merge_cost` is **identically 1 for a fragment**, so
  the attribute is CONSTANT across 84 % of the population to be discriminated. No weight
  at any scale carries information there. The failure is informational, not a matter of
  finding the right regime.
- **Adverse odds on the rest.** Among objects that ARE merges, correct ones outnumber
  fused ones **4.3 : 1** (121 against 28). A blanket anti-merge cost breaks ~4 good
  objects per fused one it fixes — which is the mechanism behind the ~1:1 FN/FP trade
  measured for `m4_cohw_x2`.

**The max-size cap proposed earlier is retracted for the same reason.** Of what a cap
would remove, 84-85 % are fragments with NO children to fall back to, so it converts a
fused detection (1 TP + 1 FN) into **2 FN**:

| cap (voxels) | fused caught | of which fragments (no fallback) | correct caught |
|---|---|---|---|
| 280 | 111 | 93 (84 %) | 34 |
| 320 | 74 | 63 (85 %) | 5 |
| 400 | 18 | 13 (72 %) | 1 |

The volume separation is real (fused median 298 against correct 145, near-disjoint) — the
error was measuring what to remove without checking what remained underneath.

### What this means for the campaign

**Fusion is a SEGMENTATION problem, not a solver one.** The fragments themselves have to
separate those cells, so the lever is the seeding — `spot_sigma`, the watershed — not
the ILP and not the candidate-graph gates. This reframes rather than contradicts the
`spot_sigma` result: `ss0.4` had the best pool and the worst tracking, which now reads as
"it did fix fusion, and produced a pool the solver could not assemble". **A targeted
split of oversized fragments, rather than a globally finer seeding, is the shape of
intervention this points at.**

**`avoidable` was not a well-defined quantity and has been REPLACED.** It subtracted a
centroid-distance count (`detectability.json`'s collision rate) from a voxel-containment
count (this script's), two different criteria, and it assumed a split existed in the pool
whenever the pool's tight candidates did not collide.

**`merge_level_report.py` was rewritten 2026-11-19** to report, from one criterion
throughout: for a selected object holding `k` GT nodes occupying `d` distinct fragments,
`separable = d - 1` (the solver could have taken merge-tree nodes that already exist) and
`floor = k - d` (those GT nodes share a FRAGMENT; nothing below it exists, so no cost can
reach them). **`shared = separable + floor` exactly.** Measured at stride 1:

| run | shared | **separable** | floor | fused objects |
|---|---|---|---|---|
| `m0_repro` (operating point) | 765 | **89** | 676 | 724 |
| `m4_cohw_x2` | 749 | **73** | 676 | 709 |
| `m5_cohw_x4` | 724 | **48** | 676 | 685 |
| `f8_appdis_x2` | 830 | **156** | 674 | 777 |

**The floor is constant at 674-676 across every arm**, which is the metric's own check —
it is a property of the fragments, not of the solution, so it must not move.

**This REFINES, and partly reverses, the "cohesion is useless" conclusion.** Cohesion does
work on what it can reach: x2 takes separable 89 -> 73 and x4 takes it 89 -> 48, i.e.
**x4 recovers 46 % of the solver-addressable fusion**. The problem is that the reachable
target is only **89 of 13 996 GT nodes (0.64 %)**, far too small to show in TE or AOGM,
while the collateral (splitting correct merges at 4.3 : 1) is charged against the whole
solution. So cohesion is not blind — it is accurate on a target too small to pay for its
side effects. **88 % of the fusion loss (676 of 765) is segmentation, not the solver.**

Scripts: `logs/nc281_hrt_t10/fusion_duration.py` (episode lengths),
`logs/nc281_hrt_t10/merge_level_report.py` (the collision counts).

## WHY TE AND SEPARATING FUSED NUCLEI ARE OPPOSED — the wrong links are IDENTITY SWAPS

Measured 2026-11-19 with `logs/nc281_hrt_t10/wrong_link_anatomy.py`, prompted by
Jennifer's recollection from annotation that many nuclei travel on top of or beside each
other for several frames. Every predicted edge whose endpoints both match a GT node is
classified by WHOSE identity it took:

| run | TP edges | wrong | **fused-pair swap** | neighbour | **stray** |
|---|---|---|---|---|---|
| `m0_repro` (operating point) | 12191 | 466 | **424 (91 %)** | 33 | **9 (1.9 %)** |
| `m5_cohw_x4` | 12138 | 482 | 434 (90 %) | 35 | 13 (2.7 %) |
| `f6_appdis_half` | 12142 | 318 | 304 (96 %) | 13 | 1 (0.3 %) |
| `f8_appdis_x2` | 12144 | 459 | 424 (92 %) | 30 | 5 (1.1 %) |

`fused-pair` = the two GT tracks are a pair this same solution fuses somewhere else;
`neighbour` = the taken target is within 12 um of the true successor; `stray` = neither.

**~91 % of wrong links are identity swaps between the closely-associated pair.** Links to
unrelated nuclei elsewhere in the field are 1-3 %. The separated fragments are not
choosing wild edges — they are choosing the nucleus right beside the correct one.

### The accounting asymmetry that makes the opposition structural

- **Fused:** the solver carries ONE nucleus through the fusion; the other is an FN for
  those frames. **One** GT track's continuity is broken.
- **Split, then swapped:** both nuclei have nodes, nothing distinguishes them, the links
  cross. **Both** GT tracks are truncated at that frame.

`target_effectiveness` scores the longest CONTIGUOUS matched stretch per GT track, so a
swap damages two tracks where a fusion damages one. **Splitting without being able to
tell the two nuclei apart converts one truncation into two.** That is why every lever
that improves separation costs TE, and why the trade measured roughly linear on both the
appear/disappear and cohesion axes.

### What this rules out

The swap target is the nucleus immediately beside the correct one, travelling with it:
well inside any plausible `max_edge_distance`, with near-identical drift, area and
intensity. **No reweighting of the current edge features can separate them** — the same
wall the t30 campaign hit, where the correct missed edge was worse than its substitute on
drift, area AND intensity simultaneously (2026-11-17). A distance cutoff is no help
either: the stray fraction it would target is ~2 % of the problem.

**So the remaining fusion loss needs information the cost model does not have** —
something that distinguishes two adjacent nuclei from each other. Candidates, none of
them cost tuning: appearance or texture per nucleus; sub-pixel continuity of the
individual centroid through the fusion; or treating the pair jointly rather than as two
independent link decisions. **Do not spend another batch on edge or node weights for
this.**

### Caveat on the numbers

The matching here is greedy one-to-one nearest-within-5 um, not traccuracy's matcher, so
the counts approximate the eval's: 466 wrong + 180 unmatched against the eval's
fp_edges 488 for `m0_repro`. Good for the proportions, not for quoting as metrics.

### A link-length cost cannot separate the swaps — CLOSED, with the paired measurement

`wrong_link_anatomy.py --lengths`. For each swap, the link the solver TOOK against the
one it MISSED, **paired out of the same source node** (both are real candidate edges, so
this is the comparison that decides it; two population medians, as the t30 note of
2026-11-17 used, cannot).

| | `m0_repro` | `m5_cohw_x4` |
|---|---|---|
| paired swaps | 167 | 196 |
| taken link, median | 3.64 um | 3.73 um |
| missed link, median | 3.60 um | 3.34 um |
| **paired difference, median** | **+0.25 um** | +0.33 um |
| **taken is SHORTER** | **47.3 %** | 45.9 % |

**The swap is longer by a median of 0.25 um on a 3.6 um link — 7 %, and SUB-VOXEL in xy
(0.458 um/px). In 47 % of swaps the wrong link is the SHORTER one**, so a length cost
would make nearly half of them more attractive. At `drift_weight` 1.65 that difference is
0.41 of cost against a drift-cost spread of ~10.3: **4 % of one standard deviation.**

**And the collateral is real.** Genuine TP links on this dataset sit at ~1.6 um median
displacement; the swap-involved links are at ~3.6 um, about 1.25 sigma up the
distribution, a region that contains plenty of legitimate fast-moving links. A cost tuned
to bite at the swap scale hits those first. **Do not add a link-length term for this.**

### The swaps are mostly FORCED by a fusion at the NEXT frame

**60 % of swaps (249 of 416) had no matched correct alternative at all** — the true
successor had no predicted node matched to it. So in most cases the solver was not
choosing between two available targets: the correct target was itself missing because the
pair is fused at t+1. Both nuclei at t compete for the single object at t+1 and one must
lose. **No edge cost can resolve a choice with only one target.**

The errors therefore chain through time — a fusion at one frame causes the swap at the
adjacent one — which means fixing the segmentation fixes both, and fixing neither is
reachable from the cost model.

## SEGMENTATION: what the fused fragments actually are (2026-11-19)

**The target is 80 % of all detection misses.** At the operating point Det FN is 841, of
which **765 are GT nodes sharing a selected object** and **676 of those share a
FRAGMENT** (the floor that no cost can reach). Fusion is not one error among many here —
it is almost the whole remaining detection error.

### They are stacked in Z, not side by side

342 fragment-sharing GT pairs (294 fragments hold 2 cells, 16 hold 3):

| | median | mean | p90 |
|---|---|---|---|
| **axial \|dz\|** | **4.63 um** | 4.82 | 7.40 |
| in-plane | 1.74 um | 1.72 | 2.46 |

- **89.2 % are separated mostly AXIALLY**; 10.8 % mostly in-plane.
- Only **2.0 %** have in-plane separation >= 3 um, i.e. almost none are resolvable by
  anything acting in xy.
- 4.4 % sit in the same z-slice; 16.1 % within one z-step; the rest are 1-3 z-steps apart.

4.63 um is **1.65 z-voxels** at 2.8 um spacing, between nuclei ~5 um across — so they
physically overlap and are sampled about twice each along z.

**This is why `spot_sigma` never fixed it.** A finer in-plane seed finds one maximum
where there is one maximum. The whole `spot_sigma` campaign (1.0 -> 0.8 -> 0.6, with 0.5
and 0.4 worse) was tuning the axis that is not the problem; its gains came from elsewhere.

### And there is NO INTENSITY DIP to find

Raw intensity sampled along the line between the two GT centroids, 141 two-cell pairs:

| dip ratio (min of midpoints / mean of the two nuclei) | |
|---|---|
| median | **0.977** |
| p10 / p25 / p75 | 0.825 / 0.886 / 1.056 |
| dip deeper than 5 % | 40.4 % of pairs |
| dip deeper than 10 % | **29.1 %** |
| dip deeper than 20 % | 5.7 % |

Even at >2 z-steps of separation only 43.6 % show a >10 % dip.

**So intensity-based seeding cannot resolve these at ANY sigma, isotropic or not.**
`threshold_labeling` seeds on `local_maxima` of a blurred image, which needs a valley;
for ~70 % of these pairs there is no valley. An anisotropic `spot_sigma` — which
`gaussian()` would accept as a per-axis sequence, and which MHAT has never passed, so
the physical z-blur is currently 6.1x the xy blur — is worth knowing about but can reach
at most the ~29 % of pairs that do have a dip. **It is not the fix.**

### Where that leaves the segmentation options

Any fix must use information other than the intensity profile at that frame:

1. **Geometry.** Split oversized fragments on shape — a distance transform with
   anisotropic `sampling`, or an ellipsoid/principal-axis split — which can separate two
   overlapping blobs with no intensity valley, PROVIDED the merged outline has a neck or
   is visibly elongated in z. **Untested: measure the z-extent and aspect ratio of fused
   vs single-cell fragments before building this.**
2. **Time.** Fusions are TRANSIENT — median 1 frame, 59.8 % of episodes a single frame —
   so the two nuclei ARE separately segmented in the neighbouring frames. Propagating
   those labels into the fused frame would split it without needing any signal at that
   frame. The strongest fit to the measurements, and the biggest architectural change.
3. **Accept and re-aim.** The pairs within one z-step (16 %) are likely unrecoverable at
   this sampling whatever is done; a z-sampling change is an acquisition decision.

**Whichever is chosen, the split pieces should enter as merge-tree CHILDREN of the
existing fragment, not replace it.** That converts the 676-node floor into
solver-addressable merges, where the levers already tuned (cohesion, the edge budget) can
act, and leaves the solver free to keep the fused node where splitting is wrong.

## THE DENSE-Z DATA SETTLES IT (2026-11-19)

`data/NC281-high-resT/01_train_t10_highz.zarr` — (120, 1, **80**, 512, 512) at
**z = 0.7 um**, same T and xy as the working dataset.

**The working dataset is DECIMATED, not averaged.** Verified: `highz[t,0,0::4]` matches
`01_train_t10` **100 % exactly**, offsets 1-3 do not (4.6 % exact). So no anti-alias
filter was applied, and any PSF content above the 2.8 um Nyquist is aliased — which means
the spline-reconstruction argument used earlier in this log was **invalid in principle**.
It had to be tested on real slices, not assumed.

### Intensity: CLOSED, now on real dense slices

Same 141 fused pairs, nearest-voxel sampling on each dataset's own grid:

| | median dip | p25 | >10 % dip | >20 % dip |
|---|---|---|---|---|
| sparse 2.8 um | 0.965 | 0.873 | 32.6 % | 8.5 % |
| **dense 0.7 um, real slices** | **0.958** | 0.880 | 33.3 % | 10.6 % |

Paired, the dense dip is deeper in **48.9 %** of pairs — a coin flip — median paired
change **+0.000**, with **6.4 real samples** between the centroids instead of 1.6.

**There is no intensity valley at any sampling density.** The mechanism is physical: two
overlapping uniformly-labelled nuclei SUM at their junction (p75 of the dip ratio is
1.056 — for a quarter of pairs the midpoint is BRIGHTER). **No seeding change of any
kind — `spot_sigma`, an anisotropic per-axis sigma, or denser z — can separate these.**

### Geometry by NECK: also closed

Waist ratio, min cross-section between the pair over the mean at the two centroid
planes, on full-z connected blobs (n = 70, median 6 z-samples apart):

| | |
|---|---|
| median waist ratio | **0.956** |
| narrower than 10 % | 28.6 % of pairs |
| narrower than 20 % | 14.3 % |

The merged pair is a smooth elongated blob, not two lobes with a neck. **A distance
transform or neck-finding split reaches only ~15-30 % of cases.**

### Geometry by EXTENT: this one works, and ONLY on dense z

Connected blobs at 0.7 um, labelled by how many GT cells they contain:

| cells in blob | n | volume median | **z-extent median** | p25-p75 |
|---|---|---|---|---|
| 1 (correct) | 1113 | 331 | **7.7 um** | 6.3-8.4 |
| 2 (FUSED) | 171 | 792 | **11.9 um** | 10.5-13.3 |
| 3+ | 68 | 1586 | 16.8 um | 14.5-18.4 |

**A z-extent cut at 9.8 um (95th pct of single-cell blobs) flags 76.6 % of FUSED blobs
and 2.1 % of correct ones — 36:1 selectivity**, against cohesion's 1:1 and the
sparse-data volume cap's 3:1. Volume separates almost as well (331 vs 792, 2.4x).

**This statistic exists only at dense z.** At 2.8 um a single nucleus spans 2.75 samples
and a fused pair 4.25 — 1.5 samples apart and heavily quantised. At 0.7 um it is 11
against 17. The dense data adds no optical information (Jennifer's point, and the dip
test confirms it) — it makes the SHAPE statistic numerically meaningful.

### The plan this points at

1. **Segment on the dense (0.7 um) data.**
2. **Flag over-extended blobs** by z-extent (>~9.8 um) and/or volume (>~2x the
   single-cell median). 76.6 % of fusions caught at a 2.1 % false-flag rate.
3. **Split them along z** — at the waist where one exists, otherwise at the midpoint,
   with the piece count from volume / single-cell median.
4. **Add the pieces as merge-tree CHILDREN, never replacing the parent.** A wrong split
   is then recoverable (the solver keeps the parent) while a missing split is not, and
   the 676-node segmentation floor becomes solver-addressable merges that the levers
   already tuned today can act on.

**Costs to plan for:** 4x the z data. The sparse 120-frame affinity array is 7.55 GB and
peaked at 14.9 GB, so dense is ~30 GB with a ~60 GB peak — 5+ LSF slots, and
`create_seg_hypotheses.py` holds whole-movie arrays. The optical flow must be
regenerated at the new z sampling. The GT is annotated in world units so it transfers
unchanged. The whole tracking chain (seg -> flow -> SSVM refit -> operating point) needs
redoing on the new segmentation.

**This also reframes the `spot_sigma` campaign retrospectively:** at sparse z a finer
in-plane seed could not touch an axial fusion, so it only shattered objects in xy —
which is exactly what `ss0.4` did (best pool, worst tracking). The fix was never on that
axis.

### Next batch prepared: `t10hz1`, first segmentation on the dense-z movie (NOT submitted)

Spec `scratch_configs/sweeps/t10hz1_nc281_hrt_01_train_t10_highz.toml`, submit
`scratch_configs/submit_t10hz1_nc281_hrt_01_train_t10_highz.sh`, 5 arms, dry run clean.
**Login node, not the watcher** (it takes only tracking and SSVM sweeps).

**New dataset directory** `experiments/NC281-high-resT/01_train_t10_highz/` — a different
raw array gets its own `<D>` by the layout rule, and `bind_raw` writes `raw.toml` on the
first run, so nothing is created by hand. **The GT is SHARED with `01_train_t10`**: geff
positions are world micrometers, so the same `gt/manual` is correct at both samplings.
Do not copy it.

**The sigmas are being re-found, not transferred.** `threshold_labeling` calls
`gaussian(image, spot_sigma)` with a SCALAR, which smooths isotropically in VOXELS, and
the aspect changes 6.11:1 -> 1.53:1:

| | sparse 2.8 um | dense 0.7 um |
|---|---|---|
| `spot_sigma` 0.6 -> physical z / xy | 1.68 / 0.275 um | **0.42** / 0.275 um |
| to match 1.68 um of z blur | 0.6 | **2.4** (xy then 1.10 um, 4x too much) |

**No scalar reproduces the sparse behaviour**, so the arms bracket both ends:
`ss0.6` / `ss1.2` / `ss1.8` / `ss2.4` at `outline_sigma` 1.0, plus `ss1.8_os2.0` as the
mask probe (the mask boundary is what the extent statistic will be measured on, so it
matters more here than it did on the sparse movie). **Read fragments-per-frame first:**
the low arms risk shattering one nucleus into z-slabs (~11 samples each, little
smoothing), the high arms risk merging in-plane neighbours.

**`cell_volume = 560`, not 140.** Same physical cell (82.2 um^3), 4x smaller voxels
(0.1467 um^3 against 0.587). Using the sparse number would call every real nucleus a 4x
over-merge.

**An `[lsf]` trap, caught by `--dry-run`:** `launch_seg_sweep.py` reads `seg_queue` /
`det_queue` and **defaults seg to `gpu_a100` with `seg_gpu = "num=1"`**. The tracking
launcher's `queue` key is silently ignored, so a spec written with `queue` sends CPU-only
otsu jobs to the GPU queue. Same class of mistake as `t10ft1`'s `track_queue`; **always
dry-run and read the `-q` in the printed bsub lines.**

**Cost:** affinities are one (120, 3, 80, 512, 512) float32 array = **30.2 GB**, 4x the
sparse movie's 7.55 GB, so ~41 GB peak by the sparse run's 1.35 ratio — 8 slots.

**This is the baseline pool, not a tracking result.** The extent-based splitter does not
exist yet. Read the table, re-measure fused vs single-cell z-extent on the winning arm,
then build it — with the pieces entering as merge-tree CHILDREN rather than replacing
the fragment.

## Results — `t10hz1`: DENSE Z CUTS THE SEGMENTATION FLOOR BY HALF (2026-11-19)

4 of 5 arms complete (`ss2.4` still running). The headline is measurable without the
detectability table: **GT nodes sharing one FRAGMENT**, which is exactly the floor that
no cost can reach. Stride 2, 6992 GT nodes sampled, same criterion on both movies.

| arm | ss | os | frags/GT | med frag vol | sharing a fragment | rate | vs sparse | on no fragment |
|---|---|---|---|---|---|---|---|---|
| SPARSE `ss0.6` (the current operating segmentation) | 0.6 | 1.0 | — | — | 326 | 0.0466 | — | 38 |
| **DENSE `ss0.6_os1.0`** | 0.6 | 1.0 | 1.07x | 349 | **145** | **0.0207** | **−55.5 %** | 51 |
| DENSE `ss1.2_os1.0` | 1.2 | 1.0 | 0.98x | 361 | 260 | 0.0372 | −20.2 % | 46 |
| DENSE `ss1.8_os1.0` | 1.8 | 1.0 | 0.95x | 363 | 376 | 0.0538 | +15.3 % | 50 |
| DENSE `ss1.8_os2.0` | 1.8 | 2.0 | 0.97x | **700** | 389 | 0.0556 | +19.3 % | **15** |
| DENSE `ss2.4_os1.0` | 2.4 | 1.0 | 0.91x | 379 | 592 | 0.0847 | **+81.6 %** | 71 |

**All 5 arms complete (`ss2.4` landed 2026-11-19 17:3x).** `ss2.4` is worst on every
column at once — most fusion, fewest fragments, most GT nodes outside any fragment — and
the floor runs **145 -> 260 -> 376 -> 592** with no inflection, so there is no interior
optimum anywhere in the measured range and the best arm is still the lowest tested.

**Scaled to the full movie that is ~290 shared nodes against 676 — roughly 386 of the
841 detection misses, about 46 % of the remaining error, recovered by SAMPLING ALONE**,
with no splitter, no new cost and no code change. The splitter was going to be needed
because the fusions were unreachable; a large part of them are now simply not there.

### The axis is monotone and the sweep brackets the WRONG side

145 -> 260 -> 376 as `spot_sigma` goes 0.6 -> 1.2 -> 1.8. **Lower is better and 0.6 is
the lowest arm**, so the bracket is one-sided. The sweep was designed around the worry
that a small sigma would shatter nuclei into z-slabs at ~11 samples each; **that did not
happen** — at `ss0.6` the fragment count is 1.07x the GT cell count and the median
fragment volume is 349 voxels against ~331 for a single-cell blob. **Extend downward:
0.2 / 0.3 / 0.45.**

### Same parameter, opposite behaviour from the sparse movie

On sparse z, `spot_sigma` 0.6 was the optimum and 0.4 collapsed (TE 0.417 vs 0.505). On
dense z, lower is better. Both are consistent with the mechanism measured earlier: at
2.8 um a finer seed cannot touch an axial fusion and only shatters objects in xy, while
at 0.7 um it resolves genuine axial structure. **Do not carry a `spot_sigma` conclusion
across the two movies in either direction.**

### Fragment counts and the mask

| arm | t=0 | t=60 | t=119 | vs GT | merge rows | median frag volume |
|---|---|---|---|---|---|---|
| `ss0.6_os1.0` | 109 | 126 | 134 | 1.07x | 3959 | 349 |
| `ss1.2_os1.0` | 101 | 117 | 120 | 0.98x | 2499 | 361 |
| `ss1.8_os1.0` | 98 | 113 | 116 | 0.95x | 2153 | 363 |
| `ss1.8_os2.0` | 101 | 115 | 116 | 0.97x | 4388 | **700** |

(GT: 100 / 119 / 126 cells.) **`outline_sigma` 2.0 is bad for this purpose** — same
`spot_sigma`, same fragment count, 2x the merge rows and 2x the median fragment volume,
and the worst fusion of any arm, because a fatter mask fuses foreground. Its one virtue
is the fewest GT nodes falling outside any fragment (15 against ~50). **Keep
`outline_sigma` at 1.0 and consider going below it.**

### Still outstanding

- `ss2.4_os1.0` running; the trend says it will be the worst on fusion.
- **All 5 detectability jobs died** on the GT scale guard (the GT declares the sparse
  movie's scale and stores world micrometers). Re-run with
  `scratch_configs/submit_t10hz1_dets_nc281_hrt_01_train_t10_highz.sh`, which carries the
  verified `allow_gt_scale_mismatch = true`. The segmentations are unaffected. That gives
  recall and over-merge; it will not change the ordering above.
- The downward extension (0.2 / 0.3 / 0.45) is the obvious next batch and can go in as a
  `--only` addition to this sweep.

### Next batch prepared: `t10hz2`, `spot_sigma` extended downward (NOT submitted)

Spec `scratch_configs/sweeps/t10hz2_nc281_hrt_01_train_t10_highz.toml`, submit
`scratch_configs/submit_t10hz2_nc281_hrt_01_train_t10_highz.sh`. 4 arms, dry run clean,
all jobs on `local` with no GPU flag. Arms: **`ss0.45`** (baseline row), **`ss0.3`**,
**`ss0.2`** (deliberate overshoot -- at 0.2 voxels the Gaussian is nearly a delta and
noise sets the seed count) and **`ss0.3_os0.5`** (the untested mask direction; t10hz1
showed os 2.0 is worse).

**A NEW `sweep_id` was required, not `--only` on t10hz1.** `launch_seg_sweep.py`
validates every label NOT being submitted against what it was launched with, and
t10hz1's `[eval]` was corrected after its det jobs went out, so any launch against that
spec now exits with "The spec no longer matches runs it already launched". The guard is
correct and its own message recommends a new sweep_id for a changed `[eval]`; the side
benefit is that these arms get working detectability instead of inheriting the five
failures. Both sweeps use the same criterion, `cell_volume` and GT, so their
`detectability.json` are comparable once t10hz1's are re-run.

**The thing to read first is NOT the detectability table.** At this end of the axis the
failure is over-segmentation, and detectability is blind to it -- a shattered nucleus
still holds a candidate for its GT marker, so recall stays high while the pool fills
with pieces the solver cannot assemble. That is precisely what sank `ss0.4` on the
sparse movie. Read fragments-per-frame (GT: 100 / 119 / 126) and median fragment volume
(~560 voxels for one cell at 0.7 um) beside the fragment-level fusion floor.

### `t10hz1` pool metrics (detectability re-run, 2026-11-19)

| arm | ss | os | recall | miss | collision | **forced** | **over-merge** | n_om |
|---|---|---|---|---|---|---|---|---|
| SPARSE `ss0.6` (current operating seg) | 0.6 | 1.0 | 0.9924 | 106 | 0.0657 | 0.0332 | 0.0708 | 984 |
| **DENSE `ss0.6_os1.0`** | 0.6 | 1.0 | 0.9952 | 67 | **0.0284** | **0.0143** | **0.0066** | **92** |
| DENSE `ss1.2_os1.0` | 1.2 | 1.0 | 0.9944 | 79 | 0.0557 | 0.0280 | 0.0105 | 146 |
| DENSE `ss1.8_os1.0` | 1.8 | 1.0 | 0.9926 | 103 | 0.0826 | 0.0419 | 0.0192 | 267 |
| DENSE `ss1.8_os2.0` | 1.8 | 2.0 | **0.9955** | **63** | 0.0801 | 0.0407 | **0.1326** | **1847** |
| DENSE `ss2.4_os1.0` | 2.4 | 1.0 | 0.9883 | 164 | 0.1333 | 0.0682 | 0.0344 | 476 |

`forced` = `(n_markers_collided - n_collisions) / n_markers`, the GT nodes no selection
can separate. **It independently reproduces the fragment-level measurement** — −57 %
here against −55.5 % there, by two different methods.

**DENSE `ss0.6` beats the sparse operating segmentation on everything at once:** recall
0.9924 -> 0.9952 (misses 106 -> 67), collision halved, **forced floor halved**
0.0332 -> 0.0143, and **over-merge down 10.7x**, 984 over-merged nodes -> 92. The tight
candidate is also physically SMALLER — 152 sparse voxels = 89.2 um^3 against 367 dense
voxels = 53.8 um^3; the raw numbers are in different voxel units and must be converted
before they are compared. This is the only change all day that improved every metric
simultaneously; every cost lever traded one against another.

**THE COLLECT TABLE RANKS THE WRONG ARM FIRST, FOR THE FOURTH TIME ON THIS DATASET.**
`collect_seg_sweep.py` sorts on recall and puts `ss1.8_os2.0` top (0.9955 against
`ss0.6`'s 0.9952 — four nodes) while its over-merge is **20x worse**, 1847 nodes against
92. That is the fat-mask failure exactly: a bigger mask makes every GT marker detectable
inside SOME blob, and recall cannot tell whether the blob holds one cell or three.
**Rank on `forced` and `over_merge_rate`; use recall only as a gate.**

`outline_sigma` is therefore closed at 1.0 from above, and `ss2.4` confirms the top of
the `spot_sigma` bracket is bad on every column. The open direction remains downward
(`t10hz2`, running).

## Results — `t10hz2`: the `spot_sigma` axis SATURATES, and `ss0.45` is a real middle (2026-11-20)

All 4 arms `completed = true`, collect clean. Two independent measurements of the same
quantity, as in `t10hz1`: `forced` from `detectability.json`
(`(n_markers_collided − n_collisions) / n_markers`, 13 996 markers, 120 frames) and the
fragment-level floor from `logs/nc281_hrt_t10/seg_fragment_floor.py` (stride 2, 6992 GT
nodes). **The script is new and reproduces `t10hz1`'s published numbers exactly** — dense
`ss0.6` 145 shared / 0.0207, which is how it was validated before the new arms were read.

| arm | ss | os | frags/GT | med frag vol | p25 | **shared** | **rate** | **forced** | recall | over-merge | n_om |
|---|---|---|---|---|---|---|---|---|---|---|---|
| SPARSE `ss0.6` (operating seg) | 0.6 | 1.0 | — | — | — | 326 | 0.0466 | 0.0332 | 0.9924 | 0.0708 | 984 |
| DENSE `ss0.6_os1.0` *(t10hz1)* | 0.6 | 1.0 | 1.08x | 338 | 207 | 145 | 0.0207 | 0.0143 | 0.9952 | 0.0066 | 92 |
| **DENSE `ss0.45_os1.0`** | 0.45 | 1.0 | **1.42x** | 233 | 109 | **60** | **0.0086** | **0.0053** | 0.9954 | 0.0032 | 44 |
| DENSE `ss0.3_os1.0` | 0.3 | 1.0 | 1.94x | 144 | 70 | **25** | **0.0036** | **0.0024** | 0.9952 | 0.0027 | 38 |
| DENSE `ss0.2_os1.0` | 0.2 | 1.0 | 1.97x | 141 | 69 | 25 | 0.0036 | 0.0024 | 0.9952 | 0.0027 | 38 |
| DENSE `ss0.3_os0.5` | 0.3 | 0.5 | 1.98x | **108** | **49** | 25 | 0.0036 | 0.0023 | **0.9960** | **0.0004** | **6** |

(GT cells per frame 100 / 119 / 126; one nucleus ≈ 560 dense voxels.)

### `ss0.2` ≈ `ss0.3` exactly — the axis is closed by saturation

25 shared on both, `forced` 0.0024 on both, 33 vs 34 collisions, median fragment volume
141 vs 144. **The predicted collapse did not happen and neither did any further gain.**
At 0.3 voxels the Gaussian is already sub-voxel, so `local_maxima` is running on
essentially raw data and lowering sigma has nothing left to change. The bracket is closed
from below by saturation rather than by failure: **do not run anything below 0.3.** The
overshoot arm did its job — it proved the end of the axis rather than winning.

### `ss0.45` IS the usable middle the sweep was run to find

It was the one unmeasured point between `ss0.3`'s 25 shared / 1.94x fragments and
`ss0.6`'s 145 / 1.08x, and it does not sit on a sharp trade-off:

| | fusion removed vs `ss0.6` | fragmentation paid |
|---|---|---|
| `ss0.45` | 145 → 60, **−59 %** | 1.08x → 1.42x |
| `ss0.3` | 145 → 25, −83 % | 1.08x → **1.94x** |

`ss0.45` buys **71 % of the available fusion reduction for 40 % of the fragmentation**.
Against the standing rule — *rank on a tracking result, never on pool metrics* — that
matters, because the known failure at this end of the axis is fragments competing with
their own merge-tree roots, and its severity scales with frags/GT. On the sparse movie
`ss0.4` had the best pool of four arms and lost **1008** detections on tracking. 1.94x is
well inside that territory; 1.42x is the more defensible bet, and `ss0.3` is the arm that
would show whether the sparse failure reproduces here.

### `ss0.3_os0.5`'s sweep win is a MASK-SHRINKAGE ARTIFACT — do not adopt it on this table

The collect table ranks it first on recall (0.9960) and its over-merge rate is **8x
below** `ss0.3_os1.0` (0.0004 vs 0.0027, 6 over-merged nodes against 38). Both are
artifacts of a smaller mask, and **both independent fusion measurements say it changes
nothing**: shared is 25 on both arms, `forced` 0.0023 vs 0.0024. What actually moved is
the mask — median fragment volume 144 → 108, p25 70 → 49, candidate `tight_volume_median`
327 → 258.

**`over_merge_rate` is only comparable at FIXED `outline_sigma`.** It counts candidates
above a fixed volume cutoff (`cell_volume × ratio` = 1120 voxels), so any parameter that
uniformly shrinks masks lowers it without separating a single fused pair. The same goes
for recall at a point threshold. **This is the fifth time on this dataset that the pool
table has ranked the wrong arm first**, and the first time the misleading column was
`over_merge_rate` rather than recall — so the `t10hz1` rule ("rank on `forced` and
`over_merge_rate`") is hereby narrowed: **rank on `forced`, which is the only column of
the four that is invariant to mask size.**

`outline_sigma` is now closed on both sides for this purpose: 2.0 fuses foreground
(`t10hz1`), 0.5 only trims masks. Keep it at 1.0.

## Results — `t30ft2` curvature factorial, complete except `c5` (2026-11-20)

`c4` and `c6` landed overnight (track logs end 06:58 and 05:58, evals 07:19). AOGM is
**unweighted** throughout, per the convention adopted 2026-11-19.

| arm | what it sets | TE | AOGMu | Det FN | TF | purity | Edge Recall |
|---|---|---|---|---|---|---|---|
| `c0_repro` (control) | — | 0.53291 | 2068 | 313 | 0.57977 | 0.60898 | 0.76420 |
| `c1_appdis_half` | appear/disappear ×0.5, no curvature | **0.49842** | 2085 | **268** | 0.54783 | 0.66734 | 0.74324 |
| `c2_w010_be045` | discrimination 1.40, bonus ≈ 0 | 0.53539 | 2022 | 339 | 0.59123 | 0.64465 | 0.76555 |
| `c3_w020_be045` | discrimination 2.80, bonus ≈ 0 | 0.53021 | 1972 | 346 | 0.58744 | 0.67605 | 0.76713 |
| `r1_curv_neutral` *(t30ft1)* | discrimination 1.40, bonus −1.40 | 0.54170 | — | 298 | 0.6152 | — | — |
| `c4_w020_be186` | discrimination 2.80, bonus −2.80 | 0.54441 | **1913** | 295 | 0.59795 | 0.61138 | **0.78291** |
| **`c6_dw075_curv`** | r1's curvature, `drift_weight` ×0.75 | **0.54779** | 1989 | 334 | 0.59621 | 0.61421 | 0.77412 |
| `c5_dw050_curv` | r1's curvature, `drift_weight` ×0.50 | still solving at 44.1 h of 48 h | | | | | |

### The factorial answers its question: THE BONUS IS THE ACTIVE INGREDIENT

Read down the bonus ≈ 0 column against the control: `c2` 0.53539 and `c3` 0.53021 against
`c0` 0.53291 — **curvature discrimination on its own does nothing**, at either strength,
and doubling it makes TE slightly worse. Now read across at fixed discrimination:
1.40 goes 0.53539 → 0.54170 (`c2` → `r1`) and 2.80 goes 0.53021 → 0.54441 (`c3` → `c4`),
**+0.0063 and +0.0142, both from the constant alone**. This confirms the decomposition
written into the spec: the weight flips which pair is chosen, the constant pays for
choosing one at all, and only the constant is moving TE. Curvature here is a
per-interior-node continuation bonus wearing a smoothness signal that the solver did not
need — its selected pairs already sat at 4.59 against the GT's 4.53.

**Verdict: supported.** The prediction was written before the arms ran and the grid
filled in as designed.

### `c1_appdis_half` rules out the cheap substitute — and this is the useful negative

The mechanism test was explicit: *if halving appear/disappear reproduces r1's gain,
curvature is not the mechanism and the 1.06 M-binary machinery is not needed.* It does
not reproduce it — **TE 0.49842, the worst arm in the batch and 0.0345 below the
control**, while buying the batch's best Det FN (268) and a purity gain. So a flat
per-track-end continuation reward is NOT interchangeable with a per-edge-pair one, and
the EdgePairs machinery earns its cost after all. **Verdict: falsified** (the hypothesis
was that it would reproduce the gain).

This also re-confirms, at ×0.5, the asymmetry already recorded at ×2: appear/disappear
moves Det FN and TE in **opposite** directions in both directions. It is a
detection/continuity dial, not a free win, and TE is on the losing side whichever way it
is turned.

### Where this leaves the t30 operating point

`c6` at TE 0.54779 is the best t30 number on this seg — above `r1_curv_neutral` (0.54170),
which the handoff has been carrying as "beats the operating point but NOT adopted", and
above the `regsweep_r09` operating point. `c4` is the AOGM minimum (1913) with the best
Edge Recall (0.78291). On the dataset's stated rule — **TE first, then AOGM** — `c6` is
the selection.

**Not adopting it, per Jennifer's standing instruction that the figure bar stays at
`r18` hi.** Recorded as the measured best, not promoted.

**`c5_dw050_curv` will probably not land**: 44.1 h of a 48 h RUNLIMIT at 10:14, and its
log has been stale since 11-19 10:09 — 24 h inside one loss-augmented solve, the
signature recorded under the SSVM reg sweep. It is the ×0.50 point of a two-point
interaction whose ×0.75 end already won the batch; if it dies, the interaction is
bracketed on one side only, which is enough to keep `c6`. `r2_curv_encourage` was
**killed at its 60 h extension** (11-20 03:47, SIGUSR2 → TERM_RUNLIMIT, no outputs), as
predicted from its 95.0 % negative-binary fraction. Both confirm the operational rule:
**the negative fraction, not the weight, sets whether a curvature arm lands.**

## Queued — `hzflow`, the dense-z flow screen (written 2026-11-20, NOT submitted)

**Jennifer chose the full dense-movie adoption chain** (2026-11-20). This is step 1 of
three: flow -> SSVM reg sweep -> tracking on the candidate segs -> new operating point.
It is the gate on everything, because the dense movie holds `raw.toml` + `segmentation/`
only, and the standing rule ranks a segmentation on a TRACKING result.

Configs `scratch_configs/opticalflow/NC281-high-resT/01_train_t10_highz/hzf_*.toml`,
submit `scratch_configs/submit_hzflow_nc281_hrt_01_train_t10_highz.sh` (login node; the
sandbox cannot `bsub`, and the sweep watcher takes only tracking/SSVM sweeps).

### Why this is a Z-ONLY screen, and why that is cheap

The dense movie is the same acquisition decimated 4x in z. **xy sampling (0.457755 µm)
and cadence (10 s) are identical**, so the whole in-plane screen that selected
`flow_l4w25` transfers verbatim — `[2d]` is byte-identical in all five arms, verified by
a key-level diff against `01_train_t10/flow_l4w25.toml` (no missing keys, no extra keys,
and the only differences are the intended `[3d]` ones).

The one thing that genuinely breaks on transfer is the z window: `[3d] winsize` z = 5 is
14.0 µm at 2.8 µm sampling and **3.5 µm at 0.7 µm** — a quarter of the physical context,
on an axis whose structure did not change. `poly_sigma` z converts the same way
(0.37 vox = 1.036 µm = 1.48 vox).

| arm | `[3d]` winsize z | poly_sigma z | levels | physical window | role |
|---|---|---|---|---|---|
| `hzf_z05` | 5 | 0.37 | 4 | 3.5 µm | **the control** — `[3d]` transferred UNCHANGED |
| `hzf_z11` | 11 | 1.48 | 4 | 7.7 µm | brackets below; one nucleus' measured z-extent |
| **`hzf_z21`** | 21 | 1.48 | 4 | **14.7 µm** | **the physical match, expected winner** |
| `hzf_z31` | 31 | 1.48 | 4 | 21.7 µm | brackets above |
| `hzf_z21_l5` | 21 | 1.48 | **5** | 14.7 µm | pyramid depth, isolated against `hzf_z21` |

**`hzf_z05` is what makes the batch decidable.** If it ties `hzf_z21`, the rescaling
argument is wrong and the z window simply does not matter here; if it loses, the batch
has paid for itself. Without it the screen could only say which rescaled window is best,
never whether rescaling was needed.

### Levels 5 is newly reachable, and every past z conclusion was drawn without it

`min_size_for_farneback_3d(0.5, levels, poly_n=3)` is **6 / 11 / 22 / 43** at levels
3 / 4 / 5 / 6 (checked today). The sparse movie has 20 slices, so levels 5 was impossible
there and **the whole dataset family's z work is at levels 4 by force, not by
measurement**. The dense movie's 80 slices pad ZERO at levels 5 and even 6. `hzf_z21_l5`
raises `[3d] levels` only — `[2d]` stays at 4 where OpenCV's 32 px floor caps it
(512 × 0.5⁴ = 32), so it is a genuine vz-only change rather than a both-sections sweep
above the cap.

### Cost and screening

5 GPU jobs, `gpu_a100`, `-n 12`, 12 h walltime. The sparse 120-frame jobs ran
1250–2100 s; 4x the voxels per frame puts these at ~1.5–2.5 h, `z31` and `l5` slowest.
Memory is flat in T.

Screen with `logs/nc281_hrt_t30/{flow_rank_by_density,score_flows_rank}.py
--dataset=01_train_t10_highz` before spending any graph build. **No scale trap here** —
both scripts divide GT world micrometers by the FLOW STORE's own axes scale, so the dense
store is handled correctly and `allow_gt_scale_mismatch` does not apply (unlike the
detectability jobs, which compare against the GT's declared scale). In-plane px are the
same unit in both movies, so the <30 px crowding bin compares directly to the sparse
screen. **Rank on that bin**; the t30 campaign burned four cheaper proxies (residual
mean, top-1, coherence, |mean v|) which each inverted against a new arm.

### Then

2. **SSVM reg sweep on the winning flow.** Weights do NOT transfer — merge-cost
   normalization moves with the merge history. On t30 this was 12–40 h per reg point and
   **the cost is set by the weakest reg point, not the average** — budget from the tail.
   Watch the bundle iteration count: a converged fit runs 32–38 `structsvm: ----- iteration`
   lines; a stalled one reaches its last header within minutes and then prints only
   Gurobi log.
3. **Tracking on `ss0.45_os1.0` and `ss0.3_os1.0`.** `ss0.45` is the defensible bet
   (1.42x frags/GT); `ss0.3` is the arm that shows whether the sparse `ss0.4` failure
   reproduces — it lost 1008 detections there at comparable fragmentation. `ss0.2` and
   `ss0.3_os0.5` are redundant with `ss0.3` and should not be tracked.
4. **Re-measure today's cost conclusions at the new operating point** — several did not
   survive an operating-point change on the sparse movie (adhesion, the edge constant).

## Results — `hzflow`: all 5 dense-z flow arms landed clean (2026-11-20)

Submitted by Jennifer 10:27:44, jobs 155653097-101, all **Successfully completed**, all 5
`opticalflow/3d/<uid>/config.toml` carry `completed = true`. 2D and 3D stores written for
every arm.

| arm | `[3d]` winsize z | levels | run time | max mem | host |
|---|---|---|---|---|---|
| `hzf_z05` | 5 | 4 | **7226 s (2.01 h)** | 3981 MB | h10u12 |
| `hzf_z11` | 11 | 4 | 5488 s (1.52 h) | 3946 MB | h10u12 |
| `hzf_z21` | 21 | 4 | 5198 s (1.44 h) | 3874 MB | h10u28 |
| `hzf_z31` | 31 | 4 | 5616 s (1.56 h) | 3864 MB | h10u28 |
| `hzf_z21_l5` | 21 | 5 | 5162 s (1.43 h) | 3911 MB | h10u28 |

The pre-submit estimate (1.5-2.3 h, from a measured 2D chunk rate of 2.5-3.1 chunks/s
against the 9600-chunk 2D array, plus the sparse reference's non-2D remainder scaled 4x)
held for all five.

**`-n 12` IS ~125x OVER-PROVISIONED AND SHOULD DROP.** Peak memory was **3.86-3.98 GB**
against 491 GB requested. On `gpu_a100` one slot is 40 GB, so **`-n 1` or `-n 2` is
ample** for a 120-frame dense flow job. The `-n 12` was carried over unexamined from the
sparse batch, where peak was 2455 MB — the same mistake, one movie earlier. Use `-n 2`
for the next flow batch.

**A smaller z window is SLOWER, and it is a real parameter effect rather than
contention.** `hzf_z05` and `hzf_z11` shared host h10u12 and differ only in `[3d]`
(winsize z 5 vs 11, poly_sigma z 0.37 vs 1.48), yet z05 took **1738 s longer**. The three
h10u28 jobs span only 5162-5616 s despite covering winsize 21, 31 and levels 5. So the
cost ordering on this axis is not monotone in window size and cannot be guessed; it is a
runtime note only, with no bearing on flow quality.

### Two tooling fixes the dense movie forced (both in `logs/nc281_hrt_t30/`)

`flow_rank_by_density.py` and `score_flows_rank.py` each needed the same two changes,
because the dense movie **has no `gt/` of its own** — the annotation was done once, on the
sparse movie.

1. **`--gt-dataset=NAME`** takes the GT from a different dataset directory. This is sound
   rather than a workaround: the GT stores WORLD micrometers and both scripts divide GT
   positions by the **flow store's own** axes scale, so the dense flow is indexed
   correctly and the GT's declared (sparse) scale is never used. That is also why no
   `allow_gt_scale_mismatch` equivalent is needed here, unlike the detectability jobs,
   which do compare against the declared scale.
2. **`_match_grid()`** repeats a GT seg frame onto a finer flow grid, per axis, integer
   ratios only. `_region_flow` averages flow over the GT mask, and `correct_seg.zarr` is
   (20, 512, 512) against the dense flow's (80, 512, 512) — a raw `ValueError: shape
   mismatch` from scipy. **Repeating each annotated slice 4x is the faithful reading, not
   a patch**: the annotator drew on 2.8 µm slices, so one drawn slice already stands for a
   2.8 µm slab = exactly 4 dense slices. A non-integer ratio raises, because that would
   mean the two stores are not the same geometry.

Both changes are inert on every existing dataset: `--gt-dataset` defaults to `--dataset`,
and `_match_grid` returns its input unchanged when the shapes already agree, so every t30
and t10 number in this log stays reproducible from these files.

## Results — the dense-z flow screen, and `hzt1`: **THE POOL RANKING IS INVERTED ON TRACKING** (2026-11-20)

### Flow screen: rescaling z matters, and the bracket is one-sided AGAIN

`flow_rank_by_density.py`, top-1 % by in-plane crowding, 13 769 GT edges. Primary bin is
`<30 px` (11 890 edges).

| flow | z window | all | **<30 px** | 30-45 | 45-60 | 60-90 | >=90 |
|---|---|---|---|---|---|---|---|
| `hzf_z05` *(control, `[3d]` unchanged)* | 3.5 µm | 93.46 | **92.55** | 98.60 | 98.72 | 99.57 | 100.00 |
| `hzf_z11` | 7.7 µm | 94.05 | 93.20 | 99.07 | 98.72 | 99.78 | 100.00 |
| `hzf_z21` *(physical match)* | 14.7 µm | 95.07 | 94.37 | 98.75 | 99.15 | 100.00 | 100.00 |
| **`hzf_z31`** | 21.7 µm | **95.58** | **94.95** | 99.07 | 99.15 | 100.00 | 100.00 |
| `hzf_z21_l5` | 14.7 µm, levels 5 | 95.07 | 94.37 | 98.75 | 99.15 | 100.00 | 100.00 |

**The control answers the question the batch was built around: rescaling z IS needed.**
`hzf_z05` is the worst arm on every bin, 2.4 pp below `hzf_z31` in the crowded bin. The
transferred `[3d]` section was integrating over 3.5 µm where it had meant 14.0.

**Monotone in the z window, with the best arm the LARGEST tested — one-sided again**,
exactly as the in-plane screen behaved on the sparse movie. The optimum may sit above 31,
and an extension (z41 / z51) is the obvious next arm if flow is ever revisited.

**Corroborated by the second scorer** (`score_flows_rank.py`, same 13 769 GT edges),
which agrees on every column and settles the ranking:

| flow | top-1 % | top-2 % | top-3 % | mean rank | residual | residual std |
|---|---|---|---|---|---|---|
| **`hzf_z31`** | **95.58** | **99.14** | **99.69** | **1.058** | **1.8245** | **1.5865** |
| `hzf_z21` | 95.07 | 98.93 | 99.54 | 1.070 | 1.8513 | 1.6451 |
| `hzf_z21_l5` | 95.07 | 98.92 | 99.54 | 1.070 | 1.8512 | 1.6449 |
| `hzf_z11` | 94.05 | 98.22 | 99.06 | 1.102 | 1.9275 | 1.8187 |
| `hzf_z05` | 93.46 | 97.68 | 98.71 | 1.130 | 1.9716 | 2.0681 |

Residual std falls monotonically with the z window, 2.0681 -> 1.5865: a wider window does
not merely win the crowded bin, it tightens the whole error distribution. The t30 campaign
burned four cheaper proxies that each inverted against a new arm, so two independent
screens agreeing end to end is the strongest form this evidence takes here.

**Levels 5 is inert and the axis is CLOSED.** `hzf_z21_l5` matches `hzf_z21` to every
printed digit. The fields are not literally bit-identical — 99.9 % of voxels differ — but
`max|a − b| = 0.009 px`, which is far below anything that moves a rank. The pyramid depth
that the sparse movie's 20 slices made impossible turns out to buy nothing at 80.

### `hzt1`: the finer segmentations LOSE, badly, and the pool table had them first

4 runs, all `completed = true`, transferred weights, same GT (13 996 nodes) and matcher
(point / 5 µm) as every other t10 number here.

| run | seg | frags/GT | pool floor | **TE** | **AOGMu** | Det FN | TF | purity | Edge Recall | pred nodes |
|---|---|---|---|---|---|---|---|---|---|---|
| **`s060_z21`** | dense `ss0.6` | 1.08x | 145 | **0.67666** | **2098** | 386 | **0.73183** | **0.82477** | **0.93551** | 14 168 |
| `s045_z21` | dense `ss0.45` | 1.42x | 60 | 0.56097 | 4905 | 182 | 0.62326 | 0.65693 | 0.88692 | 16 680 |
| `s030_z21` | dense `ss0.3` | 1.94x | 25 | 0.41935 | 11 145 | **112** | 0.47100 | 0.46823 | 0.78924 | 21 745 |
| `s045_z05` | dense `ss0.45`, flow z05 | 1.42x | 60 | 0.55451 | 4929 | 180 | 0.61432 | 0.64865 | 0.88583 | 16 692 |

**The pool ordering is exactly reversed.** `t10hz2` ranked the arms `ss0.3` > `ss0.45` >
`ss0.6` on the fusion floor (25 / 60 / 145); tracking ranks them `ss0.6` > `ss0.45` >
`ss0.3`, and the TE spread is **0.258** — not a close call.

**The AOGM components say precisely why, and the pool was not wrong about what it
measured:**

| run | fn_nodes | **fp_nodes** | fn_edges | fp_edges | ns_nodes | ws_edges |
|---|---|---|---|---|---|---|
| `s060_z21` | 386 | **558** | 888 | 266 | 0 | 0 |
| `s045_z21` | 182 | **2866** | 1557 | 300 | 0 | 0 |
| `s030_z21` | 112 | **7861** | 2902 | 270 | 0 | 0 |

Detection FN falls **386 → 182 → 112**, monotone, exactly as the falling fusion floor
promised — **the finer segmentations really do find the fused nuclei**. But false
positives rise **558 → 2866 → 7861, a 14x explosion**, and FN edges more than triple. The
solver finds the cells and then cannot assemble them: interior fragments compete with
their own merge-tree roots, are selected, and break the links. This is the quantified
form of the mechanism that sank `ss0.4` on the sparse movie, and **it reproduces on the
dense movie at the same place in the fragmentation axis.**

**The standing rule is vindicated in the strongest terms yet: rank a segmentation sweep
on a tracking result, never on pool detectability alone.** Yesterday's conclusion that
lower `spot_sigma` is better on dense z was a pool-only conclusion and is now falsified
on tracking. The fusion floor is a real quantity and still the right diagnostic for what
a cost CANNOT reach — it is simply not a ranking criterion.

### *** THE CONFOUND, which must be stated with every number above ***

**The weights were transferred, and `cohesion` is exactly the cost that governs
fragment-versus-root selection.** `cohesion_weight` is **−6.44**, fit on the sparse
`otsu_ss0.6_os1.0` merge history (3674 rows). Merge costs are normalized over the stored
history, and these arms carry **3958 / 8722 / 16 146** rows, so the normalization — and
with it the meaning of that weight — moves with every arm. A negative cohesion weight
REWARDS fragments, and the arms with the most fragments are the most miscalibrated. So
the FP explosion is partly structural (more candidates, no signal to reject them) and
partly an artifact of a weight fit elsewhere, and the two cannot be separated from this
sweep.

What survives the confound:
- **`s060_z21` beating the sparse operating point** — a comparison in its favor is not
  explained by a weight fit on a seg even closer to it.
- **`ss0.3`'s collapse** — at 7861 FP nodes and AOGMu 11 145 no plausible recalibration
  recovers 0.258 of TE. Do not adopt it.
- **The ordering `ss0.6` > `ss0.45`** is NOT safe yet; the gap is 0.116 TE and `ss0.6` is
  the arm nearest the fit. **The SSVM refit decides this, and must be run on both.**

### THE HEADLINE: dense z beats the sparse operating point on EVERY metric, untuned

| | TE | AOGMu | Det FN | TF | purity | Edge Recall |
|---|---|---|---|---|---|---|
| SPARSE `t10ec1/e4_minus0p6` (operating point) | 0.60513 | 2984 | 841 | 0.67020 | 0.78687 | 0.88728 |
| **DENSE `hzt1/s060_z21`** (transferred weights) | **0.67666** | **2098** | **386** | **0.73183** | **0.82477** | **0.93551** |
| delta | **+0.0715** | **−886 (−30 %)** | **−455 (−54 %)** | **+0.0616** | **+0.0379** | **+0.0482** |

Same GT, same matcher, same metric set; the dense evals carry
`allow_gt_scale_mismatch = true` and nothing else differs in the comparison. **Detection
FN is more than halved** — the 841 that framed the whole campaign is now 386 — and this
is with weights that were never fitted to this movie. The dense-z adoption is justified
on tracking, not just on pool metrics.

### Next

1. **SSVM refit on `ss0.6` and `ss0.45`** (flow `hzf_z21`), which is the only thing that
   can rank those two. Drop `ss0.3`.
2. The flow winner `hzf_z31` was NOT used by `hzt1`, which ran on `hzf_z21`. The flow
   control arm puts the z05→z21 effect at **+0.0065 TE**, an order of magnitude below the
   segmentation effect, so re-running `hzt1` on `z31` is not urgent — but the refit should
   use `hzf_z31`, and the z window deserves one extension arm.

## Queued — `hzssvm1`, the dense-z SSVM refit (written 2026-11-20, NOT submitted)

Spec `scratch_configs/sweeps/hzssvm1_nc281_hrt_01_train_t10_highz.toml`. 2 segmentations
x 11 regularizer points = **22 fits**, `stage = "ssvm"`, dry run clean. Submit with
`sweep_request.py submit` (within the watcher's 30-run / 80-job caps).

**Why.** `hzt1` ranked the dense segmentations with weights transferred from the sparse
movie, and `cohesion_weight = −6.44` was fit on a 3674-row merge history against these
arms' 3958 and 8722. Cohesion governs fragment-versus-root selection and a negative
weight REWARDS fragments, so `ss0.45` was structurally disadvantaged. The refit is the
only thing that can rank the two. `ss0.3` is dropped.

Arms `s060_r02..r12` and `s045_r02..r12`; the r-numbering matches the sparse grid so
`r10` is the same `ssvm_reg` (0.000316, the sparse winner). Flow is **`hzf_z31`**, the
screen winner — deliberately not `hzf_z21`, which `hzt1` used.

### A BLOCKER THIS UNCOVERED: the fit needs the GT on the CANDIDATE grid

`gt_annotation._overlaps_for_candidate` does `gt_seg_t[cand_mask]`, so the GT label
volume and the fragments must share a grid. The hand GT is (120, 20, 512, 512) and the
dense fragments are (120, 80, 512, 512) — **the fit raises on the original GT.**
Evaluation never hits this, because the point matcher works on centroids and
`evaluate_tracking` passes `segmentation_path=None`; that is why every `hzt1` eval ran
clean and the problem only appears now.

Fix: `01_train_t10_highz/gt/manual/`, built by
`logs/nc281_hrt_t10/make_densez_gt_seg.py` — **derived, not an annotation**, with a
`PROVENANCE.md` saying so. `correct_tracks.zarr` is a verbatim copy; `correct_seg.zarr`
places annotated slice k on dense slice 4k and leaves the slices between EMPTY.
`dense[4k] == sparse[k]` was re-verified bit for bit against the raw arrays rather than
taken from the note, so nothing is moved and nothing is invented. The spec's `gt_tracks`
still points at the ORIGINAL sparse store.

**A z-REPEAT was tried first and is wrong.** Filling 4k+1..4k+3 invents annotation the
nucleus does not fill: GT-mask coverage by the dense fragments drops to **0.58**, against
**0.94–0.98** for the original on the sparse grid. Injection is exact, because
IoGT = |cand ∩ gt| / |gt| normalizes by the annotated volume.

### A real constraint this measurement exposed, and it is NOT the resampling

Even with exact injection, GT coverage by the dense fragments is **0.616** (identical on
both arms) against 0.94–0.98 on the sparse movie. The cause is the segmentation, not the
GT: dense `ss0.6`'s median fragment is **338 voxels against a ~560-voxel nucleus**, so a
single fragment covers ~60 % of a hand-drawn mask and that is the IoGT ceiling for any
candidate. **About 5.6 % of GT cells therefore fall below `iogt_threshold = 0.5` and
will not be matched by the fit**, against ~0 % on the sparse movie.

0.5 is kept so these fits stay comparable to the sparse ones. If that 5.6 % matters the
knob is `iogt_threshold`, and it must move on BOTH arms or neither. **This also says
something about the dense segmentation worth remembering: it is tight in extent while
accurate in position** — which is invisible to the point matcher the campaign ranks on,
and exactly why `hzt1`'s Detection FN looked so good.

### Cost — the tail sets the budget

On t30 fit time grew **~2.5x per quarter-decade step DOWN** the grid (11.8 → 41 → 155 →
419 min) and two fits parked inside one loss-augmented ILP for 9–14 h. Expect `r11`/`r12`
to be the long poles and some not to land; acceptable, since the sparse winner sits
mid-grid at `r10`. 48 h fit walltime, 4 h eval. **Diagnose a stall by bundle iteration
count** — a converged fit prints 32–38 `structsvm: ----- iteration N` lines.
`ablate_curvature = true` throughout; `graph_cache = false` because 11 fits per seg would
race on one cache key.

## Results — `hzssvm1`: **`ss0.6` CONFIRMED over `ss0.45`, but the refit does NOT beat the transferred weights** (2026-11-23)

All **22 of 22** fits converged (27-80 bundle iterations, no stalls) and all 22 evals
landed. The feared tail never materialized: fit time grew ~1.5x per quarter-decade step
down the grid, not t30's ~2.5x, and the slowest arm (`s045_r12`) took **156 min** against
the 48 h walltime. `s060` is 3.9-22 min end to end. Collected with
`collect_sweep.py --metric-set overlap`; AOGM is the UNWEIGHTED sum of the six counts.

### The confound is removed and `ss0.6` wins at every matched point

| reg | `s060` TE | `s045` TE | ΔTE | `s060` AOGMu | `s045` AOGMu |
|---|---|---|---|---|---|
| r02 | 0.61203 | 0.42145 | **+0.191** | 2335 | 7817 |
| r04 | 0.65626 | 0.47709 | **+0.179** | 2255 | 6931 |
| r06 | 0.66911 | 0.53846 | **+0.131** | 2397 | 5668 |
| r07 | 0.67289 | 0.58472 | **+0.088** | 2571 | 4656 |
| r09 | 0.67071 | 0.64507 | +0.026 | 2747 | 3625 |
| r10 | **0.67529** | 0.64849 | +0.027 | 2952 | 3756 |
| r12 | 0.66519 | 0.64623 | +0.019 | 3643 | 4095 |

**`ss0.6` beats `ss0.45` on TE AND on AOGM at all 11 matched regularizer points**, by
0.019-0.191 TE. The gap narrows toward weak regularization but never closes or inverts.
`ss0.45`'s best AOGMu (3625, at r09) is worse than `ss0.6`'s *worst* interior point.
**The `hzt1` ordering survives its own confound**, so the dense segmentation is settled:
`sweeps/t10hz1/runs/ss0.6_os1.0`.

The mechanism is the one `hzt1` showed, now with the weights fit in place: on the
fragmented pool the fit goes maximally conservative rather than learning to reject
fragments. `s045` carries **28-82 fp_nodes against 1493-2964 fn_nodes** — it buys purity
(up to 0.9092) by declining to select, which is exactly the trade TE punishes.

### But the refit LOSES to the transferred-weight run, on both metrics

| | TE | AOGMu | fn_nodes | fp_nodes | fn_edges | flow |
|---|---|---|---|---|---|---|
| **`hzt1/s060_z21`** (sparse r10 fit + edge shift −0.60, TRANSFERRED) | **0.67666** | **2098** | **386** | 558 | **888** | `hzf_z21` |
| `hzssvm1/s060_r10` (dense refit, TE max) | 0.67529 | 2952 | 1095 | 158 | 1458 | `hzf_z31` |
| `hzssvm1/s060_r03` (dense refit, AOGM min) | 0.64682 | 2229 | 441 | 565 | 1010 | `hzf_z31` |
| `hzssvm1/s060_r07` | 0.67289 | 2571 | 825 | 317 | 1223 | `hzf_z31` |

**No dense refit beats the transferred weights on either metric** — and the refit ran on
the BETTER flow (`hzf_z31` over `hzf_z21`, worth ~+0.0065 TE in the refit's favor), so the
flow difference makes the result worse, not better. The AOGM gap is 854 (29 %) at the TE
maximum; the arm that does approach it on AOGM (`r03`, 2229) pays 0.030 TE.

**The FN classification says exactly what is wrong, and it is not the pool.** Segmentation
miss is a **constant 67** across every arm — same seg, same candidates, that is the real
floor. Everything else is selection:

| run | FN total | seg miss | **solver miss** | matcher miss |
|---|---|---|---|---|
| `hzt1/s060_z21` (transferred) | 386 | 67 | **28** | 291 |
| `hzssvm1/s060_r04` | 520 | 67 | 145 | 308 |
| `hzssvm1/s060_r07` | 825 | 67 | 370 | 388 |
| `hzssvm1/s060_r10` | 1095 | 67 | **522** | 506 |

The dense refits leave **145-522 candidates unselected that the transferred weights do
select**, at 28. This is the under-selection signature, and it is the same thing measured
on Huh7: the transferred vector carries a summed edge constant of **−7.49** (the −0.60
shift off the sparse per-edge cost mean), so edges are nearly free and marginal nodes come
along with them, where the dense fits put the summed edge constant at only **−0.69**
(`s060_r10`, 3 x −0.2306) to **−2.71** (`s060_r07`). **The dense fits price edges 4-11x
dearer than the adopted sparse operating point.**

Two explanations are live and are not separated by this sweep:

1. **The edge budget.** Directly testable, cheap, tracking-only — the dense analogue of
   `t10ec1`. On the sparse movie the −0.60 shift moved fn_nodes 999 -> 841 and AOGMu
   3080 -> 2984, which is a smaller effect than the 1095 -> 386 seen here, so the shift
   alone probably does not close the whole gap.
2. **`iogt_threshold` and the derived GT.** GT coverage by the dense fragments is
   **0.616** against 0.94-0.98 on the sparse movie, so ~5.6 % of GT cells sit below
   `iogt_threshold = 0.5` and the fit sees them as NEGATIVES — i.e. it is trained to not
   select cells that are really there. That is a mechanism which produces precisely this
   error profile, and it is absent from the transferred weights because they were fit on
   the sparse movie where coverage is ~0.95. Testing it costs refits, not tracking runs,
   and the knob must move on both arms or neither.

**`matcher miss` is 291 even in the best run** and tracks solver miss loosely. It is the
5 µm point matcher against a segmentation that is tight in extent, and it is a diagnostic,
not a lever.

### Next

1. **The edge-constant axis on the dense refit** — base `hzssvm1/runs/s060_r10`, shifts
   around the sparse knee, as tracking runs with `weights_from`. Cheap and it tests
   explanation 1 directly. Add `s060_r07`/`s060_r04` as second bases if the axis moves the
   TE maximum, since those sit at 370/145 solver miss instead of 522.
2. **An `iogt_threshold` arm**, if 1 does not close the gap: one lower threshold on both
   `s060` and `s045` at r10. Tests explanation 2. Refits, so budget accordingly — `s060`
   is cheap (15 min at r10).
3. **The dense operating point is not adopted.** `hzt1/s060_z21` is still the best dense
   number and is still transferred weights, which is not an operating point. Deciding
   between "adopt the transferred vector" and "adopt a refit" is Jennifer's call and
   should wait for 1.
4. Unchanged from 2026-11-20: `t30_highZ` does not exist (three-value edit in
   `cadence_sampling_figure.py`); one flow extension arm (z41/z51); `01_train_t10` has no
   hand-tuned control; there is no `01_test_t10`.

## TEST-SET ANNOTATION: the dense-to-sparse seed (2026-11-23)

The optimization is PAUSED (the edge-constant batch is written up under "Results —
`hzssvm1`" but not submitted). The new workstream is annotating `01_test_t10`, seeded
with MHAT predictions so Jennifer corrects rather than draws.

**The problem.** The best train result stands on the DENSE-z movie, but 80 planes per
frame is not hand-correctable; the annotation must happen on the sparse 20-slice grid.

**The decision: run the pipeline dense end to end and downsample the OUTPUT.** Not
before tracking, for three reasons, the third decisive:

1. `run_tracking.py:285-303` takes the world `scale` off the SEGMENTATION's axes, so a
   downsampled seg either keeps z = 0.7 (every z distance wrong by 4x) or declares 2.8
   and trips the seg-vs-raw `axes_mismatch` check.
2. `create_multihypo_graph.py:299-306` indexes `raw_img[sl]`, `flow_3d[sl]`,
   `flow_2d[sl]` with the FRAGMENTS' bounding box, so all four must share one grid.
3. Candidate positions, `area`, the merge-history normalization and the drift costs
   would be computed on a 20-slice grid again — that IS the sparse configuration
   (TE 0.605 against the dense 0.677). The dense seg and flow would be paid for and
   discarded.

The track GRAPH needs no regridding: geff positions are world micrometers and dense
voxel 4k and sparse voxel k are both at world z = 2.8k.

**`[::4]` SLICING IS NOT USABLE — measured, not assumed.** On `hzt1/s060_z21`
(14 168 nodes) it drops **314 nodes (2.22 %)**, every one with z extent under 4 dense
slices (any run of >= 4 consecutive slices contains a multiple of 4). Of those, **76 %
are within the 5 um match radius of a real GT cell** and **206 are interior nodes** —
each a silent track break, the worst defect an annotation seed can carry.

**The rule adopted instead** (`logs/nc281_hrt_t10/downsample_pred_seg_z.py`, the mirror
of `make_densez_gt_seg.py`): fold each group of 4 dense planes into one output plane, so
no node is lost for want of a sampled plane; within a group paint the LARGEST label
first so the smallest wins contested pixels (stacked nuclei, 314 -> 60); then a
guarantee pass returns each still-swallowed label the pixel where it spans the most of
the group's planes (60 -> **0**, at 80 one-voxel seeds, 0.56 %). Jennifer chose the
forced seeds over honest gaps — a one-voxel blob is clickable, a missing node is
invisible.

**It also matches the hand-annotation style, which slicing does not:**

| | z extent (of 20) | volume |
|---|---|---|
| hand GT `01_train_t10` | median 4 | median 142 vox |
| projection | median 3 | median 123 vox |
| plain `[::4]` | 966 nodes 1 slice thick | median 89 vox |

**Centroids are recomputed from the projected regions** (Jennifer, for consistency with
the train annotations). Verified on the train run: 0 nodes dropped, labels and graph
nodes in exact bijection, centroids reproduce an independent recompute to 0.0e+00, and
GT proximity recall at 5 um falls only **0.9932 -> 0.9917** (21 of 13 996) — the z
quantization costs essentially nothing against that radius. Centroid shift median
1.110 um, max 3.073 um. Output at `<run>/downsampled_z4/` with a `PROVENANCE.md`; the
source run is untouched. **`area`, `intensity`, `cohesion`, `adhesion`, `flow` and
`num_leaves` are copied verbatim and still describe the DENSE region** — do not quote
them off a seed store.

**`01_test_t10 == 01_test_t10_highz[::4]`, verified bit for bit**, so the sparse movie
she annotates against is exactly the dense movie's planes 0, 4, 8, ... The same holds
for train, re-checked at the same time.

### SUBMITTED by Jennifer from a login node, 2026-11-23

`scratch_configs/segmentation/NC281-high-resT/01_test_t10_highz_seg.toml` +
`submit_01_test_t10_highz_seg.sh`. Segmentation parameters are the adopted train
values copied VERBATIM (diffed: only `raw_path`, `output_dir`, `exp_uid` differ);
`exp_uid = "otsu_ss0.6_os1.0"`. `local`, 8 slots, 8:00 — the identical-shape train run
peaked at 58 GB in 1704 s. No `-gpu` (otsu), no `module load gurobi` (no ILP).

**NOT a seg sweep**: `launch_seg_sweep.py` requires an `[eval]` GT for detectability and
the test set has none by construction. One run, one bsub.

`01_test_t10_highz/` does not exist yet; `bind_raw` writes `raw.toml` on the first run.

### Still to write for this workstream

1. ~~The test flow config~~ — WRITTEN 2026-11-23, `hzf_z31` chosen on tracking by
   `hzt2`: `scratch_configs/opticalflow/NC281-high-resT/01_test_t10_highz/hzf_z31.toml`
   + `scratch_configs/submit_hzflow_nc281_hrt_01_test_t10_highz.sh`. `-n 2` on
   `gpu_a100`, 6:00 (train ran 5616 s at 3864 MB peak). Waiting for Jennifer to submit;
   it does NOT depend on the segmentation, only on `raw.toml` existing.
2. The test **tracking** config. Open question carried from the optimization: which
   weights seed it. `hzt2/s060_z31`'s transferred vector is the best dense result but
   the edge-constant batch could move it, so seeding now accepts a slightly worse seed.

## Results — `hzt2`: **the flow screen winner DOES win on tracking, and it is a new dense best** (2026-11-23)

Request `hzt2_20261123-165738`, 2 runs + 2 evals, spec
`scratch_configs/sweeps/hzt2_nc281_hrt_01_train_t10_highz.toml`. Submitted through the
watcher; dry run clean (`module load gurobi` present, dependent eval gated).

**Why it exists.** The test flow config must copy one of two things, and the two rules
disagree: "copy the flow that produced the best tracking" says `hzf_z21`, "copy the best
flow" says `hzf_z31`. The flow screen ranked `z31` first on two independent scorers, but
**`z21 -> z31` has never been measured on tracking** — the only tracking number on the
flow axis is +0.0065 TE for `z05 -> z21` on the `ss0.45` seg, a different step on a
different segmentation. This dataset has burned four cheaper flow proxies that each
inverted against a new arm, so the proxy does not get the final word.

**The control is exact.** `[base]` reproduces `hzt1/runs/s060_z21/config.toml` verbatim
(diffed key by key, weights included), and `hzf_z21` vs `hzf_z31` differ in exactly one
value: `[3d] winsize[0]`, 21 vs 31 — 14.7 um against 21.7 um of z window. The 2D
section, every other 3D parameter and the segmentation are identical, so any difference
IS the z window. `track_slots = 8` matches the incumbent rather than the ~2 the job needs
(552 s, 1.4 GB peak), because Gurobi's thread count can resolve equal-cost ties
differently.

| arm | flow | purpose |
|---|---|---|
| `s060_z31` | `hzf_z31` | the screen winner |
| `s060_z21_repro` | `hzf_z21` | re-run of the incumbent, to establish the noise floor |

**Decision rule (Jennifer, 2026-11-23):** beats TE 0.67666 / AOGMu 2098 -> the test flow
copies `hzf_z31`'s parameters; does not -> it copies `hzf_z21`'s. The repro arm is what
says whether a small difference is real: the solve should be bit-identical to `hzt1`, so
if `z31` lands within a few 1e-4 of the incumbent the flow axis is flat here.

### Result: `hzf_z31` adopted for the test flow

All 4 jobs DONE in ~14 min.

| run | flow | TE | AOGMu | fn_nod | fp_nod | fn_edg | fp_edg | ns | Det F1 | TF |
|---|---|---|---|---|---|---|---|---|---|---|
| `hzt1/s060_z21` (incumbent) | `hzf_z21` | 0.67666 | 2098 | 386 | 558 | 888 | 266 | 0 | 0.9665 | 0.7318 |
| `hzt2/s060_z21_repro` | `hzf_z21` | 0.67666 | 2098 | 386 | 558 | 888 | 266 | 0 | 0.9665 | 0.7318 |
| **`hzt2/s060_z31`** | **`hzf_z31`** | **0.67841** | **2077** | 386 | 558 | **877** | **256** | 0 | 0.9665 | **0.7330** |

**The repro is EXACTLY the incumbent** — TE to 6 decimals, AOGM, and all six counts.
So the solve is deterministic on this dataset and **the noise floor for this comparison
is literally zero**, which is what licenses reading a +0.00174 TE difference at all.

**`z31` wins: TE +0.00174, AOGMu −21**, plus TF and purity. Small, and ~40x below the
segmentation effect exactly as the earlier estimate said — but real.

**The LOCATION of the difference is the proof it is not an artifact.** Node counts are
UNCHANGED to the integer — fn_nodes 386, fp_nodes 558, ns_nodes 0, Detection F1 0.9665 on
both arms — and the entire delta is edges: **fn_edges −11, fp_edges −10**. Flow enters
the model only through `drift_dist` on edges, so a better flow should move edges and
nothing else. It moved 21 edges and zero nodes.

**Decision (per the pre-registered rule): the test flow copies `hzf_z31`'s parameters.**
`hzt2/runs/s060_z31` is also now the best dense train result, superseding
`hzt1/runs/s060_z21`, though it is still TRANSFERRED weights and still not an operating
point — the edge-constant batch is unaffected and remains the next optimization step.

**The bracket is still one-sided.** `z31` is the largest window tested and now wins
monotonically on both proxy scorers AND on tracking, so the optimum may sit above 31. An
extension arm (z41/z51) stays a loose end; at +0.0017 TE it is not worth blocking the
test set for.

## RUNNING — `hzdw1`, drift SLOPE x edge-constant LEVEL on the dense movie (2026-11-23)

Request `hzdw1_20261123-194213`, 10 runs + 10 evals, spec
`scratch_configs/sweeps/hzdw1_nc281_hrt_01_train_t10_highz.toml`. Dry run clean. Purpose:
pick tracking parameters to transfer to the held-out `01_test_t10_highz`, whose
segmentation and flow are now built. Base is `hzt2/runs/s060_z31` (TE 0.67841 / AOGMu
2077), whose weights came from the SPARSE operating point and have never been tuned on
the dense graph.

### `drift_weight` is NOT closed here, despite the CLOSED-list entry

That entry is a **t30** conclusion and its argument is narrower than it reads:
`w * drift_dist + c` is monotone in `drift_dist`, so scaling `w` cannot reorder two
COMPETING EDGES OUT OF THE SAME NODE. It says nothing about the edge-versus-appear trade,
which is what the constant governs — and on t30 the measured best (`c6_dw075_curv`,
0.54779 against r09's 0.5329) WAS a drift-weight change, at k = 0.75 with its cost mean
held. **`drift_weight` has never been swept on t10 at all**: `t10ft1` covered cohesion /
adhesion / appear-disappear / edge constant, `t10ec1` the edge constant alone. New
ground, and live as an interaction.

### Measured on this graph — `logs/nc281_hrt_t10/edge_cost_axes.py` (new tool)

90 255 candidate edges on `s060_z31`:

| attribute | mean | std | weight | cost mean | cost std |
|---|---|---|---|---|---|
| `drift_dist` | 6.8052 | 6.0637 | 1.650846 | **11.2343** | **10.0102** |
| `area_diff` | 0.5994 | 0.4879 | 3.435914 | 2.0594 | 1.6764 |
| `intensity_diff` | 47.574 | 54.387 | 0.033127 | 1.5760 | 1.8017 |

Summed edge constant −10.8529. **Summed per-edge cost: mean 4.0167, std 10.9276,
mean/std 0.368, 40.3 % negative.** Drift is **76 % of the cost mean and 92 % of the cost
std** — it *is* the edge cost here, so a slope axis on drift is the slope axis.

**Two independent readings say edges are expensive at this operating point.** 40.3 % of
candidates carry negative cost (Huh7 reference: 79 % hand-tuned against 38-44 % for SSVM
fits — this is the fit-like regime, even though these weights arrived via an edge shift);
and **`appear_constant` is 2.27x the summed per-edge cost mean**, against 0.94 at sparse
r10 and 0.82 at r07. `fn_edges = 877` is also the single largest AOGM term in the base.
Hence a grid that leans cheaper, with one arm checking the dear direction so the sign is
not assumed.

### The two axes are orthogonal by construction — do not replace this with a raw grid

Scaling `drift_weight` naively moves the edge cost's SPREAD and MEAN together, confounding
the two questions. The house convention (`t30ft2`'s c5/c6) scales the weight and HOLDS its
cost mean, isolating slope; level is then `t10ec1`'s parameterization, a shift in units of
the summed per-edge cost mean:

    drift_constant(k, s) = -7.4905573956 + (1 - k) * 11.2342668 + s * 4.0167113

`area_constant` / `intensity_constant` stay at the fitted −1.6811809528822255 — the three
edge constants are degenerate, so only one is swept.

| | shift +0.30 | 0.00 | −0.30 | −0.60 |
|---|---|---|---|---|
| k = 0.75 (std 7.51) | — | `k075_sp00` | `k075_sm30` | `k075_sm60` |
| **k = 1.00 (std 10.01)** | `k100_sp30` | **`k100_sp00` = CONTROL** | `k100_sm30` | `k100_sm60` |
| k = 1.50 (std 15.02) | — | `k150_sp00` | `k150_sm30` | `k150_sm60` |

**The centre cell is the control**: `k100_sp00` reproduces `s060_z31` exactly, and `hzt2`
proved the solve is deterministic here (its repro matched to 6 decimals on every count).
If `k100_sp00` does not land on TE 0.67841 / AOGMu 2077, nothing else in the grid is
readable.

Read on TE then unweighted AOGM; watch fn_edges / fp_edges down the shift axis and
fn_nodes / fp_nodes across k. ~9 min and 1.4 GB per run.

## Test-set chain status (2026-11-23)

| stage | state |
|---|---|
| segmentation `otsu_ss0.6_os1.0` | **DONE**, `completed = true` |
| flow `hzf_z31` | RUNNING (submitted by Jennifer) |
| tracking | parameters pending `hzdw1` |
| downsample to sparse grid | tool written and validated on train |

**The test segmentation differs from train in a way that matters for the transfer.** Same
parameters, same raw mean intensity (799.6 vs 799.5), but:

| | train `ss0.6` | test `ss0.6` |
|---|---|---|
| fragments / frame | 124.8 (103-144) | **161.5 (86-224)** |
| foreground vox / frame | 41 824 | **49 277 (+18 %)** |
| vox per fragment | 335 | 305 (−9 %) |
| merge-history rows | 3 958 | **5 591 (+41 %)** |

The field is genuinely denser (+18 % foreground at identical exposure) with marginally
finer splitting. Normal held-out variation — but **merge costs are normalized over the
stored merge history, and test carries 41 % more rows, so `cohesion_weight` will not mean
quite the same thing there.** This is the same normalization confound `hzssvm1` existed to
remove for the segmentation comparison; it is unavoidable on a set with no GT to refit
against, and must be stated wherever the test numbers are quoted.

## Results — `hzdw1` + `hzdw2`: the edge constant is the lever, and the PREDICTION WAS WRONG (2026-11-23)

15 arms, all DONE. `hzdw1`'s centre cell `k100_sp00` reproduced `s060_z31` exactly
(TE 0.67841 / AOGMu 2077), so both grids are readable.

### Dearer edges win, not cheaper

Every pre-registered reading pointed the wrong way: 40.3 % of candidates carried negative
cost (the SSVM-fit regime, against 79 % for Huh7 hand-tuning), `appear_constant` was 2.27x
the per-edge cost mean, and `fn_edges = 877` was the largest AOGM term. **The binding
constraint was over-selection of false-positive NODES, not under-linking.**

The k = 1.00 row, every axis monotone except TE's one dip at the inherited control:

| shift | DRAWS (fn_nod) | DELETES (fp_nod) | TE | AOGMu | AOGM_ctc |
|---|---|---|---|---|---|
| −0.60 | 365 | 619 | 0.68364 | 2159 | 5894.5 |
| −0.30 | 379 | 577 | 0.68335 | 2104 | 5957.5 |
| 0.00 (control) | 386 | 558 | 0.67841 | 2077 | 5989.5 |
| +0.30 | 393 | 525 | 0.68734 | 2041 | 6015.0 |
| +0.60 | 405 | 490 | 0.69359 | 1995 | 6071.0 |
| **+0.90** | 426 | 448 | **0.69911** | **1969** | 6235.0 |

**`k100_sp90` is the best measured dense result: TE 0.69911 / AOGMu 1969**, +0.021 TE and
−108 AOGM over `s060_z31`. The slope axis is secondary and has an interior optimum:
k = 1.50 is clearly bad (TE 0.67289 at shift 0), k = 0.75 and 1.00 are close, k = 0.50
only competitive at a dear constant.

**THE AXIS IS STILL NOT BRACKETED.** +0.90 is the most positive shift tested and TE and
AOGM were both still improving. `k100_sp90` is adopted for the test transfer, and the
extension is sweep `hzdw3` (submitted 2026-11-23) — if it finds a better point on TE+AOGM,
the test config is superseded.

### `collect_sweep`'s convergence check is unreliable on a mean-compensated spec

On `hzdw1` it printed "`drift_constant` interior -> bracketed" for a winner that was the
most positive shift tested. It compares raw `drift_constant` across the whole run set, but
a mean-compensated spec entangles both axes in that one number: at k = 0.75 the constant
is −4.68, numerically above k = 1.00's +0.30 shift (−6.29). **Read the at-edge warning per
row, by hand, on any spec that compensates a constant against a weight.**

### The annotation-effort reading, which is NOT the house metric

For seeding a hand annotation the question is operations, not fidelity. Two corrections
were needed to get the count right:

1. **`fn_analysis`'s "matcher miss" does NOT mean a spare object is available.** It is a
   pure nearest-neighbour distance test (`fn_analysis.py:984`) that never checks whether
   the nearby object is already another GT node's match. traccuracy's `PointMatcher` is
   strictly one-to-one (Hungarian + distance cap), so **a spare object within the
   threshold of an unmatched GT node is impossible by optimality** — pairing them would
   strictly improve the assignment. Measured: **SPARE = 0 in every arm.**
2. Of the contested cases, **90.4 % are genuine fusions** (the claiming object's mask
   covers the unmatched GT centroid) and 9.6 % are background. **napari has no cut
   operation** (Jennifer), so a fusion is redrawn like anything else.

So **DRAWS = `fn_nodes`, with no discount**, and DELETES = `fp_nodes`.

**The unweighted AOGM is the wrong proxy for this purpose**: it weights a FN node and a FP
node equally at 1, while in napari a FN node is a multi-slice 3D paint and a FP node is one
click. The CTC weighting (FN 10, FP 1) encodes almost exactly that premium — and the two
rank these 15 arms **almost exactly inversely** (`AOGM_ctc` best: `k150_sm30` 5893.0;
`AOGMu` best: `k100_sp90` 1969, which is 13th of 15 on `AOGM_ctc`). The exchange rate along
the row is only **2.0-4.7 deletes per extra draw**, so the minimum-effort arm depends on
the draw:delete time ratio R: R ≤ 2 -> `k050_sp30`, R = 3 -> `k100_sp30`, R >= 5 ->
`k100_sm60`.

**Jennifer chose `k100_sp90` (2026-11-23) — best TE and best unweighted AOGM**, accepting
426 draws against `k100_sm60`'s 365 (+61) for 171 fewer deletes, +0.0155 TE and −190 AOGMu.
Tools: `logs/nc281_hrt_t10/edge_cost_axes.py` (new); the effort/contested analyses are
scratchpad one-offs, recipe recorded above.

## Test-set chain: tracking config written, waiting on flow (2026-11-23)

| stage | state |
|---|---|
| seg `otsu_ss0.6_os1.0` | **DONE** |
| flow `hzf_z31` | 2D **DONE**, 3D running (~16:04 ETA; 2D took 57 min on 2 slots against train's 58.5 on 12, so `-n 2` cost nothing) |
| tracking `t10hz_test_sp90` | config + submit script written, **waiting for Jennifer** |
| downsample to sparse grid | tool written and validated on train |

Config `scratch_configs/tracking/NC281-high-resT/01_test_t10_highz/t10hz_test_sp90.toml`,
submit `scratch_configs/submit_hztrack_nc281_hrt_01_test_t10_highz.sh`. Diffed against
`hzdw2/runs/k100_sp90`: **no unexpected parameter differences** (only raw_path, output_dir,
seg_result, exp_uid, weights_from). Filed in the train config tree per
`scratch_configs/tracking/NC281-high-resT/README_test_datasets.md` — every value was chosen
on train, so it carries no test-derived information. **Do not tune it against test data**;
the moment one is, it moves under `<D>/logs/QUARANTINE/`.

No eval job: the dataset has no GT, which is why it is being annotated. That is also why it
is a plain bsub and not a watcher sweep (the watcher submits a dependent eval per run). The
script's preflight refuses while any input is `completed = false`, which is what it is doing
now against the running 3D flow.

## RUNNING — `hzdw3`, find the FAR SIDE of the edge-constant axis (2026-11-23)

Request `hzdw3_20261123-204628`, 6 runs + 6 evals, spec
`scratch_configs/sweeps/hzdw3_nc281_hrt_01_train_t10_highz.toml`. Dry run clean.

`hzdw1`+`hzdw2` walked the constant from −0.60 to +0.90 with TE and AOGM still improving
at the top, so the axis was adopted unbracketed. This closes it.

**Why it had not turned over, and why the arms are spaced wide instead of crawling by
0.30.** The summed per-edge cost mean is `4.0167 * (1 + s)` and a track BREAK costs
`appear + disappear = 17.55`. At s = +0.90 the mean edge costs 7.63 — only **0.43 of a
break** — so extending a track is still a bargain and the solver has no reason to stop.
Parity arrives near **s ≈ 3.37**:

| shift | cost mean | vs a break |
|---|---|---|
| +0.90 (adopted) | 7.63 | 0.43 |
| +1.20 | 8.84 | 0.50 |
| +1.60 | 10.44 | 0.60 |
| +2.00 | 12.05 | 0.69 |
| +2.50 | 14.06 | 0.80 |
| +3.00 | 16.07 | 0.92 |
| +3.60 | 18.48 | **1.05** |

k is held at 1.00 throughout: `hzdw1` found the slope axis secondary with an interior
optimum (1.50 clearly bad, 0.75 and 1.00 close), so the interaction waits until the level
axis is closed.

**If TE is still climbing at +3.60, the edge constant is not the lever and appear/disappear
is** — that is the pre-registered failure criterion for this batch. Watch `fn_edges`, which
has been FALLING (877 → 864 up to +0.90): the turnover will appear there first, as the
solver starts breaking tracks rather than paying for them. DRAWS (`fn_nodes`) is expected to
keep climbing either way; record it with any new winner.

## Results — `hzdw3`: THE EDGE-CONSTANT AXIS IS CLOSED (2026-11-23)

6 arms, all DONE. The turnover is found and the axis is bracketed on both metrics.

| shift | TE | AOGMu | DRAWS (fn_nod) | DELETES (fp_nod) | **fn_edges** |
|---|---|---|---|---|---|
| 0.00 (control) | 0.67841 | 2077 | 386 | 558 | 877 |
| +0.90 (was adopted) | 0.69911 | 1969 | 426 | 448 | 864 |
| **+1.20** | 0.70557 | **1920** | 446 | 398 | **856** |
| +1.60 | 0.70811 | 1948 | 505 | 330 | 893 |
| +2.00 | **0.70819** | 1996 | 585 | 233 | 958 |
| +2.50 | 0.69424 | 2377 | 818 | 161 | 1179 |
| +3.00 | 0.64093 | 3635 | 1439 | 59 | 1862 |
| +3.60 | 0.54107 | 7787 | 3457 | 20 | 3958 |

**The collapse lands where the arithmetic predicted.** Parity between the mean edge and a
track break (`appear + disappear` = 17.55) was predicted at s ≈ 3.37; +3.00 and +3.60 fall
apart (DRAWS 1439 then 3457, TE 0.641 then 0.541). The appear/disappear budget really is
what bounds this axis.

**`fn_edges` called the turnover first, as pre-registered** — minimum at +1.20 (856),
rising from +1.60 onward, ahead of both the TE and AOGM turnovers. Use it as the early
warning on any future edge-budget axis.

- **AOGM minimum: +1.20 (1920)**, interior and bracketed (1969 / 1920 / 1948).
- **TE maximum: +2.00 (0.70819)** — but +1.60 is 0.70811, a difference of **0.00008**, so
  TE has a plateau at +1.60-2.00, not a peak. **`k100_sp200` is dismissible**: it buys that
  0.00008 for 48 AOGM and 80 extra draws.
- **`k100_sp90` is SUPERSEDED**, beaten on TE and AOGM by both +1.20 and +1.60.

**ADOPTED for the test transfer: `hzdw3/runs/k100_sp120`** (`drift_constant`
−2.6705038356, `drift_weight` unchanged at 1.6508457424951923). Against `k100_sp90` it is
+0.0065 TE and −49 AOGM for **+20 draws**; against `k100_sp160` it gives up 0.0025 TE to
save 59 draws and 28 AOGM. Chosen on AOGM, which Jennifer preferred for the seeding task,
and it happens to win the draw count among the good arms too.

Still open, and marginal: the k interaction was only measured at shift 0 (k = 0.75 ≈ 1.00
there, 1.50 clearly bad). It has not been retested at the new +1.20 level. One or two arms
would close it, but the slope axis moved TE by ~0.01 against the level axis's ~0.03.

### Test transfer updated

`scratch_configs/tracking/NC281-high-resT/01_test_t10_highz/t10hz_test_sp120.toml`
(the `_sp90` config is deleted) + the same submit script, `uid = t10hz_test_sp120`.
Diffed against `hzdw3/runs/k100_sp120`: no unexpected parameter differences.

## BASELINE ADOPTED: `hzdw3/runs/k100_sp200` (Jennifer, 2026-11-23)

**The tracking baseline for `01_train_t10_highz` — the number all future work on this
dataset is compared against.** This dataset ranks **TE first, then AOGM**, and `k100_sp200`
is the best TE of the 21 arms in `hzdw1`+`hzdw2`+`hzdw3`.

**TE 0.70819 / AOGMu 1996 / TF 0.74871 / purity 0.8766 / Node Recall 0.9582 /
Edge Recall 0.93042 / Detection F1 0.97041.**
Counts: fn_nodes 585, fp_nodes 233, fn_edges 958, fp_edges 220, ns_nodes 0, ws_edges 0.
(CTC-weighted AOGM 7740.0, recorded only because the seeding analysis used it.)

**The full chain:** raw `01_train_t10_highz.zarr` (120, 80, 512, 512) at z = 0.7 µm ->
seg `sweeps/t10hz1/runs/ss0.6_os1.0` (otsu, spot_sigma 0.6, outline_sigma 1.0) ->
flow `hzf_z31` (`[3d] winsize [31, 25, 25]`) -> tracking with the sparse SSVM vector from
`t10ec1/runs/e4_minus0p6` and `drift_weight = 1.6508457424951923`,
`drift_constant = 0.5428652044` (edge-constant shift +2.00 x the summed per-edge cost mean
4.0167 measured on this graph; `area_constant` and `intensity_constant` left at the fitted
−1.6811809528822255).

### What it supersedes

| reference | TE | AOGMu | status |
|---|---|---|---|
| `t10ec1/runs/e4_minus0p6` (SPARSE operating point) | 0.60513 | 2984 | superseded — different movie sampling |
| `hzt1/runs/s060_z21` (first dense result, flow z21) | 0.67666 | 2098 | superseded |
| `hzt2/runs/s060_z31` (flow z31, untuned weights) | 0.67841 | 2077 | superseded |
| **`hzdw3/runs/k100_sp200`** | **0.70819** | **1996** | **BASELINE** |

Against the sparse operating point that framed the campaign: **+0.1031 TE and −33 % AOGM**,
from dense z sampling (+0.0715), the flow z window (+0.0017) and the edge constant (+0.0298).

### Three caveats that travel with this number

1. **The weights are still TRANSFERRED, not fitted here.** Everything except
   `drift_weight`/`drift_constant` comes from the sparse SSVM fit `t10ec1/runs/e4_minus0p6`.
   The dense refit `hzssvm1` lost to the transferred vector on both metrics, so this is the
   best available, but it is **not an SSVM-fitted operating point** and should not be
   described as one.
2. **TE's peak is a plateau, not a point.** `k100_sp160` scores 0.70811 — **0.00008** below
   — with better AOGM (1948 vs 1996) and 80 fewer fn_nodes. Nothing in a future comparison
   should read significance into a gap of that size; treat +1.60 and +2.00 as the same
   operating region and prefer whichever suits the purpose. The solve is deterministic
   here (proved by `hzt2`'s bit-identical repro), so the 0.00008 is exact, not noise —
   it is simply meaningless.
3. **`k100_sp200` carries the HIGHEST fn_nodes of the good arms** (585 against 446 at
   +1.20 and 386 at the control). TE rewards long correct tracks and is relatively
   insensitive to losing isolated detections, so a TE-selected point can be detection-poor.
   Quote Detection F1 (0.97041) or fn_nodes beside it whenever detection matters.

### Still open on this axis (marginal)

The k (slope) interaction was only measured at shift 0, where k = 0.75 ≈ 1.00 and 1.50 was
clearly bad. It has not been retested at +1.20-2.00. One or two arms would close it, but
the slope axis moved TE by ~0.01 against the level axis's ~0.03.

## Test annotation seed BUILT (2026-11-23)

The chain is complete. `01_test_t10_highz` now holds the full dense pipeline and the
annotation seed is on the sparse grid.

| stage | run | cost |
|---|---|---|
| seg | `otsu_ss0.6_os1.0` | 58 GB peak, 1704 s (8 slots, `local`) |
| flow | `hzf_z31` (2D+3D, one job) | 3229 MB peak, 5624 s (`-n 2`, `gpu_a100`) |
| tracking | `t10hz_test_sp120` | 1856 MB peak, **359 s** (8 slots, `local`) |
| downsample | `t10hz_test_sp120/downsampled_z4/` | 63 s, local |

**`-n 2` for flow was right**: 5624 s against the train run's 5616 s at `-n 12`. The 2D
stage is not meaningfully CPU-parallel and the 3D stage is GPU-bound, so 12 slots bought
nothing. Use `-n 2` for any future flow on this movie family.

### The seed

`<D>/tracking/t10hz_test_sp120/downsampled_z4/` — `pred_seg.zarr` (120, 20, 512, 512) at
z = 2.8 µm, `pred_tracks.zarr`, `PROVENANCE.md`. **17 252 nodes, 16 685 edges, 0 dropped**,
65 forced one-voxel seeds (0.38 %, against 0.56 % on train), centroid shift median 1.129 µm
/ max 3.188 µm (the z-quantization floor; the sparse slice pitch is 2.8 µm).

Verified independently of the script's own report:

- topology copied **verbatim** — node and edge sets identical to the source run
- labels and graph nodes in **exact bijection**: 17 252 each, none missing either way
- recomputed centroids reproduce an independent pass over the written store to
  **0.0e+00 µm**, and the z/y/x scalars agree with `centroid` exactly
- output shape, spatial scale and frame count all match `01_test_t10.zarr`, so it
  overlays the sparse raw being annotated

**No GT-proximity check is possible here** — that is the one train check that cannot be
repeated on test (0.9932 → 0.9917 there), and the reason this dataset is being annotated at
all. Every internal consistency check still applies and passed.

**The seed has 17 252 nodes against train's 14 168** (+21.8 %), consistent with the
segmentation's +18 % foreground: the test field is denser, so expect proportionally more
correction work than the train effort figures suggest.

Reminder carried from the tool's docstring: `area`, `intensity`, `cohesion`, `adhesion`,
`flow` and `num_leaves` on the seed graph are copied verbatim and **still describe the
DENSE region**. Only `centroid` (and its z/y/x scalars) was recomputed. Do not quote the
others off this store.

## PER-CHANNEL test annotation seeds — chain set up, SEG+FLOW waiting on Jennifer (2026-11-23)

The merged seed above cannot be corrected into two single-channel annotations, and the
nuclei are labeled in two colors precisely so the annotation can be done one color at a
time. So the whole dense-z chain is re-run once per channel, on two new datasets:

| | `01_test_t10_green_highz` | `01_test_t10_red_highz` |
|---|---|---|
| raw | `data/NC281-high-resT/01_test_t10_green_highz.zarr` | `..._red_highz.zarr` |
| shape | (120, 1, 80, 512, 512) uint16, z = 0.7 µm | same |
| seg | `otsu_ss0.6_os1.0` | same |
| flow | `hzf_z31` (2D+3D, one job) | same |
| tracking | `t10hz_test_sp120` | same |

**Every parameter is the merged test chain copied verbatim** — the three config bodies
diff clean against
`scratch_configs/{segmentation,opticalflow,tracking}/NC281-high-resT/01_test_t10_highz*`
on everything but `raw_path` / `output_dir`. Nothing was selected against these datasets.

**Both raws verified before anything was submitted**: `dense[:, 0, ::4] == sparse[:, 0]`
bit for bit over all 120 frames, on **both** channels, against `01_test_t10_green.zarr`
and `01_test_t10_red.zarr`. So each dense movie's planes 0, 4, 8 ... are exactly the
sparse movie its seed will be annotated on, the same relation that was checked for the
merged pair.

### Two caveats that travel with these two seeds

1. **The weights come from the MERGED train movie.** There is no per-channel dense-z
   train set, and selecting on these datasets is not an option — they are the held-out
   set being annotated. Direction of the transfer error is unknown but bounded by the
   same argument as the merged test transfer.
2. **Merge-history length moves again.** Merge costs are normalized over the stored
   history, so `cohesion_weight = -6.44` means something slightly different on each
   movie. The merged test seg carried 5591 rows against train's 3958 (+41 %); a single
   channel holds fewer nuclei than the merge of both, so each per-channel history should
   be SHORTER than the merged test one and closer to train's. Record the actual row
   counts when the segmentations land — they are the cheapest available check on how far
   this transfer is being stretched.

A third point is worth stating because it cuts the other way: `spot_sigma` trades against
nuclei sharing one fragment, and splitting the colors removes exactly the pairs that
differ in color. Per-channel sparsity should only help the segmentation, so the merged
`ss0.6` is if anything conservative here.

### Handover state

- **Jennifer runs** `scratch_configs/submit_hzsegflow_nc281_hrt_01_test_t10_channels.sh`
  from a login/submit host: 4 jobs, seg (`-n 8`, `local`, 8:00) and flow (`-n 2`,
  `gpu_a100`, 6:00) per channel, each flow gated on its own channel's seg with
  `ended()` — they do not share data, the gate only stops the two stages racing to write
  that dataset's `raw.toml`. Dry-run clean against a stubbed `bsub`.
- **Claude runs** `scratch_configs/run_hztrack_nc281_hrt_01_test_t10_channels.sh` on the
  interactive node (started 16:57, 6 h deadline): it polls for each channel's three input
  runs to exist and be `completed`, then tracks and downsamples that channel, one at a
  time, and is idempotent on re-run. Log
  `logs/nc281_hrt_t10/test_channels_runner.log`.
- **Difference from the merged run:** these two solve in the interactive session rather
  than under `bsub -n 8`. The merged test run matched 8 threads so it would reproduce the
  train arm it inherited; these are new datasets with nothing to reproduce. **Gurobi
  takes its thread count from the HOST, not from the LSF allocation** — both runs
  reported `Thread count was 16 (of 128 available processors)` on a one-slot session, so
  "single core" (as this entry first said) is wrong: 16 threads timeshare the one core
  the slot's affinity grants. Nothing is stolen and both solves finished in under 9 s,
  but the thread count is not 8, not 1, and not under the script's control. Ties can
  break differently, so **these runs are not bit-comparable with an 8-thread re-run** —
  it does not make the solution worse.
- **No eval stage, by design.** Neither dataset has ground truth; generating it is the
  point.

### Results — both per-channel seeds BUILT (2026-11-23 19:19)

The chain ran clean on both channels. Green tracked 18:40–18:46, red 19:13–19:18; each
downsample took under a minute.

| | merged (`01_test_t10_highz`) | green | red |
|---|---|---|---|
| seg wall / peak | 1704 s / 58 GB (8 slots) | 1060 s / 58029 MB | 2914 s / 58022 MB |
| **merge-history rows** | 5591 | **2261** | **1298** |
| flow wall / peak | 5624 s / 3229 MB | 5108 s / 3273 MB | 5099 s / 3246 MB |
| tracking wall | 359 s (8 slots) | 343 s | 310 s |
| Gurobi solve | — | 8.76 s, gap 0.0088 % | 1.88 s, gap 0.0066 % |
| **seed nodes / edges** | 17 252 / 16 685 | **9064 / 8769** | **8438 / 8222** |
| forced 1-voxel seeds | 65 (0.38 %) | 55 (0.61 %) | 4 (0.05 %) |
| centroid shift (µm) | med 1.129 / max 3.188 | med 1.136 / max 3.113 | med 1.119 / max 2.707 |
| nodes dropped | 0 | 0 | 0 |

Resource notes for the next per-channel run: **segmentation peaks at 58 GB on a single
channel, exactly as on the merged movie**, so `-n 8` is required and is not slack — the
peak is set by the whole-movie arrays, not by how many nuclei are in them. Its wall time
is not: green took 1060 s and red 2914 s against the merged movie's 1704 s, so the
channels differ by 2.7x on the same input shape. Flow was 5108 / 5099 s at `-n 2`,
confirming again that the stage does not scale with slots (the merged train run took
5616 s at `-n 12`).

**The two channels add up.** 9064 + 8438 = 17 502 seed nodes against the merged movie's
17 252, a 1.4 % excess — about what splitting the colors should produce, since a nucleus
that the merge fused with a differently colored neighbor becomes two separate objects.
That agreement is the main evidence that the transferred operating point behaved sanely
on movies it was not selected on.

**Each seed verified independently of the script's own report:** topology copied verbatim
(node and edge sets identical to the source run on both channels), labels and graph nodes
in exact bijection (9064 and 8438, none missing either way), and output shape, spatial
scale and frame count matching `01_test_t10_green.zarr` / `01_test_t10_red.zarr`
((120, 20, 512, 512), z = 2.8 µm), so each overlays the sparse raw being annotated. As on
the merged seed, **no GT-proximity check is possible** — that is the one train check that
cannot be repeated here, and the reason these sets are being annotated.

**Correction to the prediction logged above.** Merge-history length was predicted to come
out "shorter than the merged test seg's and probably closer to train's". Shorter: yes,
both. Closer to train (3958 rows): **no.** Green at 2261 is 1.75x off train where the
merged test was 1.41x off, and red at 1298 is **3.05x** off — the largest stretch on this
axis so far, in the opposite direction from the merged test's. So `cohesion_weight`
= −6.44 is normalized over a history roughly a third the length it was fitted on for red.
No GT exists to refit against, so nothing can be done about it here; it is recorded as the
cheapest available measure of how far the transfer is stretched, and red is the arm to
distrust first if either seed looks poor in napari.

**Red is the cleaner seed on every internal measure** — fewer forced seeds by an order of
magnitude (4 against 55), smaller centroid shifts, and a merge history under half green's,
all consistent with the red channel simply being sparser. Expect the green correction pass
to be the heavier one.

### Seeds to annotate

```
<D>/tracking/t10hz_test_sp120/downsampled_z4/     for <D> in
  experiments/NC281-high-resT/01_test_t10_green_highz
  experiments/NC281-high-resT/01_test_t10_red_highz
```
Each holds `pred_seg.zarr` (120, 20, 512, 512) at z = 2.8 µm, `pred_tracks.zarr` and
`PROVENANCE.md`. Carried from the tool's docstring: `area`, `intensity`, `cohesion`,
`adhesion`, `flow` and `num_leaves` are copied verbatim and **still describe the DENSE
region**; only `centroid` (and its z/y/x scalars) was recomputed. Do not quote the others
off these stores.

**The worktree was edited between the flow and the tracking, and it does not affect these
runs.** `scripts/04_tracking/run_tracking.py`, `solve_many_weights.py` and
`tests/test_graph_cache.py` were modified at 17:21–17:22, after the segmentations and
flows had started (16:57) but before either tracking run (18:40, 19:13) — so the two
tracking solves imported a `run_tracking.py` that differs from the one behind the merged
test run. Checked rather than assumed: the diff does two things, and both are inert here.
It adds the raw movie's path and axes to `input_fingerprint`, which only ever feeds the
**graph-cache key**, and both configs set `graph_cache = false`. And it lifts the existing
seg-vs-raw axes check into `check_seg_axes_match_raw` so it also runs before a cache hit;
the check itself is unchanged (`seg_group` is the constant `"fragments"`). Nothing in
graph construction, cost computation or the solve was touched. Worth knowing the cluster
worktree is live while jobs read it.

## TEST ANNOTATION COMPLETE — `01_test_t10` GT finalized (2026-12-03)

The held-out annotation is finished. `01_test_t10/gt/manual/` is the ground truth: a hand
annotation with no other copy, covered by the no-delete rule in `CLAUDE.md`.

### Timeline

| | finished | intermediate saves retained |
|---|---|---|
| green (`01_test_t10_green/gt/manual`) | 11-30 14:19 | `correct_tracks_{123,2848,3506,4520,6409}.zarr` (11-24 to 11-25) |
| red (`01_test_t10_red/gt/manual`) | 12-02 13:27 | `correct_tracks_{3001,5050,8034}.zarr` (11-30 to 12-01) |
| combined + curated (`01_test_t10/gt/manual`) | 12-03 13:57 | `uncurated/` holds the pre-curation combine |

**Do not delete any of those numbered stores** — they are `correct_tracks.zarr` files and
the rule covers them.

### Correction against the seeds

| | seed nodes / edges | final GT nodes / edges | net |
|---|---|---|---|
| green | 9064 / 8769 | 8997 / 8814 | **-67 nodes** (-0.7 %), +45 edges |
| red | 8438 / 8222 | 8699 / 8544 | **+261 nodes** (+3.1 %), +322 edges |

Red was predicted to be the cleaner seed and green the heavier correction pass (4 forced
one-voxel seeds against 55, a merge history under half green's). **Elapsed time followed
that prediction and the node counts did not**: green spanned 11-24 to 11-30 with 5
intermediate saves, red 11-30 to 12-02 with 3, while green ended 67 nodes *below* its seed
and red 261 *above*, so red took the most additions. Neither elapsed time nor net node
count is a measurement of effort; they are recorded because they are the only evidence
available on how a seed's internal measures map to correction work, and they disagree.

### The combine (`uncurated/combine_summary.json`)

Intensity fit green 1.00036 / red 0.22282, offset -177.86, residual std 0.787 (backgrounds
798 / 799). **Every annotated node mapped at its own centroid** — `center` 8997 / 8699,
`miss` 0, `neighborhood` 0 — with 3 green and 1 red labels whose id differed from the
label. 4 red nodes had no mask in the combined volume (t 70, 71, 79, 91).

`nodes_out` 17 696 = 8997 + 8699 and `edges_out` 17 358 = 8814 + 8544 **exactly**, so the
combine added and dropped nothing.

Contested voxels 30 997 over 2806 collision nodes, 1180 context nodes, **165 review pairs,
all 165 marked done** in `collisions/collision_review_done.csv`. Reasons: 136 plain
`large overlap`, 21 recording how much of one channel's mask was kept (16-50 %, one of
which also split red), 4 outright splits (3 green, 1 red), and 4 where red lost its whole
mask.

### The curation pass (`FINALIZED_FROM.json`)

10 nodes deleted, 5 of them redrawn as new ids 17697-17701, each inheriting `channel` and
`source_node_id` from the node it replaces. Positions are mask world centroids and the
finalize moved none of them (max change **8.5e-14 um**).

**The arithmetic reconciles exactly, checked independently of the script's own report:**
17 696 - 10 + 5 = **17 691** nodes and 17 358 - 5 = **17 353** edges, matching the written
store. By channel, green 3 deleted / 3 redrawn -> net 0 -> 8997 and red 7 deleted / 2
redrawn -> net -5 -> 8694; the store's `channel` prop reads 8997 / 8694.

### The GT, against train

| | `01_train_t10` | `01_test_t10` |
|---|---|---|
| nodes / edges | 13 996 / 13 769 | **17 691 / 17 353** (+26.4 %) |
| frames | 120 (0-119) | 120 (0-119) |
| tracks | 227 | **338** (+48.9 %) |
| nodes / frame | 116.6 | **147.4** |
| nodes / track | 61.7 | **52.3** |
| divisions / merges | 0 / 0 | **0 / 0** |
| channel split | green 7232 / red 6764 | green 8997 / red 8694 |

**Zero divisions**, as on train — Division F1 stays undefined on this dataset and
`divisions = false` remains right.

**The test field is denser AND its tracks are shorter**, which the seed already implied
from +18 % foreground and +21.8 % seed nodes. TE is an edge-duration fraction, so a lower
test TE is partly the dataset and not the transfer; any train-vs-test sentence has to say
so.

### What has NOT been done

Nothing has been evaluated. No eval config exists for any test dataset and no
`evaluation/` directory exists under `01_test_t10_highz`, `01_test_t10_green_highz` or
`01_test_t10_red_highz`. The three items under "Before the first test number" in the
HANDOFF block are open, and **the operating point that was RUN on test (`sp120`) is not
the one ADOPTED on train (`sp200`)**.
