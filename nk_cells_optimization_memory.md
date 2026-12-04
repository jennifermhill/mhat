# primary_nk_cells — Optimization Working Memory

Read + update this each batch. Companion to the append-only `nk_cells_optimization_log.md`.

## ⚠ Ground truth was corrected 2026-07-30
`experiments/primary_nk_cells/01_cells/gt/manual/correct_tracks.zarr` is now **1070 nodes /
1029 edges** (was 1011 / 976; old version kept as `correct_tracks_old.zarr`). It is stored as
a nested `tracks/` geff group — `evaluate_tracking.geff_group_path()` handles either layout.
All 22 runs were re-scored against it (Phase 5). **Any TE/TF number below 0.5 in this file or
in Phase 0–4 of the log is an old-GT number and is not comparable to a current one.**

## Objective
Optimize `primary_nk_cells / 01_cells` tracking. GT is still **sparse** (1070 annotated nodes
vs ~21k predicted objects), so precision / purity / F1 stay untrustworthy.
**Primary: TE and TF. Co-primary: Edge Recall** (promoted 2026-07-30 — it is the bottleneck,
0.867 against Node Recall 0.966 at the best run). Node Recall and FN edges are diagnostics.

## Current best (as of Phase 6 Stage 2, 2026-07-30)
- **`nkgraph_size120`** — TE **0.6744**, TF 0.6750, NodeR 0.9654, EdgeR 0.8707, FN_edg 133.
  = base params with `size_threshold = 120`, `max_children = 5`. Best TE in the campaign.
  `configs/evaluation/ultrack_vs_mhat_nk_cells.toml` now points here (2026-07-31).
- (2nd) `2026-07-27_14-10-54` = `size80`+`max_children=5` — TE 0.6706, EdgeR 0.8669.
- Best **Edge Recall** in the campaign is `nkgrid_s120m16` (0.8776, FN_edg 126) at TE 0.6638 —
  the TE-vs-recall trade-off. TE was taken as the deciding metric.
- Ultrack baseline: TE 0.6064, EdgeR 0.8183. MHAT is ahead on both.

## Base config (all Phase 6+ sweeps)
seg `2026-06-25_17-40-15`, flow `2026-06-25_17-53-34`, `use_lk=false`,
`drift_distance=[0,3,6]`, drift 100/−1500, area 1500/−1500, intensity 25/−1000,
cohesion **0/0**, adhesion −1500/1500, appear/disappear 50, curvature **0/0**,
`merges=false`, `divisions=false`, `min/max_merge_cost` 0/1,
`size_threshold=80`, `max_edge_distance=40`, `max_children=5`.

**Do not switch segmentation.** The newer seg `2026-07-27_11-38-06` + flow `2026-07-16_15-56-39`
scores 0.6132 vs 0.6608 for the otherwise-identical `size80` — a 0.048 TE loss (NodeR 0.873 vs
0.959). Held fixed by user decision.

## Cost contribution, corrected GT (Phase 5)
Ablation from `full` (0.6521): **drift (−0.1069) ≈ area (−0.1050) > adhesion (−0.0700) >
appear/disappear (−0.0214) > intensity (−0.0136) ≫ cohesion (+0.0010, inert)**.
Addition onto `drift_only` (0.4626): area (+0.1069) > intensity (+0.0447) > cohesion (0.0000)
> **adhesion (−0.0486, hurts alone)**.

### Changed vs the old GT — do not trust the Phase 2 conclusions
- **adhesion is NOT the most helpful cost.** It fell from 1st to 3rd. drift and area now lead
  and are effectively tied.
- **`add_adhesion` flipped sign**: +0.0338 → −0.0486. It is now the worst config in the study
  (TE 0.4140, NodeR 0.745). Adhesion only pays off in combination with the other costs.
- **appear/disappear now outranks intensity** (−0.0214 vs −0.0136); it was the reverse.
- **`size_threshold` optimum moved UP, not down**: 160 > 80 > 40 ≈ 20. The extra 59 GT nodes
  made *more* aggressive small-fragment filtering better. 160 is at the top of the tested
  range → **not bracketed above**, extend to 200/240/320.

