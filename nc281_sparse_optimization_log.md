# NC281-sparse-label Tracking Optimization Log

## Setup

**Dataset**: NC281-sparse-label/01_nuclei_denoised. The dataset name is misleading — the **GT is densely annotated** ("sparse-label" refers to the raw-data labeling, not the GT). Because GT is dense, **precision and purity are reliable here** and tracked as primary metrics (unlike NC281-Fl2mSiH2B where sparse GT makes precision/purity unreliable).

**Eval**: matcher=point, metrics=[basic, track_overlap], match_threshold=10
**Pipeline**: cluster-only (mhat2 env, gurobi module). Submitted via `launch_batch.py` / `launch_curvature_batch.py` + `submit_evals.py` with `ended()` deps.

**Per-run log entry includes Purity** as a primary metric (not just a diagnostic) — a config that boosts NodeR by inflating FPs is not an improvement here.

**Baseline (2026-04-28)**: TE=0.769, TF=0.779, NodeR=0.932, EdgeR=0.880 (purity not measured at baseline; tracked from B1R1 onward)

---

## Batch 1 (2026-04-28)

5 parallel cluster runs sweeping different parameters. Used original `launch_batch.py` (no `python -u`); all 5 trackings exited 120 *after* writing valid outputs (recovered via `ended()` dependency switch).

### B1R1: size_threshold=0
exp_uid: 2026-04-28_09-45-06_R1
Hypothesis: "size_threshold=0 (from 20) recovers small-object FNs"
TE: 0.794, TF_mean: 0.804, Node_Recall: 0.959, Edge_Recall: 0.905, Purity: 0.874
Verdict: supported — best recall (NodeR +0.027, EdgeR +0.025) but slight purity drop (~0.94 → 0.874)

### B1R2: seg_result=2026-04-27_17-00-54
exp_uid: 2026-04-28_09-45-06_R2
Hypothesis: "Newer seg with more detections gives ILP more candidates"
TE: 0.786, TF_mean: 0.797, Node_Recall: 0.969, Edge_Recall: 0.906, Purity: 0.756
Verdict: partially supported — best Node Recall but big purity drop (0.756) signals many extra detections are FPs

### B1R3: cohesion_constant=0
exp_uid: 2026-04-28_09-45-06_R3
Hypothesis: "cohesion_constant=0 (from 450) shifts node cost mean ~-490 → strong global node encouragement"
TE: 0.775, TF_mean: 0.780, Node_Recall: 0.933, Edge_Recall: 0.877, Purity: 0.905
Verdict: falsified — essentially baseline metrics; cohesion_constant inactive at this operating point

### B1R4: appear_constant=0, disappear_constant=0
exp_uid: 2026-04-28_09-45-06_R4
Hypothesis: "appear/disappear=0 (from 50) cheaper track endpoints"
TE: 0.773, TF_mean: 0.778, Node_Recall: 0.934, Edge_Recall: 0.877, Purity: 0.905
Verdict: falsified — same regime as R3; appear/disappear inactive

### B1R5: drift_weight=100
exp_uid: 2026-04-28_09-45-06_R5
Hypothesis: "drift_weight=100 (from 25) brings drift cost_std to ~824 → edge discrimination"
TE: 0.797, TF_mean: 0.804, Node_Recall: 0.932, Edge_Recall: 0.884, Purity: 0.941
Verdict: supported — best TE+TF+purity combination overall

### Conclusion

Two real wins (R1, R5). **R5 is the cleanest single-parameter improvement** (+0.028 TE, preserves purity). R1's recall gains are real but cost some purity. R3 and R4 confirmed cohesion_constant and appear/disappear are inactive.

**Next batch direction**: combine B1R1 + B1R5 (size_threshold=0 + drift_weight=100) to test whether recall and purity gains stack.

---

## Batch 2 (2026-04-29)

5 parallel cluster runs. All built on B1R5 base (drift_weight=100). Three completed cleanly; one timed out at 16h walltime; one finished but added a harmful edge cost.

### B2R1: size_threshold=0 + drift_weight=100
exp_uid: 2026-04-29_11-36-23_R1
Hypothesis: "Stack B1R1 + B1R5 — size_threshold=0 recall gain combines with drift_weight=100 purity preservation"
TE: 0.827, TF_mean: 0.838, Node_Recall: 0.959, Edge_Recall: 0.914, Purity: 0.923
Verdict: supported — **NEW BEST overall** (+0.030 TE, +0.034 TF over B1R5; only -0.018 purity)

### B2R2: drift_weight=150
exp_uid: 2026-04-29_11-36-23_R2
Hypothesis: "Push drift past 100 (cost_std≈1236); does TE keep climbing or saturate?"
Result: TIMEOUT at 16h walltime (LSF exit 140). No `pred_tracks.zarr` written.
Verdict: inconclusive — ILP solve time grows with drift_weight; need >16h walltime to test, or accept saturation

### B2R3: size_threshold=10 + drift_weight=100
exp_uid: 2026-04-29_11-36-23_R3
Hypothesis: "Middle-ground threshold preserves recall without B1R1's purity hit"
TE: 0.814, TF_mean: 0.827, Node_Recall: 0.951, Edge_Recall: 0.905, Purity: 0.934
Verdict: supported but dominated by R1 — better purity than R1 (0.934 vs 0.923) but lower TE/TF (0.814 vs 0.827)

### B2R4: drift_weight=100 + area_weight=2500, area_constant=-1500
exp_uid: 2026-04-29_11-36-23_R4
Hypothesis: "First test of area edge cost (untested attr, std/mean=0.94, target cost_std≈900)"
TE: 0.779, TF_mean: 0.787, Node_Recall: 0.931, Edge_Recall: 0.876, Purity: 0.920
Verdict: falsified — adding area cost is harmful (-0.018 TE vs B1R5). Matches NC281-Fl2m NC1-R2 result.

### B2R5: drift_weight=100 + intensity_weight=12, intensity_constant=-800
exp_uid: 2026-04-29_11-36-23_R5
Hypothesis: "First test of intensity edge cost (untested, best spread of any attribute, std/mean=1.24)"
TE: 0.789, TF_mean: 0.801, Node_Recall: 0.932, Edge_Recall: 0.883, Purity: 0.935
Verdict: falsified — neutral-to-slightly-harmful (-0.008 TE vs B1R5). Matches NC281-Fl2m NC1-R3 result.

### Conclusion

**B2R1 is the new best**: stacking confirmed — size_threshold=0 + drift_weight=100 lifts TE 0.797 → 0.827 (+0.030) and TF 0.804 → 0.838 (+0.034) with only a small purity dip. Area and intensity edge costs were both harmful, mirroring NC281-Fl2m results from NC1. Drift past 100 timed out — open question whether saturation or just longer ILP solve.

**Open follow-on**:
- Retry B2R2 (drift_weight=150) with longer walltime (24h+), or accept drift_weight=100 as saturating
- B2R1's seg config + add curvature (only untested edge attribute on this dataset)
- size_threshold below 0 not possible; consider per-fragment filtering by another attribute

## waterz-convention check on 02_nuclei_denoised_train (2026-09-17, cluster, direct on node)

Does the waterz channel-order + one-voxel-shift fix (CLAUDE.md "2D Support > Known hazards" item 1;
MDA231 refit 2026-09-15) change NC281-sparse-label? Arms built from the train seg `2026-07-02_10-32-29`
exactly as for MDA231 (`configs/experiments/waterz_shift_nc281/` in the data tree; control merge
history byte-identical to the reference; shift arm 192/196 merge pairs shared, Spearman 0.71, cost
shift -0.030, final components identical 20/20). Current-best `s0_dw100_cw500` params unchanged.

### WSN-R0-ctrl: control arm `otsu0702_chanorder_xzy`, params = s0_dw100_cw500
exp_uid: wsn_ctrl_R0
Hypothesis: "Cluster stack (mhat-cluster, Gurobi 13.0.3) reproduces the published Windows result"
TE: 0.8093, TF_mean: 0.8319, Node_Recall: 0.9534, Edge_Recall: 0.9035, Purity: 0.9137
Verdict: supported — identical to s0_dw100_cw500 in every metric and count (fp 73, fn 128, fn_edges 249)