### Unchanged by the correction
- **cohesion is inert.** Ablation +0.0010, addition exactly 0.0000, `add_cohesion` byte-identical
  to `drift_only`. Attribute std is 0.031 — a graph property, GT-independent. Keep at 0/0.
- **`max_edge_distance` saturated at 40** — 50/60/80 still byte-identical. Never widen.
  Narrowing (20/25/30) is still untested.
- **`drift_only` is weak**; the multi-cost combination is essential. `full` is near-optimal
  among cost *sets* — only the inert `no_cohesion` beats it.

## Stale numbers — re-measure before using
The attribute-stats table recorded 2026-07-09 was taken on `full` (`size_threshold=20`,
`max_children=3`) and does **not** describe the current base. It also disagrees with the
corrected GT: it lists `drift_dist` mean 10.750 / std 7.873, while the corrected-GT diagnostics
report mean raw GT displacement **6.47** (std 6.35, median 4.46). **Re-run `--stats-only` on the
current base before setting any drift range.**

Two calibration facts worth keeping from that table:
- Rule: a cost influences the ILP only when its cost std is ~400–2000; `target_weight ≈
  target_cost_std / attribute_std`. Keep edge-cost means negative so links get selected.
- **Edge costs follow `|w| × attr_std` exactly; node costs do NOT.** adhesion's tabulated cost
  std (1838) is 2.5× `1500 × 0.485` because node selection is leaves-scaled. Sweep adhesion
  multiplicatively around its current value, not from the std rule.

## Tooling (built 2026-07-30)
- `scripts/05_evaluation/launch_evals.py` — eval-only LSF launcher for already-tracked runs
  (spec TOML with `reeval_id` / `uids` or `all_runs`). Writes a `launch_sweep`-compatible
  manifest. **Overwrites `track_metrics.json` in place** — old numbers survive only in the log.
- `scripts/05_evaluation/collect_sweep.py --metric-set overlap` now reports
  **TE, TF, EdgeR, NodeR, FN_e, Purity** (columns carry their own JSON group). CTC output
  unchanged.
- Sweeping `size_threshold` / `max_edge_distance` / `max_children` needs
  `launch_sweep.py --allow-protected`.

## Plan — Phase 6 complete (2026-07-31)
- ~~**Stage 0** — graph construction (`nkgraph`)~~ **done**. `size_threshold` and
  `max_edge_distance` bracketed; `max_edge_distance = 40` closed (saturated).
- ~~**Stage 0b** — `max_children` at the Stage-1 base (`nkmc`)~~ **done**.
- ~~**Stage 1** — cost weights and constants (`nkp3A`)~~ **done, and exhausted**: the base is
  the interior optimum on every cost axis, so there is nothing left to extend. The three edge
  constants behave as one axis.
- ~~**Stage 2** — `size_threshold` x `max_children` grid at base costs (`nkgrid`)~~ **done**.
  Winner (120, 5). `size_threshold = 0` falsified under matched costs.
- ~~Update `configs/evaluation/ultrack_vs_mhat_nk_cells.toml` to the new best~~ **done
  2026-07-31** (`tracking_uid = "nkgraph_size120"`).
- ~~**Remaining, on Windows only**: regenerate `ultrack_vs_mhat_nk_cells.png`~~ **done
  2026-08-04** with `scripts/07_plotting/competitor_vs_mhat.py` (renamed from
  `trackmate_vs_mhat_figure.py`). The config's `output_png` / `eval_base_dir` are
  `Y:` paths — do not render on the cluster.

### Where the campaign landed
Total gain over the Phase 5 starting point is **+0.0038 TE / +0.0038 EdgeR**; the whole Stage-2
grid spans 0.021 TE. The pre-existing operating point was already near-optimal, and the main
value of Phase 6 is the negative results (costs locally optimal, `max_edge_distance` closed,
keeping all candidates does not pay). Further coordinate-wise tuning is not worth running —
the remaining levers are segmentation and GT quality, not ILP parameters.