### WSN-R0-shift: fixed arm `otsu0702_chanorder_zyx_shift`, params = s0_dw100_cw500
exp_uid: wsn_shift_R0
Hypothesis: "As on MDA231, the fix moves cohesion/adhesion scores and shifts the metrics under untuned weights"
TE: 0.8093, TF_mean: 0.8319, Node_Recall: 0.9530, Edge_Recall: 0.9031, Purity: 0.9133
Verdict: falsified — one node and one edge differ (fn 129, fn_edges 250); TE/TF unchanged, sel 0.8615 -> 0.8613.
Cohesion/adhesion are near-inert here (cost std ~30-50 vs drift ~800), and the fix touches only those
two attributes, so there is nothing for a refit to recover. Not worth a refit unless cohesion/adhesion
are first made active.

### WSN1: paired cohesion/adhesion/drift due-diligence sweep on both waterz arms (2026-09-17, 30 runs, direct on node)
exp_uids: wsn1_<cond>_<ctrl|shift> (sweep dir `configs/experiments/waterz_shift_nc281/sweep1/` in the data tree, results_with_baseline.csv)
Hypothesis: "If the fixed cohesion/adhesion scores carry signal, some stronger node weight will separate the fixed arm from the control"
Grid: cohesion_w −2000/−5000/−10000/+2000, adhesion_w −250/−500/−750/−1000/−2000/−4000 (constants hold the cost mean fixed), drift_w 50/200/300 at c −2000, drift_c −1000/−4000 at w 100.
Best fixed arm: adh_m500_shift TE 0.8109, TF 0.8332, Purity 0.9124, sel 0.8616 (vs control baseline 0.8093 / 0.8319 / 0.9137 / 0.8615); adh −250 = baseline, adh −750 worse on both arms.
Negative cohesion saturates at −2000 (identical solutions through −10000, sel −0.0008); adhesion monotonically harmful past −500; drift bracketed at 100/−2000.
Verdict: falsified — the fixed arm never separates from the control by more than one node/one edge except in conditions that damage both arms. Current best stays s0_dw100_cw500; no refit warranted on this dataset.

## waterz fix: regenerated 02_train / 02_test segs (2026-09-18, cluster, sweep watcher)

The fix is in code since `5d94e3b` / merge `469dee3` (see `tracking_optimization_log.md`, "waterz fix: regenerated
baseline", for the convention and the regeneration recipe). `2026-07-02_10-32-29_wzfix` (train) and
`2026-07-08_14-40-36_wzfix` (test) were built by the shipped `create_seg_hypotheses.py` from the reference otsu
fragments; the train seg is byte-identical (merge history and segmentation) to the hand-built arm
`otsu0702_chanorder_zyx_shift`, the test seg has no arm to compare against. Folded in from
`waterz_shift_nc281/NOTES.md` (deleted with the arms): both arms give 2896 nodes / 7981 edges, 2886 matching by
(time, centroid), the 10 unmatched being intermediate merge-level hypotheses whose composition depends on merge
order; only cohesion/adhesion move (cohesion 0.978/0.095 → 0.985/0.068, adhesion 0.909/0.242 → 0.896/0.270; 93 %
of nodes have cohesion == 1 and 87 % adhesion == 1 on both arms), so at cost stds of ~30-50 vs drift ~800 the fix
was expected to be, and is, a no-op to within one node and one edge. ILP objective ctrl −4,645,218.6 vs shift
−4,642,147.3 (the cohesion/adhesion cost sum moving, not a different solution). The wsn1 due-diligence sweep
(30 paired runs) is recorded in the WSN1 entry above; its best fixed-arm point (adh −500, sel 0.8616) is a tie
with the control baseline (0.8615), so `s0_dw100_cw500` stays.

Runs: worktree `469dee3`, env `mhat-cluster`, Gurobi 13.0.3, `sweep_request.py` sweep id `wzfix`, specs
`scratch_configs/sweeps/wzfix_nc281_{train,test}.toml`, LSF 154371039-42, graph-cache misses.

### WZ-R1: 02_nuclei_denoised_train, s0_dw100_cw500 params on `2026-07-02_10-32-29_wzfix`
exp_uid: wzfix_s0
Hypothesis: "Byte-identical seg ⇒ reproduces wsn_shift_R0 exactly"
TE: 0.8093, TF_mean: 0.8319, Node_Recall: 0.9530, Edge_Recall: 0.9031, Purity: 0.9133
Verdict: supported — identical (fp 73, fn 129, fp_edges 126, fn_edges 250). Citable post-fix train result.

### WZ-R2: 02_nuclei_denoised_test, same params, `2026-07-08_14-40-36_wzfix`, run once
exp_uid: wzfix_test_full
Hypothesis: "Within ~0.001 of the old-convention test_full (TE 0.8290 / Purity 0.8861 / TF 0.8265)"
TE: 0.8282, TF_mean: 0.8259, Node_Recall: 0.9622, Edge_Recall: 0.9129, Purity: 0.8849
Verdict: supported — fp 132 (same), fn 100 → 99, fp_edges 183 → 185, fn_edges 211 → 212; the same one-node/one-edge
ripple as on train. Citable post-fix held-out result.

## Z-flow confidence gate, corrected direction (2026-10-29, cluster, sweep watcher)

Audit item FLOW-2 (`code_audit_2026-10-27.md`), plan `z_conf_sweep_plan.md`. opticalflow3D's
`confidence` is a residual (`|h|^2 - v.G h`): smaller `|confidence|` = more confident. MHAT stored
it raw and the old gate kept voxels with `abs(conf) > z_flow_conf_threshold`, so it kept the LEAST
confident voxels and dropped the best. `confidence_score()` (merged into `experiments` at `fcd6d32`
/ `7a517eb`) now ranks `|confidence|` within one timepoint — among fragment voxels by default — and
returns a score in [0, 1] with high = more confident; the gate is `score >= z_flow_min_confidence`.
`z_flow_conf_threshold` raises. The flow store is unchanged, so nothing was regenerated: these arms
differ from the wzff runs only in tracking.

Base = wzff's `full_dw100_cw500` (drift 100 / −2000, cohesion −500 / 450, adhesion −100 / 50,
appear = disappear 50, `size_threshold` 0, seg `2026-07-02_10-32-29_wzfix`, flow `favgfix`), one
knob varied. Sweep id `zconf`, spec `scratch_configs/sweeps/zconf_nc281_train.toml`, LSF
155131186-95, `z_flow_min_pass_pixels = 10` throughout except the control. TRAIN only; test not run.
`none` spells "no gate" as `z_flow_min_confidence = 0.0` with `z_flow_min_pass_pixels = 1`, which is
exactly the ungated path (score is in [0, 1] so `>= 0.0` is all-True, the masked mean is
bit-identical to the unmasked one, and a node region always holds >= 1 voxel); it is written that way
only because the watcher's deployed `launch_sweep.py` snapshot predates the merge and rejects the new
key as an unknown override. Its reliability line reads `0/2896`, confirming it is ungated.

| label | z_flow_min_confidence | nodes flagged unreliable | TE | TF_mean | Purity | AOGM | fn_edges |
|---|---|---|---|---|---|---|---|
| `none` | no gate | 0/2896 (0.0%) | **0.8101** | **0.8326** | **0.9116** | **1804.0** | 250 |
| `c010` | 0.1 | 208/2896 (7.2%) | 0.8062 | 0.8293 | 0.9112 | 1807.5 | 253 |
| `c025` | 0.25 | 208/2896 (7.2%) | 0.8062 | 0.8293 | 0.9112 | 1807.5 | 253 |
| `c050` | 0.5 | 232/2896 (8.0%) | 0.8062 | 0.8293 | 0.9112 | 1807.5 | 253 |
| `c065` | 0.65 | 328/2896 (11.3%) | 0.8004 | 0.8245 | 0.9047 | 1825.0 | 256 |