## Phase 7 — pipeline regeneration (opened 2026-12-03) — NOT YET RUN
Full detail in the log. Short version: the July operating point cannot be re-run as is.
The seg is old waterz convention (`5d94e3b`), the flow store is legacy x-first (no
`.zattrs` at all), `z_flow_conf_threshold` is a retired key whose values do not carry
over to `z_flow_min_confidence`, and `26b5b27` shrank `num_leaves` by dropping
sub-threshold leaves — which rescales adhesion, the only active node cost at
`size_threshold = 120`.

**DONE 2026-12-03.** Seg `mean_ss3.0_os1.0_wzfix` + flow `regen1`, sweep `nkregen1`
(10/10 DONE). **New operating point: `tracking/sweeps/nkregen1/runs/base`, TE 0.6511 /
TF 0.6546 / NodeR 0.9654 / EdgeR 0.8678 / FN_e 136**, against July's 0.6744 / 0.6750 /
0.9654 / 0.8707 / 133. Full accounting in the log; the short version is that the whole
0.0233 TE gap is 3 GT edges out of 1029 and 84 extra FP nodes, which is at or below this
dataset's TE resolution (the entire Phase 6 grid spanned 0.021).

- **Adhesion is closed — do not re-sweep it.** 1x is the interior optimum; 2x/4x collapse
  (TE 0.52 / 0.48). `26b5b27` did not bite because 22568 of 34131 fragments already clear
  `size_threshold = 120`, so `num_leaves` barely changed.
- **Node Recall is bit-stable at 0.9654** because the fragments are bit-identical. Only
  linking and track assignment can move on this dataset without a new segmentation.
- **`gt_drift.py` sampled the flow on the GT's DECLARED scale — FIXED 2026-12-03**
  (`_flow_grid_scale`, regression test `tests/test_gt_drift_scale.py`; experiments-only
  file). It now uses the flow grid's own scale, and a GT that declares honestly is
  unaffected. **The 108 `primary_nk_cells` reports written before that date still have
  wrong flow rows and were not regenerated** — their `none` rows are fine; treat the flow
  rows as void. Repo-wide audit: only 3 datasets have any GT/raw scale mismatch, and
  `NC281-high-resT/01_train_t10_highz` (GT z 2.8 vs raw z **0.7**, a factor of 4, nothing
  clipped) has **no drift reports at all**, so nothing there is wrong on disk.
- **Correctly measured, the flow is modest but real** — per-object |flow| 1.120 um, residual
  6.467 -> 6.115, right direction on 75.7 % of GT edges, +7.8 % of the mean displacement.
  It helps most at 4.5-9.3 um of true motion (-0.699) and barely at all in the fastest
  quartile, where cells move 15.6 um and the flow never exceeds ~2.1 (saturation).
- **Open lead: the tracker's per-object averaging halves the flow.** Point sampling gives
  2.426 um and a 2.757 um median residual against the per-object mean's 1.120 / 3.690, so
  predicted objects are averaging in low-flow area — a `nodes_from_segmentation` question.
- Ablation/addition sweeps still on the July runs; with the gap this small, re-running
  them is a judgement call, not a necessity.

- **`seg_method = "voronoi_mean"` is now `"mean"`** (`c12f66e`) and the rename is
  behaviorally neutral — `threshold_mean` is scale-equivariant, `local_maxima` is
  monotone-invariant, so `8d05085`'s `preserve_range` cannot move mask or seeds.
- **`frame_averaging = 1` is a no-op**, so `1faca04` (padded-zero-frame masking) never
  applied to this dataset.
- **3D flow runs on the GPU and falls back to CPU silently.** `farneback_3d` does
  `device = 'cuda' if torch.cuda.is_available() else 'cpu'`; flow runs record no device,
  unlike seg's `gpu_queue`. Always submit flow to `-q gpu_a100 -gpu num=1`. The NK seg is
  a threshold method and needs no GPU (its `cellpose_params` block was always dead).
- **Eval needs `allow_gt_scale_mismatch = true`** and `point_threshold` (not the old
  `match_threshold`).