Node_Recall 0.9530 for every arm except c065 (0.9527); Edge_Recall 0.9031 / 0.9019 / 0.9019 / 0.9019
/ 0.9008; Detection F1 flat at 0.9629 (0.9627 for c065) — the gate touches only `drift_dist`, so it
moves linking and not detection. No GT divisions, so Division F1 is NaN.

### ZC-R1..R5: `z_flow_min_confidence` in {none, 0.1, 0.25, 0.5, 0.65}
exp_uids: `sweeps/zconf/runs/{none,c010,c025,c050,c065}`
Hypothesis: "With the gate finally pointing the right way, keeping only the better-converged voxels
improves the axial drift estimate, so some threshold beats the ungated control"
Verdict: **falsified** — sel = mean(TE, Purity) is 0.8609 (`none`) > 0.8587 (c010 = c025 = c050) >
0.8525 (c065). Gating is monotonically harmful and AOGM agrees (1804.0 < 1807.5 < 1825.0). Per the
plan's stopping rule, no further thresholds were tried and the optional round 2
(`z_flow_min_pass_pixels`, `z_flow_conf_within_fragments`) was not run.

Three things make this a clean negative rather than a null result:

1. **c010, c025 and c050 produce literally identical solutions** — same node set, same edge set —
   even though they flag 208, 208 and 232 nodes unreliable. Over 0.1–0.5 the gate changes which
   voxels are averaged but never changes the answer.
2. **c010 is bit-identical to the old reversed-gate run** `sweeps/wzff/runs/full_dw100_cw500`
   (`z_flow_conf_threshold = 1e-7`): 0 node diff, 0 edge diff. Keeping the least confident voxels
   and keeping the most confident ones select the same tracks, so **the FLOW-2 bug never affected any
   NC281-sparse number**. That closes the audit item for this dataset.
3. The gate is far less aggressive at the node level than at the voxel level (0.65 drops 64% of
   fragment voxels but flags only 11% of nodes), because a node loses its axial flow only when fewer
   than `z_flow_min_pass_pixels` of its voxels pass, and nodes are large.

So the residual is not informative about axial flow on this data: it correlates with local gradient
energy (Spearman 0.55 among nonzero residuals, per the plan's frame 0/10 measurements), i.e. it
partly tracks signal strength rather than uncertainty, and throwing away the "worst" voxels throws
away real signal. `none` is the setting to carry forward.

Note for the archive: `none` at TE 0.8101 / Purity 0.9116 / TF 0.8326 is slightly *better* than the
recorded train operating point (`wzff/runs/full_dw100_cw500`, 0.8062 / 0.9112 / 0.8293), because that
run carried the reversed gate. Its config cannot be rerun as written (`z_flow_conf_threshold` raises),
so if the no-gate point is adopted the held-out test number needs re-establishing from a runnable
config; `sweeps/wzff/runs/test_full` (0.8196 / 0.8795 / 0.8350) was produced with the old gate.

---

## Solver addition / ablation on `01_nuclei_denoised` (complete 2026-05-03)

> **Migrated from the agent memory store 2026-11-18.** This is the **earlier, 01_nuclei_denoised**
> solver experiment on the now-deleted `seg_ablation` branch, scored in TE / TF / Purity.
> It is NOT the `02_nuclei_denoised` train/test campaign in
> `nc281_sparse_traintest_ablation_results.md`, which is later, uses
> `sel = mean(TE, Purity)`, and is the one the figures are cut from. Both reach the same
> conclusion about drift; this one is kept because it is where that conclusion was first
> measured and because its curvature result is not reproduced in the later campaign.
> Paths in the original notes are pre-layout-migration (`experiments/tracking/
> NC281-sparse-label/01_nuclei_denoised/batches/2026-05-01_10-02-14/`) and are recorded
> as written.

All 38 jobs (19 tracking + 19 eval, ids 149738934-149738971) finished cleanly. Base config
was **B2R1** — `drift_weight = 100`, `drift_constant = -2000`, cohesion −500/450, adhesion
−100/50, `size_threshold = 0`. Three sweep points per active cost; for `+Cohesion+Adhesion`
cohesion was swept with adhesion fixed at B2R1 and `drift_constant = -2000` so edges stayed
selectable; for every other addition only that cost was active.

**Addition — best of 3 per bar**

| bar | best variant | TE | TF | Purity |
|---|---|---:|---:|---:|
| None | — | 0.320 | 0.347 | 0.350 |
| + Cohesion + Adhesion | w20k | 0.409 | 0.433 | 0.464 |
| + Volume (area) | w1300 | 0.553 | 0.571 | 0.689 |
| + Intensity | w6 | 0.598 | 0.621 | 0.689 |
| **+ Drift** | **w100** | **0.828** | **0.839** | **0.923** |
| + Curvature | w100 | 0.824 | 0.819 | 0.919 |
| Full (B2R1) | — | 0.827 | 0.838 | 0.923 |

**Ablation**

| variant | TE | TF | Purity |
|---|---:|---:|---:|
| Baseline (Full = B2R1) | 0.827 | 0.838 | 0.923 |
| − Cohesion | 0.826 | 0.837 | 0.923 |
| − Drift | 0.407 | 0.435 | 0.453 |
| − All | 0.472 | 0.494 | 0.514 |

- **Drift alone reproduces full performance** — `+Drift` at w50/w100 (tied to 4 decimals)
  equals or beats Full. **Cohesion + adhesion is a no-op once drift is on**, confirmed from
  both sides: `−Cohesion` costs ~0, and `+Cohesion`-only reaches 0.409 against `+Drift`'s
  0.828.
- **Drift is flat across w50 / w100 / w200** (w200 slightly worse), so B2R1's w100 holds.
- **Curvature became usable here for the first time** — `+Curvature` w100 at TE 0.824
  matches drift. Earlier sweeps had cost_std too low to influence the ILP at all.
- Figures were generated by
  `scripts/05_evaluation/solver_{addition,ablation}_figure_nc281-sparse.py` as 3-panel
  TE / TF / Purity plots — purity is included because sparse-label has dense GT in the
  annotated regions.

### Failure post-mortem of the first attempt (2026-04-30) — ~190 h of compute lost

Three independent `seg_ablation`-branch bugs combined:

1. `run_tracking.py` overwrote `config["exp_uid"]` and hardcoded
   `output_dir = .../test_run`, so all 19 jobs trampled the same directory.
2. `geff.write(..., overwrite=True)` was no longer accepted by the installed geff, so
   **every job crashed at the end of a ~10 h ILP solve**. This was the exact failure the
   "verify geff/traccuracy compat after pip upgrades" note predicts, and the warning was
   not acted on before submitting.
3. `evaluate_tracks.py` also hardcoded `pred_data_dir = .../test_run`, so the evals would
   have failed even if tracking had succeeded.

Fixed by dropping `overwrite=True`, restoring `exp_uid` / `output_dir` from the config, and
pointing `pred_data_dir` at `config["track_result"]`; both `geff.write` with the production
kwargs and the traccuracy/mhat eval imports were smoke-tested before the resubmit. **The
generalizable lesson is the one already recorded as a work-practice note: smoke-test the
library call sites after any environment change, because these failures land at the END of
a multi-hour run.**

### Resource sizing from this batch

Non-curvature sparse-label runs (B2R1, B1R5, B2R3) peaked at 50-52 GB / 43 GB average, so
5 slots = 75 GB carried ~44 % headroom. **Curvature runs have ~2.7× more attribute entries**
(58k against 21k for drift edges) and were given 8 slots = 120 GB, with no walltime cap
because the equivalent NC281-Fl2m curvature sweep had timed out at 24 h.

`launch_batch.py` was extended here to accept per-run slots as a 4-tuple
`(label, overrides, walltime, slots)`, keeping the 3- and 2-tuple forms working.
