# NC281-high-resT Tracking Optimization Log

## HANDOFF — 2026-11-18 16:05. **`spot_sigma` closed at 0.6. Curvature helps, but
mostly as a continuation bonus, not as a smoothness signal.**

Read this first. Everything below the horizontal rule after this block is the
chronological campaign log, oldest first; `01_train_t10` starts at
"2026-11-13 — `01_train_t10` opens", the seg campaign at "2026-11-16 — `01_train_t10`
winner recorded", and the batch this block summarizes at "Results — `spot_sigma` SSVM reg
sweeps (2026-11-17)".

### State of the two datasets

| | `01_train_t30` (30 s) | `01_train_t10` (10 s) |
|---|---|---|
| seg | **`sweeps/t30seg1/runs/ss0.6_os1.0`** (new 2026-11-17) | **`otsu_ss0.6_os1.0`** regenerated 2026-11-19 and matched to t30; `otsu_ss1.0_os1.0` is what every t10 RESULT still stands on, pending the refit |
| flow | `flow_l4w25` | `flow_l4w25` (independently re-screened) |
| `max_children` | 15 | 5 (k = 8 measured to buy nothing) |
| operating point | SSVM **`sweeps/t30seg_ss06_k15/runs/regsweep_r09`** — TE 0.5329 / AOGM 5408.0 / Det FN 313. **`t30ft1/r1_curv_neutral` now beats it on every metric** (0.5417 / 5157.5 / 298) but has NOT been adopted — Jennifer's call | `sweeps/t10regsweep_k05/runs/regsweep_r07` — TE 0.56148 / AOGM 16 393 / Det FN 1276 |
| figure bar | **still `r18` hi — NOT moved, see below** | n/a |

**The t30 operating point moved from `t30regsweep/regsweep_r18` to
`t30seg_ss06_k15/regsweep_r09` on 2026-11-17** (Jennifer): +0.0327 TE, −981 AOGM and −74
detection misses simultaneously, on a finer segmentation. `r18` and every number in this
log attached to it are superseded as the operating point but remain valid as the ss1.0
record.

**The `mhat_vs_competitor_nc281_hrt_t30` figure bar has NOT been moved to `r09`.** It is
still SSVM `r18` hi, chosen by Jennifer on 2026-11-13 with an explicit "do not upgrade
unprompted", and the competitor comparison against HOCT `b5_k10` (+0.031 TE, −354.5 AOGM)
was computed against `r18`. Adopting a new operating point does not by itself authorize
re-cutting the figure: moving the bar means re-reading the whole MHAT-vs-HOCT comparison,
and the seg change makes MHAT's bar stand on a segmentation the HOCT arm does not.
**Jennifer's call, not a follow-on.**

**`01_train_t10` is now on a different segmentation from t30, so the two cadences are not
comparable until it is regenerated on `ss0.6_os1.0` and `r07` refit.** Nothing in the t10
section is wrong, but every t30-vs-t10 statement in this log predates the seg change.
This is the top follow-on item.

### The `spot_sigma` campaign — CLOSED (detail at the two "Results" sections below)

Five arms in total, 13 quarter-decade `ssvm_reg` points each. **2026-11-17:** `ss08_k15`
and `ss06_k15` finished, both `ss0.4` arms stalled at 8 of 13 and were stopped —
**1.0 → 0.8 → 0.6 improves TE, AOGM, Detection FN and `fn_edges` all at once at matched
effective reg, and 0.4 collapses**; all 5 non-dominated points of 73 were `ss0.6`.
**2026-11-18:** `ss05_k15` scored 10 of 13 and is **worse than 0.6** — worse AOGM and
Det FN at every matched point, and it peaks lower on TE (0.52953 vs 0.53652). Its TE had
already turned over at r08, so the missing tail changes nothing.

**The optimum is therefore bracketed on both sides at 0.6**, not merely "better than 0.8
and 0.4". Only 0.7 is unmeasured, between two worse points.

- **Do not retry the `ss0.4` tail.** It is not flakiness: fit time grows ~2.5× per grid
  step there and each job parked inside **one** loss-augmented ILP for 9-14 h (bundle
  iteration 7 and 10 of the 32-38 a converged fit needs). A resubmit stalls identically;
  the only lever is an optimality-gap tolerance, which means patching SHA-pinned
  `structsvm` *and* changing the fitting procedure. It also cannot change the verdict —
  `ss0.4`'s deficit is ~1100 detections, and detections are flat across two decades of
  regularization while only edges respond.
- **`ss04_k26` falsified the k-starvation hypothesis** (identical to k15 at matched
  effective reg). So `max_children` does **not** need re-opening per segmentation, and
  `spot_sigma` < 0.4 is not worth bracketing — the axis turned over well above it.
- **OPEN, and the real mechanism:** `ss0.4` has the *best* pool (marker recall 0.9953)
  and the fit loses **1008** detections beyond its floor, where ss1.0/0.8/0.6 lose a flat
  64-72. A 15× break, with selected nodes pinned near 3500 across the whole grid. That is
  a candidate-graph question (exclusion sets, `iogt_threshold` annotation, fragments
  competing with merge-tree roots), not a regularizer one. Not needed to adopt `ss0.6`;
  needed before the axis is written up as closed.

### State of the batches (2026-11-18 16:05; `t30ft1`/`t30ft2` status refreshed 2026-11-19 10:30)

**`spot_sigma` is CLOSED at 0.6**, bracketed on both sides: 1.0 → 0.8 → 0.6 improves TE,
AOGM, Det FN and `fn_edges` together; **0.5 is worse** (worse AOGM and Det FN at every
matched effective-reg point, peaks lower on TE); 0.4 collapses. Only 0.7 is unmeasured and
it sits between two worse points. Detectability has now ranked the wrong arm first **three
times** on this dataset — treat that table as a record, not a ranking.

**`t30ft1` — 4 of 6 read. `r1_curv_neutral` is the best point anywhere on this dataset.**

| run | TE | AOGM | Det FN | fn_edges | purity |
|---|---|---|---|---|---|
| `r0_repro` = `r09` | 0.53291 | 5408.0 | 313 | 1046 | 0.6090 |
| **`r1_curv_neutral`** (curv w 0.10 / c −1.857) | **0.54170** | **5157.5** | **298** | **997** | 0.6152 |
| `r4_appdis_x2` | 0.54306 | 6278.0 | 397 | 1056 | 0.5547 |
| `r5_edgec_m2` | 0.52480 | 5164.0 | 278 | 1058 | 0.5681 |

`r2_curv_encourage` and `r3_curv_strong` have been solving **41 h** (48 h walltime, to
11-19 15:47), both still at the root node. **2026-11-19 10:35**, from `bhist -l 155487282` (RUN, no
exit record; `RUNLIMIT` 2880 min confirmed, Gurobi's clock runs only 127 s behind LSF's
so the two are interchangeable): `r2` reached 0.02 % at Gurobi 146,903 s and the walltime
leaves it **25,770 s** from that mark, against the **26,409 s** `r1` needed from its own
— short by ~10 min, i.e. a coin flip unless extended (`bmod -W 60:00 155487282`). `r3` is at
a 6.60 % gap and will not land; do not extend it.

**`t30ft2` — 4 of 7 read**, the curvature factorial. `c0_repro` reproduces `r09` exactly.

| run | TE | AOGM | Det FN | fn_edges | purity |
|---|---|---|---|---|---|
| `c1_appdis_half` | 0.49842 | 5066.5 | 268 | 1139 | 0.6673 |
| `c2_w010_be045` (discrimination, no bonus) | 0.53539 | 5593.0 | 339 | 1040 | 0.6447 |
| `c3_w020_be045` (2× discrimination, no bonus) | 0.53021 | 5602.5 | 346 | 1033 | 0.6761 |

**Updated 2026-11-19 10:30 — `c4_w020_be186`, `c5_dw050_curv`, `c6_dw075_curv` did NOT
land overnight.** At 20 h they are still at the root node, at gaps 0.08 / 0.04 / 0.02 %.
The 2026-11-18 reading of them as "on schedule for r1-like arms" was wrong: they are in
r1's endgame, which is the expensive part of it (see the break-even section). Walltime
runs to **11-20 14:09**, ~4x the endgame r1 needed, so no extension is required and they
are expected to land. `r2` / `r3` are at 41 h and expire **11-19 15:47**; `r2` is at
0.02 % and within ~10 % of landing, `r3` is at 6.60 % and will not.

### What the curvature result actually is — read before acting on it

**r1's gain is mostly its CONSTANT, not its weight.** Measured 2026-11-18: the pairs
`r0_repro` already selects have curvature mean **4.59**, against the GT's 4.53 and a
candidate-pair mean of 18.57 — **the solver was already picking smooth continuations.**
r1 moved that to 4.48 and *added 32 pairs*; it did not straighten a crooked solution. At
w 0.10 / c −1.857 a typical selected pair costs **−1.40**, i.e. r1 is a per-interior-node
continuation bonus conditioned on a weak smoothness signal.

`c2`/`c3` confirm it from the other side: **discrimination with the bonus removed is worth
only +0.0025 TE at w 0.10 and −0.0027 at w 0.20**, with Det FN rising and purity rising —
it trades detections for cleaner links.

The comparison that answers the mechanism is **r1 vs r4**, both already in hand: both
raise TE by ~0.01, but the blanket bonus (r4) pays **84 extra detection misses and
+1120 AOGM** while the smoothness-conditioned one pays nothing and improves both. So the
conditioning is what is worth having, not the smoothness signal on its own.

**`c1_appdis_half` was designed on a backwards premise** — halving appear/disappear makes
breaks *cheaper*, so it rewards fragmentation, not continuation. Its numbers are that
signature exactly. It still earns its place: the appear/disappear axis is monotone in TE,
half 0.498 → base 0.533 → double 0.543.

### Break-even sets curvature solve time — use it to budget

Break-even curvature is `−c/w`; the fraction of the 1.06 M EdgePairs binaries carrying
negative cost follows, and it **orders the observed solve times exactly**.

**Refined 2026-11-19 with the presolve column counts, which are the proximate cause.**
Every curvature arm builds the *identical* raw model — 2,237,000 rows / 1,155,739 columns
(93,859 node+edge binaries plus ~1.06 M EdgePairs) on 16 threads under the same license.
What break-even changes is how much of the EdgePair block Gurobi can fix and discard:

| run | w / c | break-even | neg. fraction | presolved columns | wall |
|---|---|---|---|---|---|
| `r0`/`c0` (no curvature) | 0 / 0 | — | — | 61,154 | ~1 min |
| `c1`, `r4`, `r5` (no curvature) | 0 / 0 | — | — | 30–81 k | ~1 min |
| `c2` | 0.10 / −0.45 | 4.50 | 2.9 % | **611,503** | ~2 min |
| `c3` | 0.20 / −0.90 | 4.50 | 2.9 % | **611,503** | ~2 min |
| `r1` | 0.10 / −1.857 | 18.573 | 58.5 % | **1,042,235** | 13.3 h ✔ |
| `c4` | 0.20 / −3.7146 | 18.573 | 58.5 % | 1,042,283 | 20 h, running |
| `c5` | 0.10 / −1.857, drift ½ | 18.573 | 58.5 % | 1,043,587 | 20 h, running |
| `c6` | 0.10 / −1.857, drift ¾ | 18.573 | 58.5 % | 1,042,385 | 20 h, running |
| `r3` | 0.25 / −6.643 | 26.57 | ~80 % | 1,131,927 | 41 h, 6.60 % gap |
| `r2` | 0.10 / −3.857 | 38.57 | 95.0 % | **1,153,709** (99.8 %) | 41 h, 0.02 % gap |

Surviving columns are monotone in break-even and order the runtimes exactly. `c2`/`c3`
have *identical* presolve, which confirms break-even is the variable and the weight
magnitude is not.

**The 13 h figure for break-even 18.573 was a floor, not a budget — these solves are
root-node-only and the endgame dominates.** `r1` never left the root (1 node explored,
5.5 M simplex iterations): it reached 0.02 % at 6 h and then spent **7.3 of its 13.3
hours** closing that last 0.02 % to Gurobi's default 1e-4 relative tolerance, finishing
at a 0.0084 % gap. `c4`/`c5`/`c6` are at the same break-even and the same presolve size
and reached that endgame ~3x slower.

**Why the same break-even can still differ ~3x: the tolerance is RELATIVE, so the
absolute target scales with the objective.** `r1` had to close to 3.0 cost units
(objective −30,424). `c5`'s positive `drift_constant` (+2.50) removes the blanket
negative edge offset and shrinks the objective to −18,827, so it must close to **1.9**
over a sea of near-zero-cost edges; `c6` (−24,580 → 2.5) sits between, and the three order
by exactly that quantity. **So budget a curvature arm from break-even AND from the
expected objective magnitude** — an arm that makes edges less attractive is *harder*, not
easier.

**Do not push the break-even above the candidate mean again.** r2/r3 cover that region and
may never land.

### Next, in order

0. **CURVATURE IS PARKED** (Jennifer, 2026-11-19). It is to be tested **only in a final
   fine-tuning pass**, not carried as an open axis. Read `c4` / `c5` / `c6` when they
   land and record them — `c4` tests doubling both discrimination and bonus, `c5`/`c6`
   test whether turning drift down gives curvature room — but do not launch further
   curvature arms, and do not let `r1`'s result reopen cost tuning. The operating point
   stays `t30seg_ss06_k15/runs/regsweep_r09` until Jennifer moves it. `r2`/`r3` finish
   or die on their own (`r2` was extended to 60 h on 2026-11-19).
1. **Refit t10 on the new segmentation.** The seg half is DONE (2026-11-19,
   `segmentation/otsu_ss0.6_os1.0`, 218 s, parameter-identical to t30's adopted winner —
   `diff` shows only `raw_path` / `output_dir` / `exp_uid`; pool numbers in the Results
   entry at the end of this log). **What remains is the SSVM reg sweep against it**, and
   until it exists t10 has no result on this segmentation: `regsweep_r07` stands on
   `otsu_ss1.0_os1.0` and its weights do not transfer, because merge-cost normalization
   moves with the merge tree. **The sweep is written and waiting to be submitted**
   (2026-11-19, not yet run):
   `bash scratch_configs/submit_ssvm_regsweep_ss06_nc281_hrt_01_train_t10.sh` from a
   login node. Config
   `scratch_configs/ssvm/NC281-high-resT/01_train_t10/ssvm_regsweep_ss06_k05.toml`,
   id `t10seg_ss06_k05`; it differs from the ss1.0 sweep in exactly `seg_result` and
   `regsweep_id` (verified by diff), so the two are read at matched EFFECTIVE reg.
   Pre-flight run on the compute node: OK, k=5, seg `otsu_ss0.6_os1.0`,
   flow `flow_l4w25`, 13 grid points. **Not watcher-submittable** — the watcher takes
   only `launch_sweep.py` specs and `sweep_ssvm_reg.py` is one job by design. The script
   splits the evals into a second job gated on `ended()` of the fits, which is the
   `t30seg_ss05_k15` lesson applied. `max_children` stays 5: `ss04_k26` falsified
   k-starvation, though on t30 at k15/k26 rather than on t10 at k5. The flow is NOT
   regenerated and does not need to be — flow reads only the raw array, so `flow_l4w25`
   is unaffected. Budget from the ss1.0 sweep: 13 fits + 13 evals + collect in 6930 s
   at 3.9 GB.
2. **Decide whether to move the figure bar.** `r1` now beats the `r09` operating point on
   every metric, and `r09` already beat the `r18` the figure uses. Moving it means
   re-reading the whole MHAT-vs-HOCT comparison — **Jennifer's call, not a follow-on.**
3. The `ss0.4` detection anomaly, if the `spot_sigma` axis is going in the paper.
4. Then the standing gaps below.

### Infrastructure state (2026-11-18)

- **The sweep watcher is DOWN** and needs restarting **on a compute node** — it was moved
  to a submit host and the admins terminated it (no Python there, however lightweight).
  Two script fixes are staged in `scripts/cluster_watcher/` and **take effect only after
  `deploy.sh`**: `start_watcher.sh` now refuses to start outside an LSF job, and
  `acquire_pidfile`'s refusal no longer tells you to delete `watcher.pid`. When restarting,
  **leave `watcher.pid` alone** — deleting it is what produced two concurrent watchers,
  which answered requests with different `launch_sweep.py` snapshots and made a redeploy
  look like it had not taken effect.
- **A sweep job must submit its evals as a SEPARATE job** gated on `ended(<fit job>)`.
  `t30seg_ss05_k15` chained `fits && evals && --collect`, so the walltime kill landed in
  the fit step and 10 finished fits sat unscored for a day. Pattern to copy:
  `scratch_configs/submit_ss05_evals_nc281_hrt_01_train_t30.sh`.

### A trap that silently returns the wrong baseline

`ssvm_sweep_table.py` and `compare_k.py` pick a run's eval with `max(name)`, which is
**alphabetical, not chronological**. The `ss1.0` runs carry both a `t30regsweep_ctc+…`
and a `manual_point5_…` eval, and `t` sorts after `m`, so a default call returns **CTC**
numbers for the baseline while every other arm returns point numbers. **Pass
`--eval=point5` for anything touching `t30regsweep` / `t30regsweep_lo`.** With the filter
`r18` reproduces this log exactly (TE 0.50023 / AOGM 6389 / Det FN 387).

### What is NOT done

- **No hand-tuned t10 arm exists**, so "SSVM beats hand-tuning" is *untested at 10 s* —
  it is only established on t30. If that claim is going in the paper for t10, a
  hand-tuned control has to be run.
- **No `01_test_t10` exists at all** (only `01_test_t10_green` / `_red` and
  `01_test_t30`). This cadence has nothing held out.
- **Only `spot_sigma` 0.7 is unmeasured.** 0.5 was measured 2026-11-18 and is worse than
  0.6 on AOGM and detections everywhere, so the optimum is bracketed to [0.5, 0.8] with
  0.6 best. 0.7 sits between two worse points, so the expected gain is small.
- **The `ss0.4` detection anomaly is unexplained** — best pool, 1008 detections lost by
  the fit beyond its floor against a flat 64-72 on the other three arms. Candidate-graph
  question; see the Results entry.

### Settled, do not redo

- **`spot_sigma` is closed at 0.6, bracketed on both sides** (0.8 worse, 0.5 worse, 0.4
  collapses). Only 0.7 is unmeasured and it lies between two worse points.
- **Detectability does not rank segmentations on this dataset.** It put `ss0.4` first and
  `ss0.5` above `ss0.6`; tracking reversed it all three times. The table is a record.
- **`drift_weight` is closed at this operating point.** The correct missed edge is worse
  than its substitute on drift, area AND intensity simultaneously (6.49 vs 4.97; 0.469 vs
  0.366; 32.9 vs 27.7 over the 540 ILP-rejected both-matched FN edges), and
  `w · drift_dist + c` is monotone in `drift_dist`, so **no scaling of the weight reorders
  the typical competing pair**. A drift-ladder batch was written and dropped for this
  reason; only the drift × curvature interaction arms survived.
- **`max_children` = 15 is not the binding constraint.** Of the 557 both-matched FN edges,
  **540 were candidates the ILP rejected** and only 17 were never candidates. Costs are
  the lever here, not graph construction.
- **Curvature discrimination on its own is close to a wash** (+0.0025 TE at w 0.10,
  −0.0027 at w 0.20, with the bonus removed). What r1 buys is a continuation bonus that
  is conditioned on smoothness, and the conditioning is what makes it free of the
  detection cost a blanket appear/disappear bonus charges.
- **A curvature arm's solve time is set by its negative-binary fraction, not its weight**
  — break-even 4.50 → 2.9 % → ~2 min; 18.573 → 58.5 % → **13–20 h+**; ~26.6 → ~80 % → does
  not land. These are root-node-only solves whose endgame (last 0.02 % to the 1e-4
  relative tolerance) is most of the wall time, so the 13 h is a floor; a smaller
  objective magnitude makes the absolute target tighter and the solve slower at matched
  break-even. Budget from the break-even and the objective magnitude.
- **`outline_sigma` is closed at 1.0.** 1.5 bloats the masks (batch 4), 0.5 loses at
  `spot_sigma` 1.0 (batch 5) and again at 0.6 (`t30seg1`: recall 0.9893 vs 0.9921, offset
  median 0.29 vs 0.09 µm, roots/frame 95.3 vs 86.1 — it splits rather than contains).
  **`ss0.6_os0.5`'s over-merge rate of 0.0117 is an artifact** — its masks are tiny (tight
  median 86 voxels against a 140-voxel cell), so almost nothing can exceed the 280-voxel
  cutoff.
- **`spot_sigma` has an interior optimum at 0.6** (2026-11-17, SSVM reg sweeps on four
  segmentations). 1.5 fuses (batch 5); 1.0 → 0.8 → 0.6 improves TE, AOGM, Detection FN
  and `fn_edges` together at matched effective reg; **0.4 collapses** (TE 0.417 vs 0.505
  at effective 260). Superseded: the pre-2026-11-17 reading that "the axis only goes
  down", which came from pool detectability alone — detectability ranks 0.4 first and is
  blind to this.
- **`spot_sigma` < 0.4 is NOT worth bracketing**, and `max_children` does **not** need
  re-opening per segmentation: the `ss04_k26` control matched `ss04_k15` exactly at
  matched effective reg, so the collapse is intrinsic to the pool, not k-starvation.
- **t10 `max_children` = 5.** k = 8 weakly dominates at matched effective reg by ~0.2 % TE
  / ~0.3 % AOGM for 47 % more labeled variables — nothing.
- **Do NOT extend a t10 reg grid downward** even though TE's argmax is edge-adjacent. Past
  effective ~130 every metric except TE degrades monotonically; the plateau is a property
  of the objective, not of grid resolution. This overrides the usual "argmax at an edge →
  extend" rule, and the reason must be re-checked before the rule is reapplied.
- **t10's TE edge over t30 is not a track-length artifact** (2026-11-16). Both cover the
  same 20 minutes; TE is an edge fraction ≈ a *duration* fraction. Re-scoring the t10
  solution at stride 3 gives 0.5458 against t30's 0.5002, so +0.0455 is cadence and the
  remaining +0.0157 is the finer sampling being mildly forgiving. Raw AOGM and raw FN
  counts never compare across cadences — use `1 − AOGM/(10·nodes + 1.5·edges)`.
  Tool: `logs/nc281_hrt_t10/te_vs_cadence.py`.

### Things that will bite a fresh agent

- **Most "t10" numbers in this log before 2026-11-11 are the SPLIT channel datasets**
  (`01_train_t10_green` / `_red`), not the combined one. Check the suffix.
- **t10 flow uids are NOT t30's.** t10 has `flow_base`, `flow_l4w09`, `flow_l4w15`,
  `flow_l4w25`, `flow_l4w35`, with `[3d]` winsize following `[2d]`. t30's `flow_w15` /
  `flow_w9` are *different settings* (they pinned `[3d]` at `[5,25,25]`).
  `flow_base` / `flow_l4w25` / `flow_l4w35` do mean the same on both.
- **A submit script must contain no compute outside its `bsub` string.** The first
  version of the t10 SSVM submit script ran its config pre-flight locally; on the login
  node that import chain (motile/ilpy, no `module load gurobi`) **hung and then
  segfaulted**. A cluster agent session is itself inside an LSF allocation, so this class
  of bug passes the agent's own testing.
- **`sweep_ssvm_reg.py` never calls `validate_tracking_config`**, and
  `check_gt_amount_config` only rejects old-layout key names — a misspelled key runs a
  different experiment in silence. Use `logs/nc281_hrt_t10/preflight_ssvm_config.py`.
- **Re-running an existing `regsweep_id` RESUMES it**, silently skipping grid points whose
  run directory exists — actively dangerous if the grid changed. Use a fresh id.
  Likewise **append to a grid, never reorder or insert**: the token index defines the run
  directory.
- **`flow_result = ""` is invalid in the fit path** (unlike `run_tracking.py`, which
  normalizes it to `None`). Omit the key to run without flow.
- **Never `rm -rf` a sweep directory.** Dry-run a launcher under a throwaway `sweep_id`
  instead.
- **`over_merge_rate` needs `cell_volume` and is meaningless without it.** For this
  dataset it is **140 voxels**, measured on `gt/manual/correct_seg.zarr` (median label
  volume over frames 0/10/20/30, n = 454) and corroborated by the geometry (5.4 µm
  nucleus / 0.587 µm³ voxel) and the green channel's `ss1.0_os1.0` fragment median (146).
  Unlike a CTC marker GT, these masks are hand-painted whole nuclei.

### Files (all git-ignored except this log and CLAUDE.md)

Paths are relative to the **`mhat-cluster` worktree**
(`/groups/sgro/sgrolab/jennifer/mhat-cluster`). `scratch_configs/` and `logs/` are
git-ignored, so they exist only there — they are NOT in `Y:\jennifer\mhat`, even though
this log file is. **The approved t10 plan is frozen at `logs/nc281_hrt_t10/PLAN.md`.**

| path | what |
|---|---|
| `scratch_configs/sweeps/t30seg1_nc281_hrt_01_train_t30.toml` | the seg sweep (done) |
| `scratch_configs/submit_t30seg1_nc281_hrt_01_train_t30.sh` | its submit script |
| `scratch_configs/ssvm/NC281-high-resT/01_train_t30/ssvm_regsweep_ss0*.toml` | the four `spot_sigma` sweeps (done / stopped) |
| `scratch_configs/submit_ssvm_segsweep_nc281_hrt_01_train_t30.sh` | their submit script |
| `scratch_configs/sweeps/t30ft1_nc281_hrt_01_train_t30.toml` | batch 1 fine-tune of `r09` (curvature, appear/disappear, edge constant) |
| `scratch_configs/sweeps/t30ft2_nc281_hrt_01_train_t30.toml` | batch 2, the curvature factorial — **not yet submitted** |
| `scratch_configs/submit_t30ft{1,2}_nc281_hrt_01_train_t30.sh` | their submit scripts (both bypass the watcher) |
| `scratch_configs/submit_ss05_evals_nc281_hrt_01_train_t30.sh` | recovers the 10 unscored `t30seg_ss05_k15` fits |
| `logs/nc281_hrt_t10/preflight_ssvm_config.py` | config validation, runs inside the job |
| `logs/nc281_hrt_t10/ssvm_sweep_table.py` | **the SSVM results table — use this** |
| `logs/nc281_hrt_t10/compare_k.py` | matched-effective-reg comparison of two sweeps |
| `logs/nc281_hrt_t10/te_vs_cadence.py` | re-scores a solution at another frame interval |
| `logs/nc281_hrt_t10/seg_compare_t10_t30.py` | seg equivalence check |
| `logs/nc281_hrt_t10/run_flow_screen.sh`, `flow_paired_test.py`, `flow_screen.txt` | flow screen + its McNemar test + recorded output |
| `logs/nc281_hrt_t30/{flow_rank_by_density,score_flows_rank}.py` | screens; take `--dataset=` (default t30, output unchanged) |
| `logs/nc281_hrt_t30/graph_stats.py` | attribute-statistics table for a tracking config, **writing no run** (this is where 12.818 came from) |
| `logs/nc281_hrt_t30/curv_cand.py` | curvature percentiles over all candidate edge pairs (the break-even table) |
| `logs/nc281_hrt_t30/curv_sol.py` | curvature of the pairs a SOLUTION selects — says whether an arm changed which pairs or only how many |

### Uncommitted

Tracked files changed for this work: **`nc281_high_rest_optimization_log.md`** only.
`mhat/CLAUDE.md` is untracked by design. Everything else is under git-ignored
`scratch_configs/` or `logs/`.

```
git add nc281_high_rest_optimization_log.md
```

**Never commit.** Note that `git status` currently also shows a large unrelated batch from
the 2026-11-18 memory-consolidation pass — `dro_*`, `nc281_sparse_*`,
`gt_amount_experiment_plan.md` and the new `huh7_optimization_log.md`,
`tric_optimization_log.md`, `nc281_3color_log.md` — plus Jennifer's own
`seg_detectability.py` work. Those are separate; do not sweep them into a commit for this
campaign.

---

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

---

## 2026-11-11 — `01_train_t30` opens: GT by temporal subsampling, first tracking batch

### The GT

`01_train_t10`'s combined (green + red) hand GT was finalized 2026-11-09
(`gt/manual`, 13996 nodes / 13769 edges over 120 frames, `FINALIZED_FROM.json`).
`01_train_t30` is the same movie at 30 s/frame, so its GT is that one subsampled:

```
python scripts/05_evaluation/subsample_gt.py \
    experiments/NC281-high-resT/01_train_t10/gt/manual \
    experiments/NC281-high-resT/01_train_t30/gt/manual --stride 3
```

→ `01_train_t30/gt/manual`, **40 frames, 4660 nodes, 4436 edges, 224 tracks, no
divisions**; provenance in `subsample.json` and in the store's `subsample` attr.

Checks that had to pass first:

- **The raw movies line up.** `01_train_t30.zarr[i]` equals
  `01_train_t10.zarr[3i]` voxel for voxel up to a single LSB (mean absolute
  difference 1.5e-4 of one count, max 1) — the two were merged from the green and
  red channels in separate passes and round differently. Neighbouring frames are
  nowhere near (mean absolute difference ~8 counts), so stride 3 / offset 0 is
  unambiguous.
- **The source seg is labeled by node id**, for all 13996 nodes, which is what
  `subsample_gt` assumes when it rewrites `seg_id`. Per-frame label sets and node
  id sets match exactly in the subsampled GT too, and its seg frames are
  bit-identical to the source frames they came from.
- Only cosmetic wart: the source GT declares `time` scale 1.0, so the subsampled
  GT declares 3.0 rather than 30.0 s. Nothing reads the time scale for matching.

4436 of ~4543 possible links survive, i.e. ~107 tracks break inside a skipped
span. That is a real property of 30 s acquisition, not an artifact: a track that
ends and a new one that starts within the skipped frames cannot be joined.

### Segmentation and flow were already there

`01_train_t30` already carries `segmentation/otsu_ss1.0_os1.0` and
`opticalflow/{2d,3d}/flow_base`, both `completed = true`, and both configs diff
**clean** against the `01_train_t10_green` ones apart from the dataset name. So
the GT-seeding stack (otsu `spot_sigma` 1.0 / `outline_sigma` 1.0; Farneback 2d +
3d, `frame_averaging` 3, EMA sigma 0.7) carries over with nothing to re-run — no
GPU job needed. The flow's `frame_averaging = 3` now spans 90 s rather than 30 s,
which is worth revisiting, but it is what "the same parameters" means.

### What the 3x frame interval actually changes

Measured on the GT itself (`logs/nc281_hrt_t30/`, script in the session scratchpad)
and on the cached candidate graphs:

| | t10 (10 s) | t30 (30 s) |
|---|---|---|
| GT displacement median / p99 / max (um) | 1.60 / 7.05 / 20.04 | 4.14 / 15.73 / 25.30 |
| candidate `drift_dist` mean / std (um) | 7.161 / 7.211 (k=3) | 13.639 / 8.263 (k=15) |

1. **`max_edge_distance = 35` needs no change.** The largest GT displacement at
   30 s is 25.3 um; 100 % of GT edges are inside 30.
2. **`max_children = 3` is the binding constraint and has to go up.** Rank of the
   true successor among the *next frame's GT nodes* (a ceiling — the real
   candidate pool is denser, so real ranks are worse):

   | k | t10 | t30 |
   |---|---|---|
   | 3 | 99.83 % | **90.31 %** (430 of 4436 true links never candidates) |
   | 5 | 99.99 % | 96.98 % |
   | 8 | 100.00 % | 99.12 % |
   | 15 | 100.00 % | 99.80 % |

   k = 15 is what restores t10's k = 3 coverage, so that is the baseline value.
   It only sets the candidate-edge KDTree k — `MaxChildren(1)` is hardcoded in
   `solve_with_motile`, so raising it cannot create divisions.
3. **The drift cost scale moves.** At t10 the operating point put the cost at the
   mean `drift_dist` at `100 * 7.161 - 2000 = -1284`, cost std 721. The same
   weight on t30 gives cost mean **-636**, std 826 — the mean is half as
   negative, so edges are much less attractive against unchanged node costs.
   Restoring both gives weight `100 * 7.211 / 8.263 = 87` and constant
   `-1284 - 87 * 13.639 = -2471`.

Node costs are carried over untouched (cohesion -500 / 450, adhesion 0,
`appear = disappear = 0`, `size_threshold` 0). Candidate `cohesion` is
mean 0.955 / std 0.115 here against 0.977 / 0.082 on t10_green, so the flat node
cost that was saturated at t10 may well not be here — that is batch 2's question,
not this one's.

### B1 (`tracking/sweeps/t30base1`, request `t30base1_20261111-193812`)

Spec `scratch_configs/sweeps/t30base1_nc281_hrt_01_train_t30.toml`. Five runs, all
at `max_children = 15`; `dw*` hold the cost at the mean (`-1284 - w * 13.639`) and
vary only the slope, the same convention as t10's `dw050` / `dw200`.

| run | drift_weight | drift_constant | |
|---|---|---|---|
| `base` | 87 | -2471 | t10 cost distribution preserved |
| `dw100c2000` | 100 | -2000 | literal uncorrected t10 carry-over (control) |
| `dw050` | 50 | -1966 | |
| `dw100` | 100 | -2648 | |
| `dw150` | 150 | -3330 | |

CTC matcher, `metrics = ["ctc", "f1_aogm", "track_overlap"]`. The GT has no
divisions so Division F1 is NaN; targets are **AOGM** and **`track_fractions`**,
with TRA/DET/LNK and ns/fp/fn/fn_edges reported alongside.

Hypothesis: "`dw100c2000` under-links relative to `base` — fewer edges selected,
more FN edges and more tracks — and the drift knee at t30 sits near weight 87
with the cost mean held at -1284."

Also on disk: `tracking/stats_mc15`, a `--stats-only` pass (`completed = false` by
design) that built the `max_children = 15` graph cache and printed the attribute
table the numbers above come from.

#### B1 results — the drift scale is a non-issue, and linking is the whole problem

| run | AOGM | TRA | DET | LNK | TF | fn_n | fp_n | ns | fn_edge | fp_edge |
|---|---|---|---|---|---|---|---|---|---|---|
| `dw100c2000` | **5005.5** | 0.9060 | 0.9559 | 0.5563 | 0.5621 | 43 | 33 | 318 | 1573 | 593 |
| `dw150` | 5011.5 | 0.9059 | 0.9559 | 0.5554 | **0.5651** | 43 | 33 | 318 | 1571 | 602 |
| `dw100` | 5013.5 | 0.9059 | 0.9559 | 0.5551 | 0.5614 | 43 | 33 | 318 | 1565 | 613 |
| `base` | 5016.5 | 0.9058 | 0.9559 | 0.5546 | 0.5606 | 43 | 33 | 318 | 1565 | 616 |
| `dw050` | 5133.0 | 0.9036 | 0.9559 | 0.5371 | 0.5474 | 43 | 33 | 318 | 1604 | 674 |

**Verdict: falsified.** The hypothesis was that the uncorrected carry-over would
under-link. It did not: `dw100c2000` is marginally the *best* run, and weights 87
through 150 are within 11 AOGM of each other (0.2 %) on identical node counts.
Only `dw050` is clearly worse. The drift cost scale is flat over the whole range
that matters, so the rescaling in change 3 was unnecessary — harmless, but it
bought nothing. **Treat `base` as the baseline anyway** (it is the principled
point and is inside the flat region); do not read the 11-AOGM ordering as signal.

`max_children = 15` did do its job: the FN-edge diagnostic finds only **19 of
4436 GT edges were never candidates**, against the ~430 that k = 3 would have
excluded. That change was necessary and is now closed.

**Detection is at the segmentation ceiling.** Of 43 FN nodes: 1 segmentation
miss, **0 solver misses**, 42 CTC non-split matcher misses. The 318 `ns_nodes`
are 6.82 % of the GT, which is the fragment-fusion floor measured on
01_train_t10_green at this seg (6.90 %) — no ILP setting reaches it.

**Everything else is linking.** LNK 0.555, and of the 961 FN edges with both
endpoints matched, **942 were candidates the ILP rejected**. The rejected correct
edges are the long ones and they lose to shorter wrong ones:

| over GT edges | TP | FN (correct, rejected) | substitute actually picked |
|---|---|---|---|
| `drift_dist` mean (um) | 3.06 | 6.51 | 5.68 out / 5.40 in |
| edge cost mean | | -1916 | -1977 out / -2001 in |

So the cost is doing what it is told; the *feature* is wrong — after flow
correction the wrong neighbour is closer than the right one. No reweighting fixes
that, which is exactly why the weight sweep is flat.

**The flow is the lever.** GT drift analysis, same flow for every run:

| | 01_train_t10_green | 01_train_t30 |
|---|---|---|
| raw GT displacement, mean (um) | 1.788 | 4.713 |
| flow-corrected residual, mean | 1.080 | 3.708 |
| residual / raw | 0.604 | **0.787** |
| flow magnitude, mean | 1.336 | 2.803 |

`flow_base` removes 40 % of the displacement at 10 s and only 21 % at 30 s, and
its magnitude undershoots the true displacement by ~40 % (2.80 vs 4.71 um). Two
suspects, both consequences of the frame interval:

- **`frame_averaging = 3`** is a centered 3-frame window over the flow field, so
  it now smooths **90 s** of motion where t10 smoothed 30 s.
- **`levels = 3` / `winsize = 15`** against a median GT displacement of 9.0 px in
  xy (p99 34 px) here, versus 3.2 px (p99 11) at t10.

### Next: GPU flow variants (handed to Jennifer — the sandbox cannot bsub)

`bash scratch_configs/submit_flow_variants_nc281_hrt_01_train_t30.sh` submits
three `gpu_a100` jobs, a 2x2 minus one corner over those two suspects:
`flow_fa1` (`frame_averaging` 1), `flow_l4w25` (`levels` 4, `winsize` 25 /
`[5, 25, 25]`), `flow_l4w25_fa1` (both). Configs
`scratch_configs/opticalflow/NC281-high-resT/01_train_t30/flow_{fa1,l4w25,l4w25_fa1}.toml`.
Then one tracking sweep over `flow_result` at `base`'s cost parameters
(`flow_result` is not a protected key), scored the same way; each new flow is a
new graph-cache key, so ~20 min of graph build per run against a ~30 s solve.

Not yet touched, in rough priority order after the flow: the flat node cost
(`cohesion_constant`, saturated at t10 but candidate `cohesion` here is
0.955 / 0.115 against 0.977 / 0.082, so it may not be), and `spot_sigma` below
1.0, which on t10_green cut fused fragments 243 -> 63 and would move the 6.8 %
non-split floor that currently caps DET.

#### Ranking for this dataset (Jennifer, 2026-11-11): TE, then AOGM, then FN nodes

> **RULE 2026-11-12 (Jennifer): ALWAYS evaluate this dataset with the POINT matcher**
> — every method, every run, MHAT and competitors alike: `matcher = "point"`,
> `point_threshold = 5.0` (um), `gt_tracks` = `gt/manual`, **no `gt_seg`**,
> `metrics = ["basic", "f1_aogm", "track_overlap"]`, `eval_name = "manual_point5"`.
> Template: `Y:\jennifer\mhat\scratch_configs\evaluation\NC281-high-resT\01_train_t30_point_*.toml`.
>
> Why: TrackMate's 3D result has no segmentation, so it can only be point-matched,
> and a head-to-head figure must use one matcher for every bar. 5 um, not NC281's
> 10: GT nuclei here are ~5.4 um equivalent-sphere diameter (xy extent 3.7, z 11.2)
> and the median nearest-neighbor spacing is 6.1 um — 80 % of nuclei have a
> neighbor within 10 um, so 10 would be ambiguous.
>
> **Every CTC-matcher number in this log (B1–B17) is superseded for selection
> purposes**; the CTC evals stay on disk as records. Under the point matcher the
> FN-node floor below is no longer 43: the point matcher is one-to-one, so a
> CTC non-split becomes an FN node (r18: CTC `fn_nodes` 43 + `ns` 328 → point FN
> 387). **The floor has to be re-derived under the point matcher** (FN-node
> diagnostic with `[diagnostics]` enabled) before the floor rule can be applied again.

> **AMENDED 2026-11-12 (Jennifer): FN nodes are a FLOOR, not a tie-break.** A run is
> only *eligible* if its `fn_nodes` is at the detection floor set by the
> segmentation and the matcher — **43** on this dataset at seg `otsu_ss1.0_os1.0`
> (B1's decomposition: 1 segmentation miss, 0 solver misses, 42 CTC non-split
> matcher misses). A run that adds solver-caused detection misses above that floor
> is disqualified however good its TE. Among eligible runs, rank TE, then AOGM.
>
> Why: the original order was set when `fn_nodes` was invariant at 43, so the third
> criterion never bound and the ordering was never tested against a conflict. B16
> produced one — SSVM fits at weak regularization reach TE 0.54103 by dropping
> detections (`fn_nodes` 43 -> 79), which the literal rule would have selected,
> accepting a near-doubling of missed cells for +0.019 TE. **The floor is
> seg-dependent**: it must be re-derived from the FN-node diagnostic whenever the
> segmentation changes, not carried over as the literal number 43.

`target_effectiveness` is the primary metric, AOGM breaks ties, FN nodes break those.
This overrides the general AOGM / `track_fractions` / Division F1 default in CLAUDE.md
for `01_train_t30` and it **changes B1's winner**:

| run | TE | AOGM | fn_n | TF | purity | TRA | LNK |
|---|---|---|---|---|---|---|---|
| **`dw150`** | **0.4944** | 5011.5 | 43 | 0.5651 | 0.5641 | 0.9059 | 0.5554 |
| `base` | 0.4921 | 5016.5 | 43 | 0.5606 | 0.5432 | 0.9058 | 0.5546 |
| `dw100` | 0.4917 | 5013.5 | 43 | 0.5614 | 0.5462 | 0.9059 | 0.5551 |
| `dw100c2000` | 0.4899 | **5005.5** | 43 | 0.5621 | 0.5659 | 0.9060 | 0.5563 |
| `dw050` | 0.4865 | 5133.0 | 43 | 0.5474 | 0.5243 | 0.9036 | 0.5371 |

`dw150` sits at the **top edge** of the swept `drift_weight` range, so on TE the drift
axis is not bracketed above. The whole spread is 0.0079 TE on identical node counts,
though, so this is not worth a round on its own — re-check it once the flow is settled,
since a better flow changes the `drift_dist` distribution the weight acts on.

### B2 — `max_children`, 5 single-run sweeps (requests `t30mc{03,05,08,12,20}_20261111-203303`)

Jennifer's point: B1 raised k 3 -> 15 to buy back candidate links, but B1's error is
almost entirely *wrong links chosen over the right one* (942 of 961 FN edges were
rejected candidates), so a 5x bigger candidate edge set may be handing the solver more
ways to be wrong. Both effects rise with k and the optimum need not be at either end.

`max_children` is in `launch_sweep.py`'s `PROTECTED_KEYS` and the watcher policy forbids
`allow_protected`, so it cannot be a `[runs.overrides]` entry. Setting it in `[base]` is
permitted, so each value went in as its own single-run sweep: specs
`scratch_configs/sweeps/t30mc{03,05,08,12,20}_nc281_hrt_01_train_t30.toml`, runs at
`tracking/sweeps/t30mc<k>/runs/mc<k>`. **k = 15 is `t30base1/runs/base`**, which carries
exactly the same cost parameters, so the six points compare directly.

Costs are held **fixed** at `base` (drift 87 / -2471) across all k on purpose: re-deriving
the drift scale per k would confound k with the cost scale, and B1 showed the drift axis
is flat. Each k is a separate graph-cache key, so each run pays a fresh ~20 min graph
build against a ~30 s solve.

Hypothesis: "TE is non-monotone in `max_children`, peaking somewhere in 5-12 — below it
true links are not candidates (k = 3 leaves 430 of 4436 out), above it the extra wrong
candidates cost more than the recovered right ones. FN nodes stay at 43 throughout,
because `max_children` touches only candidate edges."

Reading it: FN nodes should be flat (if not, something other than edges changed);
`fn_edge` split into rejected-vs-never-candidate from each run's `fn_edges_report.txt` is
the mechanism — "never candidate" must fall with k while "ILP rejected" rises.

#### B2 results — k = 15 survives, and the trade-off is real but bracketed

Ranked TE -> AOGM -> FN nodes. `cand_edg` is the candidate edge count; `never` /
`rejected` split the FN edges whose endpoints both matched, from
`fn_edges_report.txt`.

| k | TE | AOGM | fn_n | TF | purity | TRA | LNK | fn_edg | fp_edg | ns | cand_edg | never | rejected | tp_edg |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 3 | 0.4159 | 5578.5 | 43 | 0.4894 | 0.5865 | 0.8952 | 0.4754 | 1849 | 717 | 325 | 14520 | 676 | 617 | 3077 |
| 5 | 0.4556 | 5193.5 | 43 | 0.5334 | 0.5408 | 0.9025 | 0.5280 | 1657 | 655 | 318 | 23709 | 285 | 802 | 3283 |
| 8 | 0.4817 | 5093.5 | 43 | 0.5537 | 0.5368 | 0.9044 | 0.5431 | 1599 | 642 | 318 | 37134 | 109 | 905 | 3356 |
| 12 | 0.4921 | 5022.5 | 43 | 0.5599 | 0.5456 | 0.9057 | 0.5537 | 1567 | 619 | 318 | 53569 | 30 | 932 | 3408 |
| **15** | **0.4921** | **5016.5** | 43 | 0.5606 | 0.5432 | 0.9058 | 0.5546 | 1565 | 616 | 318 | 64708 | 19 | 942 | 3409 |
| 20 | 0.4865 | 5032.5 | 43 | 0.5558 | 0.5405 | 0.9055 | 0.5522 | 1571 | 623 | 318 | 81045 | 9 | 957 | 3404 |

**Verdict: supported in mechanism, and the operating point is confirmed at 15.** TE
rises steeply to a plateau at k = 12-15 and then falls at 20, so the optimum is
**interior and bracketed** — k = 15 is no longer an inference from the GT rank
analysis, it is measured. k = 12 and 15 tie on TE to six decimals (0.492110) and
AOGM breaks it for 15 (5016.5 vs 5022.5); treat 12-15 as one plateau.

The predicted trade-off is exactly visible and both halves are monotone:

- **never-candidate FN edges fall 676 -> 9** as k goes 3 -> 20.
- **ILP-rejected FN edges rise 617 -> 957** over the same range.

Between k = 12 and 15 the two cancel (11 fewer never-candidate, 10 more rejected;
TP edges 3408 -> 3409), which is the plateau; past 15 the rejected term wins and TE
turns over. So the worry that a 5x candidate set buys more wrong links is correct in
kind — it just does not dominate until beyond 15, and the cost of k = 3 is far larger
(TE -0.076, AOGM +562) than anything the extra candidates cost.

Secondary observations:

- **FN nodes are 43 at every k**, as predicted — `max_children` touches only candidate
  edges. `ns_nodes` is the one exception, 325 at k = 3 against 318 everywhere else: with
  edges that scarce the solver picks a few different merge-tree nodes. Detection is
  otherwise untouched, which re-confirms it is seg-limited, not solver-limited.
- **`track_purity` is highest at k = 3 (0.5865)** while every other metric is worst there.
  Short, sparse tracks are purer by construction; do not read purity on its own here.
- Candidate edges scale almost linearly with k (14520 -> 81045), and the solve stays
  ~30 s at every k, so the cost of a k point is the ~20 min graph build, not the ILP.

**`max_children = 15` stays** as the operating point. This axis is closed unless the new
flow changes the drift feature enough to move the knee — worth one re-check at k = 12 and
20 on the winning flow, not a full re-sweep.

### B3 — the three new flows (request `t30flow1_20261111-211450`)

All three GPU flow runs finished cleanly (390-700 s, ~2 GB each, `completed = true`
on both the 2d and 3d store, `channel_order` markers present so none takes the
legacy x-first read path, trailing zero placeholder frame intact).

**Pre-screened on GT-edge drift residual before spending graph builds.** The
residual `|pos_u + flow(u) - pos_v|` over the 4436 GT edges is exactly the
`drift_dist` the ILP pays for, so it ranks flows in ~a minute each against ~20 min
of graph build plus a solve. Script `logs/nc281_hrt_t30/score_flows_gt_drift.py`,
output `logs/nc281_hrt_t30/flow_gt_drift.txt`. Raw displacement 4.7131 um for all:

| flow | residual | res median | res std | flow mag | res/raw |
|---|---|---|---|---|---|
| **`flow_l4w25_fa1`** | **3.3056** | **2.1092** | 3.3733 | 3.2987 | **0.7014** |
| `flow_fa1` | 3.4866 | 2.2183 | 3.6823 | 3.4775 | 0.7398 |
| `flow_l4w25` | 3.5354 | 2.6500 | 3.1013 | 2.7779 | 0.7501 |
| `flow_base` (B1) | 3.7082 | 2.8233 | 3.2730 | 2.8027 | 0.7868 |

- **Both levers help and they stack**: dropping `frame_averaging` alone buys
  0.22 um, `levels 4 / winsize 25` alone 0.17, both together 0.40. Neither is
  redundant, which fits them acting on different failure modes (temporal
  over-smoothing vs. displacement too large for the pyramid).
- **`frame_averaging` is the bigger lever and works by not cancelling motion**:
  the `fa1` variants are the ones whose flow *magnitude* rises (2.80 -> 3.30/3.48,
  against a true displacement of 4.71), i.e. averaging a centered 90 s window was
  destroying real signal, as predicted.
- **`l4w25` alone lowers the residual at essentially unchanged magnitude** (2.78)
  and gives the lowest residual *std* (3.10) -- it makes the field smoother and
  better conditioned rather than larger.
- **Still short of 10 s.** `01_train_t10_green` sits at res/raw 0.604; the best
  variant here is 0.7014. Some of that gap is irreducible (a 30 s step has more
  genuinely unpredictable motion), but it is not yet clear how much.

All three go to tracking, at `t30base1` `base` costs and `max_children = 15`
exactly, so `t30base1/runs/base` is the fourth (flow_base) point and needs no
re-run. Runs at `tracking/sweeps/t30flow1/runs/{fa1,l4w25,l4w25_fa1}`.

The drift weight is deliberately **not** re-derived per flow -- that would
confound the flow with the cost scale. Re-check it on the winner afterwards; a
better flow changes the `drift_dist` distribution the weight acts on, and B1's
`dw150` was already unbracketed above on TE.

Hypothesis: "TE improves with the GT drift residual, so the order is
`l4w25_fa1` > `fa1` > `l4w25` > `flow_base`. FN nodes stay at 43 (the flow does
not change the candidate node set), `ns_nodes` stays 318, and the gain shows up as
ILP-rejected FN edges falling while never-candidate edges stay ~19."

#### B3 results — hypothesis FALSIFIED; only `l4w25` helps, and `frame_averaging` matters

Ranked TE -> AOGM -> FN nodes. `resid` / `res std` are the GT drift residual stats
from the pre-screen. `never` / `rejected` split the FN edges with both endpoints
matched.

| flow | resid | res std | TE | AOGM | fn_n | TF | purity | TRA | LNK | fn_edg | fp_edg | ns | never | rejected | tp_edg |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **`flow_l4w25`** | 3.5354 | **3.1013** | **0.4930** | **4963.0** | 43 | 0.5591 | 0.5516 | 0.9068 | 0.5627 | 1544 | 594 | 318 | 19 | 920 | 3431 |
| `flow_base` | 3.7082 | 3.2730 | 0.4921 | 5016.5 | 43 | 0.5606 | 0.5432 | 0.9058 | 0.5546 | 1565 | 616 | 318 | 19 | 942 | 3409 |
| `flow_l4w25_fa1` | **3.3056** | 3.3733 | 0.4860 | 5053.5 | 43 | 0.5521 | 0.5397 | 0.9051 | 0.5491 | 1579 | 632 | 318 | 19 | 967 | 3384 |
| `flow_fa1` | 3.4866 | 3.6823 | 0.4556 | 5254.0 | 43 | 0.5359 | 0.5112 | 0.9013 | 0.5189 | 1662 | 708 | 318 | 19 | 1049 | 3302 |

**The pre-screen ranked on the wrong statistic.** TE is *anti*-correlated with the
GT drift residual *mean*: `flow_l4w25_fa1` has the best mean (3.3056) and is worse
than base, `flow_fa1` beats base on mean and is by far the worst run. But TE is
**monotone in the residual _std_** across all four flows (3.1013 -> 3.2730 ->
3.3733 -> 3.6823 against TE 0.4930 -> 0.4921 -> 0.4860 -> 0.4556), with no
inversions.

That fits B1's diagnosis. The error is wrong links beating right ones, which is a
question of *discrimination* — whether the flow separates the correct successor
from its neighbours — not of average accuracy on the correct edge. A flow can lower
its mean error on true GT edges while also pulling wrong candidates closer, and the
spread is what reports that. **Screen future flows on residual std (or directly on
the TP-vs-FN `drift_dist` gap), not on the mean.** Four points with a perfect rank
correlation is suggestive, not established; re-check it on the next flow batch.

- **`frame_averaging = 3` is right after all, and the reasoning behind dropping it
  was wrong.** Removing it does raise the flow magnitude toward the true
  displacement (2.80 -> 3.30/3.48 against 4.71), i.e. the 90 s window really was
  cancelling motion — but the averaging is also suppressing noise, and the noise
  costs more than the bias. `fa1` alone is catastrophic (TE -0.0365, AOGM +238,
  rejected FN edges 942 -> 1049), and adding `fa1` on top of `l4w25` takes
  0.4930 -> 0.4860. Keep `frame_averaging = 3`.
- **`levels 4 / winsize 25` is a real but small win**: TE +0.0009, AOGM -53.5,
  TP edges 3409 -> 3431, rejected FN edges 942 -> 920, fp_edges 616 -> 594, and
  TRA/LNK both improve. It is the only variant that lowered the residual *std*.
  Note TF is marginally *worse* (0.5606 -> 0.5591) while TE, purity and AOGM all
  improve, so this is near the resolution of the comparison on TF.
- **Predictions that held:** FN nodes 43, `ns_nodes` 318 and never-candidate FN
  edges 19 in every run — the flow does not touch the candidate node set, and the
  KDTree that builds candidate edges runs on raw centroids, so candidate edges stay
  64708 throughout. Every difference here is the solver choosing differently.

**Operating point moves to `flow_l4w25`** (TE 0.4930 / AOGM 4963.0), replacing
`flow_base`. The gain is small; the useful result is the direction — pyramid depth
and window size help, temporal smoothing must stay.

Next, in order: re-check `drift_weight` on `flow_l4w25` (B1's `dw150` was
unbracketed above on TE, and the drift distribution has changed), then push
`levels`/`winsize` further since 4 / 25 was the only point tried and is not
bracketed, then `spot_sigma` below 1.0 for the 6.8 % non-split floor that caps DET.

### 2026-11-12 — the pre-screen, validated against B3's four measured points

B3 said to screen future flows on the residual *std* rather than its mean, on four
points, and flagged that as suggestive rather than established. Before spending
another GPU batch, the claim was checked against a second, more direct measure of
the same thing.

**Discrimination screen** (`logs/nc281_hrt_t30/score_flows_rank.py`): move every GT
node by the flow the tracker would read (mean over its GT segment, as
`nodes_from_segmentation` does) and rank all next-frame GT nodes by distance from
that predicted position. `top-1` is the share where the true successor comes out
nearest — exactly the comparison B1 found the solver losing. It is a *ceiling*
(the real candidate pool is denser), but it is comparable across flows and costs
about a minute each.

| flow | measured TE | top-1 % | top-3 % | mean rank | residual | res std |
|---|---|---|---|---|---|---|
| `flow_l4w25` | **0.4930** | **78.70** | **94.05** | **1.493** | 3.5354 | **3.1013** |
| `flow_base` | 0.4921 | 76.26 | 93.33 | 1.570 | 3.7082 | 3.2730 |
| `flow_l4w25_fa1` | 0.4860 | 76.83 | 93.06 | 1.563 | **3.3056** | 3.3733 |
| `flow_fa1` | 0.4556 | 74.55 | 91.77 | 1.663 | 3.4866 | 3.6823 |

- **The std story holds and the mechanism is confirmed.** `l4w25` is best and
  `fa1` worst on *every* discrimination statistic, which is the same ordering TE
  gives and the opposite of what the residual mean gives.
- **Residual std and `top-3` reproduce the measured TE order with no inversions;
  `top-1` and mean rank invert the `base` / `l4w25_fa1` pair** (76.26 vs 76.83
  against TE 0.4921 vs 0.4860). So screen on residual std with `top-3` as the
  corroborating measure, and do not read either below ~1 point of separation —
  that pair is 0.006 TE apart, which is not noise, so `top-1` genuinely mis-ranks
  it rather than merely tying.
- Median rank is 1 for all four flows, so the discrimination differences live
  entirely in the tail — a minority of cells whose correct successor is not the
  nearest, which is where the 942 rejected FN edges come from.

### Next: flow batch 2 — bracketing `levels` / `winsize` above (handed to Jennifer)

`levels 4 / winsize 25` is still the only point tried on the axis that worked, and
it moved both levers at once. Three arms, each pushing one lever and then both,
with `frame_averaging = 3` throughout:

| run | `levels` | `winsize` (2d / 3d) | |
|---|---|---|---|
| `flow_l5w25` | 5 | 25 / `[5, 25, 25]` | pyramid depth alone |
| `flow_l4w35` | 4 | 35 / `[5, 35, 35]` | window size alone |
| `flow_l5w35` | 5 | 35 / `[5, 35, 35]` | both |

`bash scratch_configs/submit_flow_variants2_nc281_hrt_01_train_t30.sh` (three
`gpu_a100` jobs; configs
`scratch_configs/opticalflow/NC281-high-resT/01_train_t30/flow_{l5w25,l4w35,l5w35}.toml`,
each diffing against `flow_l4w25` in `levels`/`winsize` and `exp_uid` only).

**Caveat on the two `levels = 5` arms:** at `pyr_scale` 0.5 / `poly_n` 3 the 3D
pyramid needs 22 z-slices (`min_size_for_farneback_3d`) and the volume has 20, so
`opticalflow.py` edge-pads 2. That is far from the padded >= real condition it
warns about, but the outermost planes' `vz` is replicated — check the job log.
`levels = 6` would need 43 and is out of the question, so depth is bracketed by
the data at 5.

Then screen (both scripts above), and only afterwards the tracking sweep, spec
`scratch_configs/sweeps/t30flow2_nc281_hrt_01_train_t30.toml` (dry-run clean,
`sweep_id = "t30flow2"`). Its `[base]` carries `flow_l4w25` with `t30base1`
`base` costs and `max_children = 15`, so the incumbent is
`sweeps/t30flow1/runs/l4w25` and is not re-run; pass both manifests to
`collect_sweep.py` together. Trim the spec to whatever survives the screen.

Hypothesis: "TE is non-monotone in both levers — past some depth and window the
field is smoothed across neighboring cells, which lowers the mean residual but
raises its std and lowers `top-3`, the same signature `fa1` showed from the other
direction. Expect at most one of the three to beat `l4w25`, and expect the
discrimination screen to say which before any tracking runs."

Unchanged after this, in order: re-check `drift_weight` on the winning flow
(B1's `dw150` was unbracketed above on TE), the flat node cost
(`cohesion_constant`; candidate `cohesion` is 0.955 / 0.115 here against
0.977 / 0.082 at t10, so it may not be saturated), then `spot_sigma` below 1.0
for the 6.8 % non-split floor that caps DET.

### 2026-11-12 (cont.) — Jennifer: the flow is blurrier than a nucleus

Observation from the `flow_l4w25` field in the viewer: a ~20 px nucleus produces a
flow structure several times that wide, so where nuclei sit closer together than
the footprint their fields blend and each node's sampled flow is pulled toward its
neighbor's motion. That is the same failure B1 and B3 described from the metric
side — wrong links beating right ones — so it was measured directly.

#### How wide is the footprint?

`logs/nc281_hrt_t30/flow_spatial_support.py`: for GT nuclei with no other GT node
within 120 px in-plane (|dz| <= 3), the in-plane flow is averaged in 5 px annuli
around the centroid, projected onto that nucleus's own flow direction and
normalized to the core (r < 8 px) value, then averaged over nuclei.

| flow | r @ 0.5 | r @ 0.25 | footprint diameter @ 0.5 |
|---|---|---|---|
| `flow_base` (winsize 15) | 11.3 px | 14.1 px | **22.5 px** |
| `flow_l4w25` (winsize 25) | 15.5 px | 17.8 px | **30.9 px** |

Against a ~20 px nucleus (9.2 um). Both decay to ~0 by 40 px, so a single
nucleus's field is not a 100 px plateau — but at this width, nuclei 30-60 px apart
merge into one continuous structure, which is what reads as a large blob. n = 23
isolated nuclei, so indicative only, and by construction it cannot say anything
about what happens *between* two close nuclei. **`l4w25` is measurably the
blurrier flow**, so B3's winner bought its gain on the cost side of this lever.

#### Crowding is where all the error is

`logs/nc281_hrt_t30/flow_rank_by_density.py` splits the top-1 rate by the in-plane
distance to the nearest other GT node in the same frame (|dz| <= 3), the geometry
over which the in-plane fields blend:

| flow | all | <30 px | 30-45 | 45-60 | 60-90 | >=90 |
|---|---|---|---|---|---|---|
| `flow_base` | 76.26 | 73.19 | 91.67 | 95.31 | 98.70 | 100.00 |
| **`flow_l4w25`** | **78.70** | **75.73** | **96.08** | 95.31 | 99.35 | 100.00 |
| `flow_l4w25_fa1` | 76.83 | 73.65 | 94.61 | 95.31 | 99.35 | 100.00 |
| `flow_fa1` | 74.55 | 71.31 | 90.20 | 95.31 | 98.05 | 100.00 |
| n (GT edges) | 4436 | **3845** | 204 | 64 | 154 | 169 |

- **87 % of GT edges have a neighbor inside the footprint** (3845 of 4436 within
  30 px). Crowding is not an edge case on this volume, it is the normal condition,
  and it carries essentially all of the error: top-1 ~75 % in that bin against
  95-100 % beyond 45 px, flat across flows. Every one of the 942 rejected FN edges
  is in the first bin.
- **But blur is not yet the binding cost at winsize 25**: the blurrier flow wins
  the crowded bin as well (75.73 vs 73.19). The reason this does **not** settle the
  question is that `base` and `l4w25` differ in `levels` (3 vs 4) *and* `winsize`
  (15 vs 25), so sharpness is confounded with range — `base` may lose the crowded
  bin only because its shallower pyramid cannot follow the motion at all.
  **Deep pyramid with a small window has never been run.**
- The `45-60` bin is 95.31 % in every flow (61 of 64 edges), i.e. identical
  predictions; nothing distinguishes flows at that separation.

#### Batch 3: separating resolution from range

Range is set by pyramid depth (each level halves the displacement to be
explained), resolution by `winsize` and `poly_n`. They are independent, so a deep
pyramid with a small window is both long-range and sharp. Four arms, varying the
`[2d]` section only — per `_component_sources` the in-plane flow comes entirely
from the 2D field and the 3D field supplies only `vz`, so the blur in question is
a 2D-arm property, and holding `[3d]` at `flow_l4w25` verbatim makes each arm a
single-factor change against the incumbent:

| run | `pyr_scale` | `levels` | `winsize` | |
|---|---|---|---|---|
| `flow_w15` | 0.5 | 4 | 15 | incumbent range, `base`'s window — breaks the confound |
| `flow_w9` | 0.5 | 4 | 9 | brackets the window below |
| `flow_p8l11w15` | 0.8 | 11 | 15 | fine pyramid, same total range |
| `flow_p8l11w9` | 0.8 | 11 | 9 | fine pyramid, sharpest |

The fine-pyramid arms reach the same total range (34 px p99 -> 2.9 px at the
coarsest) in many small steps instead of three big ones, so each level only
corrects a small increment and a small window suffices throughout.
**`pyr_scale = 0.8` also removes the z constraint**: its z pyramid sticks at 2,
above the `poly_n = 3` pad, so it needs no padding at any depth, where 0.5 caps
`levels` at 5 on a 20-slice volume. If a 2D arm wins, the 3D arm can follow.

`bash scratch_configs/submit_flow_variants3_nc281_hrt_01_train_t30.sh` (four
`gpu_a100` jobs, independent of batch 2 — batch 2 pushes `winsize` up and is the
other half of the same bracket, so they can run together).

Hypothesis: "`flow_w15` beats `flow_base` in the <30 px bin at equal `winsize`,
which would show `base`'s crowded-bin deficit was lost range, not sharpness. If
`flow_w15` also beats `flow_l4w25` there, blur is a real cost at winsize 25 and
the fine-pyramid arms should win outright; if `l4w25` still wins at equal depth,
the window is averaging over genuinely useful signal and the blur is the price of
following the motion, which closes the axis."

Screen on the `<30 px` column of `flow_rank_by_density.py` (3845 edges, the bin
that carries every rejected FN edge), with residual std and `top-3` as the overall
screen from B4. The residual mean is not a screen.

#### B5 results — the blur is real, sharpening it is not the fix

All seven new flows finished cleanly. Screens over all 4436 GT edges; `<30 px` is
the crowding bin that carries every rejected FN edge (3845 edges).

| flow | `pyr`/`lv`/`win` | footprint | resid | res std | top-1 | top-3 | **<30 px** |
|---|---|---|---|---|---|---|---|
| **`flow_l4w25`** | 0.5 / 4 / 25 | 30.9 px | 3.5354 | **3.1013** | **78.70** | 94.05 | **75.73** |
| `flow_l4w35` | 0.5 / 4 / 35 | 39.5 px | 3.5377 | 3.1207 | 78.31 | **94.34** | 75.27 |
| `flow_l5w25` | 0.5 / 5 / 25 | 30.9 px | 3.5816 | 3.1505 | 78.09 | 94.14 | 75.01 |
| `flow_w15` | 0.5 / 4 / 15 | 22.6 px | 3.5631 | 3.1056 | 77.64 | 93.96 | 74.54 |
| `flow_l5w35` | 0.5 / 5 / 35 | 39.5 px | 3.5965 | 3.1478 | 77.57 | 93.94 | 74.38 |
| `flow_p8l11w15` | 0.8 / 11 / 15 | 22.6 px | 3.6989 | 3.3292 | 76.87 | 93.55 | 73.73 |
| `flow_base` | 0.5 / 3 / 15 | 22.5 px | 3.7082 | 3.2730 | 76.26 | 93.33 | 73.19 |
| `flow_w9` | 0.5 / 4 / 9 | 19.6 px | 3.7233 | 3.1642 | 75.09 | 93.03 | 71.68 |
| `flow_p8l11w9` | 0.8 / 11 / 9 | 19.6 px | 3.9581 | 3.6758 | 74.10 | 92.45 | 70.61 |

**Verdict: falsified, and the mechanism is now separated from the remedy.**

- **The footprint is set by `winsize` alone** and the sharpening worked: 19.6 px at
  `winsize` 9, below the ~20 px nucleus. Pyramid depth does not blur — the fine
  pyramid has the same footprint as the coarse one at matched `winsize`.
- **Sharper is monotonically worse, including in the crowded bin** the sharpening
  was for: 75.73 (w25) > 74.54 (w15) > 71.68 (w9) at fixed depth. The hypothesis
  predicted the reverse.
- **The range half of the prediction held**: `flow_w15` beats `flow_base` at
  identical `winsize` (74.54 vs 73.19 crowded, 77.64 vs 76.26 overall), so part of
  `base`'s deficit was lost range. Equalizing range does **not** make the sharp
  window competitive, so B3's gain was both levers, with the window the larger one.
- **`winsize` is bracketed both ways with the optimum at 25**: 15 and 35 are each
  marginally worse, 9 clearly worse. Axis closed.
- **The fine pyramid is mildly harmful, not neutral.** `p8l11w15` is below `w15` on
  every statistic (resid 3.6989 vs 3.5631, std 3.3292 vs 3.1056), and `p8l11w9`
  below `w9`. Many small warp steps accumulate error rather than refining.
- Reading: the window is not blending two *distinct* motions. With 87 % of nuclei
  having a neighbor inside the footprint, those neighbors largely move *together*,
  so a wider window suppresses noise in the per-nucleus estimate faster than it
  imports a competing motion — the "contamination" is mostly signal. That is also
  why B3's gain survived into the crowded bin.

#### `levels > 4` is inert in the 2D arm at `pyr_scale` 0.5 — a config trap

`flow_l4w25` and `flow_l5w25` have **bit-identical 2D flow** (likewise
`l4w35`/`l5w35`), while their 3D flow differs. Tested directly on a real
preprocessed frame pair: at `pyr_scale` 0.5 on 512 px, `cv2.calcOpticalFlowFarneback`
stops changing after **4 levels** (OpenCV's `min_size = 32`: 512 -> 256 -> 128 ->
64 -> 32, the next would be 16); at `pyr_scale` 0.8 it keeps changing to **12**.

So the in-plane range cannot be extended past `levels` 4 at `pyr_scale` 0.5 at all,
and the two `levels = 5` arms differ from their `levels = 4` counterparts **only in
`vz`** — where they are slightly worse (top-1 78.09 vs 78.70, 77.57 vs 78.31),
consistent with the 2 edge-replicated z-slices the batch-2 header warned about.
**`levels = 5` is therefore strictly bad here: no in-plane effect, worse `vz`.**
The cap is `min(Y, X) * pyr_scale^k >= 32`; `pyr_scale` 0.8 was the only route to
more in-plane depth, and it does not pay.

#### B6 — two confirmatory tracking runs

The screens are validated against measured TE on B3's four flows only, and the
mean-residual screen already failed once, so the axis is not closed on a proxy
alone. Spec `scratch_configs/sweeps/t30flow2_nc281_hrt_01_train_t30.toml` (dry-run
clean), `[base]` = `flow_l4w25` at `t30base1` `base` costs, k = 15:

- **`l4w35`** — the screen calls it a near-tie (top-1 78.31 vs 78.70 and crowded-bin
  75.27 vs 75.73, but top-3 94.34 vs 94.05 and mean rank 1.487 vs 1.493), so it
  could go either way on TE.
- **`w15`** — best of the sharpening direction; if TE lands below the incumbent the
  resolution axis is closed with confidence.

Skipped deliberately: `l5w25`/`l5w35` (in-plane no-op plus harmful `vz`), `w9` and
both `p8l11` arms (below the incumbent on every statistic). The incumbent
`sweeps/t30flow1/runs/l4w25` is not re-run; pass both manifests to
`collect_sweep.py` together.

**`flow_l4w25` stays the operating point** unless B6 overturns it. After B6, the
queue is unchanged: `drift_weight` re-check on the winning flow, then the flat node
cost, then `spot_sigma` below 1.0.

### 2026-11-12 (cont.) — B7: the donut, and why sharpening lost

Jennifer, looking at `flow_w9`: annuli around nuclei where the flow points in all
directions — higher resolution bought with lower accuracy. Her point: if the
quality of a sharp flow can be fixed, the resolution may still win.

**This exposed a real flaw in B5's footprint measurement.** `flow_spatial_support.py`
projects each vector onto the nucleus's own flow direction, so a *divergent*
annulus and an *empty* one both read as ~0 — "decays to 0 by 40 px" could not
distinguish them. New `logs/nc281_hrt_t30/flow_coherence.py` measures the vector-sum
ratio `|mean(v)| / mean(|v|)` instead: 1.0 = all aligned, 0 = cancelling, so a donut
is `mean(|v|)` staying up while `|mean(v)|` collapses.

Radial, isolated nuclei, coherence ratio:

| flow | r=12 | r=18 | r=28 | r=38 | r=48 |
|---|---|---|---|---|---|
| `flow_l4w25` | 0.99 | 0.95 | 0.94 | **0.84** | 0.61 |
| `flow_w15` | 0.97 | 0.93 | 0.84 | 0.70 | 0.52 |
| `flow_base` | 0.92 | 0.90 | 0.80 | 0.62 | 0.49 |
| `flow_w9` | 0.91 | 0.85 | 0.73 | **0.42** | 0.37 |

`w9`'s speed stays at 0.18 px at r = 38 while its coherent component is 0.08 —
the donut, confirmed, and worst at the smallest window.

**Within the GT segment — what `nodes_from_segmentation` actually averages:**

| flow | coherence | p25 | `|mean v|` (px) | `mean|v|` |
|---|---|---|---|---|
| **`flow_l4w25`** | **0.9578** | **0.8436** | **4.950** | 5.628 |
| `flow_w15` | 0.9531 | 0.8250 | 4.784 | 5.577 |
| `flow_base` | 0.9535 | 0.8245 | 4.638 | 5.422 |
| `flow_w9` | 0.9247 | 0.7588 | 4.604 | 5.519 |

- **`w9` is incoherent inside the nucleus itself**, not merely in the halo: its
  vectors partially cancel, so at similar raw speed (5.52 vs 5.63) it yields the
  shortest coherent displacement (4.60 vs 4.95).
- **`|mean v|` reproduces the measured top-1 ordering exactly** (4.950 / 4.784 /
  4.638 / 4.604 against 78.70 / 77.64 / 76.26 / 75.09). So what the window buys is
  a longer, cleaner segment-mean drift vector — **B5's "sharper is worse" was a
  noise effect, not a resolution one, and Jennifer's hypothesis stands.**

#### AHE ruled out as the cause

`enhance_contrast_AHE` calls `equalize_adapthist` with a hardcoded
`kernel_size=[8, 8]` — an 8 px contextual region where skimage's default for a
512 px frame is 64, i.e. equalization at almost exactly `winsize` 9's scale. Tested
on CPU over 4 frame pairs x 20 planes (`ahe_vs_winsize_cpu.py`), within-segment
coherence at `winsize` 9: kernel 8 **0.9306**, 16 0.9072, 32 0.9089, 64 0.9184,
none 0.9275. **The current kernel is the best of them**, and disabling AHE costs
`|mean v|` 7.78 -> 5.60 px against a true ~9 px median displacement, so AHE is
recovering real motion. Not the donut's source; no reason to expose the kernel.

**Caveat on that script: it is not a pipeline proxy.** It computes raw per-pair
flow, and without `frame_averaging` + EMA the `|mean v|` vs `winsize` relationship
*inverts* (7.78 -> 6.79 px falling with winsize, against 4.60 -> 4.95 rising in the
pipeline). It can rank settings that all get identical treatment, such as the AHE
kernels above. It must not be used to rank window or quality changes.

#### Batch 4: differentiation scale vs integration scale

`poly_n` / `poly_sigma` set the neighborhood of the local quadratic fit; `winsize`
sets the neighborhood the displacement equations are averaged over. Raising
`poly_n` should cut noise *without* widening the averaging window — quality at high
resolution, which is what B5 never tried. Four arms, `[2d]` only, `[3d]` held at
`flow_l4w25` verbatim:

| run | `winsize` | `poly_n` / `poly_sigma` | `iterations` | |
|---|---|---|---|---|
| `flow_w9_p7` | 9 | 7 / 1.5 | 8 | sharpest; `winsize` barely exceeds `poly_n` |
| `flow_w15_p7` | 15 | 7 / 1.5 | 8 | likeliest winner |
| `flow_w25_p7` | 25 | 7 / 1.5 | 8 | **control** at the incumbent window |
| `flow_w15_p7_it20` | 15 | 7 / 1.5 | 20 | + refinement passes |

**The `w25_p7` control is what makes this interpretable**: if `poly_n` 7 helps there
too, it is a general quality lever and the real comparison becomes clean-sharp vs
clean-blurry; if it only helps the small windows, noise was indeed what sank B5.

`bash scratch_configs/submit_flow_variants4_nc281_hrt_01_train_t30.sh`.

Hypothesis: "`poly_n` 7 raises within-segment coherence at every `winsize`, and
lifts `winsize` 15 above the incumbent on `|mean v|` and the <30 px crowding bin.
If `w25_p7` gains as much as `w15_p7`, the window optimum stays at 25 and B5's
bracket holds at better quality; if the gain is concentrated at 9 and 15, the
optimum moves down."

Screen order: within-segment `|mean v|` and coherence, then the <30 px bin, then
residual std / top-3. Track only what beats `flow_l4w25`.

#### B7 results — quality improves, discrimination does not; the flow axis closes

All four arms' 2D stores scored (3D deliberately not computed for the later arms;
`vz` borrowed from `flow_l4w25`, whose `[3d]` config they share — verified exact:
every batch-3 arm with a verbatim `[3d]` section has **bit-identical** 3D flow).

| flow | `win` | `poly_n` | `iters` | coher | `|mean v|` | `mean|v|` | top-1 | **<30 px** |
|---|---|---|---|---|---|---|---|---|
| **`flow_l4w25`** | 25 | 5 | 8 | 0.9578 | **4.950** | 5.628 | **78.70** | **75.73** |
| `flow_w25_p7` | 25 | 7 | 8 | **0.9597** | 4.808 | 5.520 | 78.36 | 75.37 |
| `flow_w15` | 15 | 5 | 8 | 0.9531 | 4.784 | 5.577 | 77.64 | 74.54 |
| `flow_w15_p7` | 15 | 7 | 8 | 0.9520 | 4.687 | 5.477 | 77.32 | 74.28 |
| `flow_w15_p7_it20` | 15 | 7 | 20 | 0.9506 | 4.814 | **5.664** | 76.74 | 73.63 |
| `flow_w9` | 9 | 5 | 8 | 0.9247 | 4.604 | 5.519 | 75.09 | 71.68 |
| `flow_w9_p7` | 9 | 7 | 8 | 0.9239 | 4.464 | 5.424 | 74.75 | 71.34 |

**`poly_n` 7 fixes the donut and that does not help.** Radial coherence ratio at
r = 38 px improves at every window — w25 0.84 -> 0.93, w15 0.70 -> 0.90,
w9 0.42 -> 0.61 — yet the crowding bin falls uniformly by 0.26-0.36. The reason is
*how* it cleans: radial `mean|v|` at r = 38-58 drops 0.15/0.10/0.08/0.07 ->
0.10/0.06/0.04/0.03 at winsize 25, i.e. a larger derivative neighborhood smooths
incoherent vectors toward zero rather than aligning them. The coherence ratio rises
because the competition vanishes; the coherent displacement the tracker consumes
gets shorter. **Noise and signal live at the same spatial scale here, so
suppressing one suppresses the other.**

**The `w25_p7` control settles the interpretation**: `poly_n` 7's effect is the
same sign and size at all three windows, so it is a general smoothing lever and not
a rescue for small windows. The window ordering is untouched inside both `poly_n`
families, 25 > 15 > 9.

**`iterations` 20 is the worst arm at its window** (73.63 vs `w15`'s 74.54). It
inflates magnitude rather than refining direction: core radial `mean|v|` 5.83 vs
4.34 at `w15_p7`, within-segment `mean|v|` the highest of all seven at 5.664, while
coherence is the lowest of the winsize-15 arms. Overshoot pushes the corrected
position past the true successor.

**Correction to B7's screening claim.** `|mean v|` ordered the first six flows with
no inversions, which looked like a usable screen -- `it20` breaks it: 2nd-highest
`|mean v|` (4.814) but 3rd-worst crowding bin (73.63), because magnitude that
overshoots is as harmful as magnitude that falls short. **No cheap proxy has
survived contact with a new arm**: the residual mean failed in B3, `top-1` inverted
a pair in B4, coherence inverted here, `|mean v|` inverted on `it20`. The
crowding-bin top-1 is itself ~1 min per flow, so screen on it directly and stop
looking for something cheaper.

**The flow axis is closed.** `frame_averaging` (B3), `levels` and `pyr_scale`
(B5, plus the OpenCV 32 px cap), `winsize` (B5, bracketed both ways), the AHE
kernel (B7 CPU screen) and now `poly_n` / `iterations` have all been measured, and
**`flow_l4w25` wins every one**. Its TE 0.4930 / AOGM 4963.0 stands as the
operating point. Nothing from batches 3 or 4 goes to tracking.

Queue is therefore unchanged and back to where B3 left it: `drift_weight` re-check
on `flow_l4w25` (B1's `dw150` was unbracketed above on TE), then the flat node cost
(`cohesion_constant`; candidate `cohesion` 0.955 / 0.115 here against 0.977 / 0.082
at t10), then `spot_sigma` below 1.0 for the 6.8 % non-split floor capping DET.
B6's two confirmatory tracking runs (`l4w35`, `w15`) are still worth running to
check the screen against TE in this region.

Note on method, scoped to these arms: exploratory flow arms were submitted 2D-only
(`do_3d = false`, legal on a 3D movie -- `opticalflow.py` only raises for
`do_3d = true` on 2D data). Every in-plane screen uses the 2D field alone, and the
rank screens take `--flow3d=<uid>` to borrow `vz`. A 2D-only flow **cannot be
tracked** on 3D data, so a winner needs a full 2D+3D re-run first. This does not
apply if the 3D flow itself is ever the thing being swept.

### B8 — `drift_weight` on `flow_l4w25` (request `t30dw1_20261112-170134`, submitted)

Spec `scratch_configs/sweeps/t30dw1_nc281_hrt_01_train_t30.toml`, five runs at
`tracking/sweeps/t30dw1/runs/dw{120,150,200,250,300}`. B1 left this axis
unbracketed above on TE (`dw150` won at the top edge of the swept range), and the
flow has since moved to `flow_l4w25`, so it is re-checked on the final flow.

`drift_dist` on the `l4w25` candidate graph, read from
`graph_cache/9ec33567d1688823.pkl`: **mean 13.6775, std 8.2703**, median 11.8145,
p99 34.2858 um over 64708 edges — essentially unchanged from `flow_base`
(13.639 / 8.263), because candidate edges are built on **raw** centroids and only
the flow correction differs. B1's convention therefore transfers exactly: hold the
edge cost mean at -1284 and vary only the slope,
`constant = -1284 - weight * 13.6775`.

| weight | constant | cost std | |
|---|---|---|---|
| 87 | -2471 | 719 | incumbent, `sweeps/t30flow1/runs/l4w25`, not re-run |
| 120 | -2925 | 992 | |
| 150 | -3335 | 1241 | B1's TE winner, previously unbracketed |
| 200 | -4019 | 1654 | |
| 250 | -4703 | 2068 | |
| 300 | -5387 | 2481 | |

All five share the incumbent's seg, flow and `max_children`, so they hit the
existing candidate-graph cache: ~30 s solve each, no ~20 min graph build. Collect
with both manifests (`t30flow1` and `t30dw1`) so it is one table.

Hypothesis: "TE turns over inside 120-300, bracketing the axis above. FN nodes stay
at 43 and `ns_nodes` at 318 throughout, since the weight touches only edge costs;
the signature of too much weight is `fp_edges` falling while `fn_edges` rises as
long edges become unaffordable."

#### B8 results — the drift weight is worth more than the entire flow campaign

Ranked TE -> AOGM -> FN nodes. Weight 87 is the incumbent
`sweeps/t30flow1/runs/l4w25`.

| run | weight | TE | AOGM | TF | purity | TRA | LNK | fn_n | fn_edg | fp_edg |
|---|---|---|---|---|---|---|---|---|---|---|
| **`dw300`** | 300 | **0.50631** | **4846.0** | 0.5732 | **0.6037** | 0.9090 | 0.5810 | 43 | 1510 | **523** |
| `dw150` | 150 | **0.50631** | 4889.0 | 0.5754 | 0.5832 | 0.9082 | 0.5738 | 43 | 1520 | 556 |
| `dw250` | 250 | 0.50564 | **4846.0** | 0.5729 | 0.5993 | 0.9090 | 0.5810 | 43 | **1508** | 526 |
| `dw200` | 200 | 0.50496 | 4860.0 | 0.5714 | 0.5905 | 0.9087 | 0.5789 | 43 | 1510 | 537 |
| `dw120` | 120 | 0.50090 | 4909.5 | 0.5691 | 0.5649 | 0.9078 | 0.5707 | 43 | 1525 | 569 |
| `l4w25` | 87 | 0.49301 | 4963.0 | 0.5591 | 0.5516 | 0.9068 | 0.5627 | 43 | 1544 | 594 |

- **87 -> 150 is +0.0133 TE and 74 AOGM.** For scale, B3's best flow variant —
  the yield of four GPU batches and nine flow builds — was +0.0009 TE and 53.5
  AOGM. **B1's conclusion that "the drift cost scale is a non-issue, flat over the
  whole range that matters" was wrong**, and wrong for a specific reason: B1 swept
  87-150 and read the 0.0079 TE spread as noise, when the range simply ended where
  the gain begins. A flat interior is not evidence of a flat axis when the winner
  sits on the boundary.
- **The expected failure signature did not appear.** The hypothesis predicted
  `fp_edges` falling while `fn_edges` rose as long edges priced themselves out.
  **Both fell monotonically** (594 -> 523 and 1544 -> 1508): a steeper slope
  separates long-wrong from short-right without suppressing correct long edges,
  because the constant compensates. Nothing here marks the turn.
- **`fn_nodes` is 43 at every weight**, as predicted — the weight touches only edge
  costs. `ns_nodes` moves 318 -> 319 at weight >= 200, which is the solver picking
  one different merge-tree node.
- **`dw150` and `dw300` have identical TE to 8 decimals** (0.50631199) while AOGM,
  `fn_edges` and `fp_edges` all differ, so the solutions differ and the per-track
  matched fractions coincide. The whole 150-300 span is 0.0013 TE, at the
  resolution of solution degeneracy — **do not read that ordering as structure**.
  AOGM is the metric with a clean monotone trend here (4963 -> 4846).
- `track_purity` rises monotonically with weight (0.5516 -> 0.6037), the clearest
  single trend in the table.

**Still unbracketed above on both TE and AOGM**, hence B9.

### B9 — bracketing `drift_weight` above (request `t30dw2_20261112-170606`, submitted)

Spec `scratch_configs/sweeps/t30dw2_nc281_hrt_01_train_t30.toml`, four runs at
`tracking/sweeps/t30dw2/runs/dw{400,500,700,1000}`, same convention (cost mean held
at -1284, `constant = -1284 - weight * 13.6775`), deliberately overshooting to 1000
to find where over-weighting bites.

| weight | constant | cost std |
|---|---|---|
| 400 | -6755 | 3308 |
| 500 | -8123 | 4135 |
| 700 | -10858 | 5789 |
| 1000 | -14962 | 8270 |

Cache hits again, ~30 s per solve. Collect the `t30flow1`, `t30dw1` and `t30dw2`
manifests together.

Hypothesis: "TE turns over below 1000 and the axis brackets. The turn shows up as
`fn_edges` finally rising while `fp_edges` keeps falling — the signature B8 did not
produce — because at some slope the constant can no longer keep genuinely long
correct edges affordable. `fn_nodes` stays 43 throughout."

#### B9 results — the axis brackets, but the two metrics disagree

| weight | 87 | 120 | 150 | 200 | 250 | 300 | 400 | 500 | 700 | 1000 |
|---|---|---|---|---|---|---|---|---|---|---|
| TE | 0.49301 | 0.50090 | 0.50631 | 0.50496 | 0.50564 | 0.50631 | 0.50473 | **0.50699** | 0.50518 | 0.50293 |
| AOGM | 4963.0 | 4909.5 | 4889.0 | 4860.0 | **4846.0** | **4846.0** | 4865.5 | 4854.0 | 4874.0 | 4876.5 |
| `fn_edges` | 1544 | 1525 | 1520 | 1510 | **1508** | 1510 | 1523 | 1522 | 1532 | 1535 |
| `fp_edges` | 594 | 569 | 556 | 537 | 526 | 523 | 523 | **513** | 518 | 516 |
| purity | 0.5516 | 0.5649 | 0.5832 | 0.5905 | 0.5993 | 0.6037 | 0.6092 | 0.6195 | 0.6188 | **0.6197** |

`fn_nodes` is 43 at every weight and `ns_nodes` is 318-319, as predicted — the
weight touches only edge costs.

- **Both winners are now interior**: TE at 500, AOGM at 250-300. The axis is
  bracketed; weight 1000 is clearly past useful (TE 0.50293, the worst above 120).
- **The B9 hypothesis is half-confirmed.** The predicted turn did arrive and it
  does show as `fn_edges` rising (1508 at 250 -> 1535 at 1000) while `fp_edges`
  keeps falling (523 -> 516) — exactly the signature B8 failed to produce. But TE
  turned over well before 1000 and not cleanly.
- **TE does not form a curve.** Over 150-1000 it oscillates inside a 0.004 band
  (150 high, 200 dip, 300 high, 400 dip, 500 high, 700 dip), while AOGM traces a
  clean shallow basin. The runs are deterministic — identical cached graph, Gurobi
  — so this is **genuine discrete sensitivity of the ILP solution to the weight,
  not run-to-run noise**. The practical consequence is that the argmax of TE over a
  coarse grid is not trustworthy on its own: `dw500` beats `dw300` by 0.0007 TE
  while losing 8 AOGM.
- **`track_purity` and `fp_edges` improve monotonically well past the TE optimum**
  (purity 0.5516 -> 0.6197, `fp_edges` 594 -> 513), so a high weight buys precision
  at the cost of recall. TE is the metric that balances them, and it says the trade
  stops paying somewhere around 300-500.

### B10 — filling in around the optimum (request `t30dw3_20261112-170835`)

`scratch_configs/sweeps/t30dw3_nc281_hrt_01_train_t30.toml`, weights 350 / 450 /
550 / 600 (constants -6071 / -7439 / -8807 / -9490), same cost-mean convention,
cache hits. Fills the 300-400 gap and both sides of the TE peak.

Hypothesis: "`dw500` is a single-point spike, not a plateau — 450, 550 and 600 will
land near 0.5050, below `dw500`'s 0.50699, and the defensible operating point is
then the AOGM basin at 250-300 rather than the TE argmax. If instead 450-600 all
sit near 0.5070, the plateau is real and the operating point moves to ~500."

#### B10 + B11 results — the axis is a STAIRCASE, and the optimum is a real plateau

B10 (350/450/550/600) made `dw500` look like a single-point spike: 450 -> 0.50428,
500 -> 0.50699, 550 -> 0.50541, with 450 and 550 both below `dw300`. B11 stepped
finely around it (475/490/510/525) to test whether it was a knife edge.

| weight | 450 | 475 | **490** | **500** | **510** | **525** | 550 | 600 |
|---|---|---|---|---|---|---|---|---|
| TE | 0.50428 | 0.50361 | **0.50699** | **0.50699** | **0.50699** | **0.50699** | 0.50541 | 0.50586 |
| AOGM | 4865.5 | 4865.0 | **4854.0** | **4854.0** | **4854.0** | **4854.0** | 4863.0 | 4860.5 |

**Verdict: knife-edge hypothesis falsified.** `dw490`, `dw500`, `dw510` and `dw525`
are **identical on every metric** (TE, AOGM, TF, purity, TRA, LNK, `fn_edges` 1522,
`fp_edges` 513) — the ILP returns the *same solution* across that whole span, which
is at least 35 weight units wide, bounded by different solutions at 475 and 550.

**This explains the apparent jaggedness of the whole axis.** The ILP solution is
*piecewise constant* in `drift_weight`, flipping at thresholds, so TE vs weight is a
staircase of distinct solutions rather than a curve. What looked like noise over
150-700 is a sequence of genuinely different optima, each stable over an interval.
Two consequences:

- A coarse grid can land anywhere on a step, so **neighbouring grid points
  disagreeing is not evidence of noise** -- it means a step boundary lies between
  them. B10's reading of `dw500` as a spike was wrong for exactly this reason: 450
  and 550 sit on *different steps*, not on the shoulders of a peak.
- Conversely, identical metrics at adjacent weights is the signature of one step,
  and is the right robustness test for an operating point.

Note `dw250` and `dw300` share AOGM 4846.0 but differ in TE, `fn_edges` and
`fp_edges`, so they are **different** solutions that coincidentally tie on AOGM --
not one step.

#### Operating point: `drift_weight = 500`, `drift_constant = -8123`

Chosen on this dataset's rule (TE -> AOGM -> FN nodes) and robust: the TE optimum
0.50699 holds unchanged over 490-525, so it survives a +-5 % perturbation of the
weight. It concedes 8 AOGM to the 250-300 basin (4854 vs 4846, 0.16 %), which the
ranking rule resolves in TE's favour.

**Total gain over the B3 operating point (weight 87): TE 0.49301 -> 0.50699
(+0.0140) and AOGM 4963.0 -> 4854.0 (-109).** For scale, the entire flow campaign
(batches 3 and 4, nine flow variants, two GPU batches) yielded +0.0009 TE and
-53.5 AOGM. **One ILP weight was worth ~15x the flow work.**

#### Axis exhausted — 18 weights, 87 to 1000

`fn_nodes` is 43 at every single weight and `ns_nodes` 318-319, confirming
throughout that `drift_weight` touches only edge costs; detection stays at the
segmentation ceiling. `track_purity` and `fp_edges` improve monotonically well past
the TE optimum (0.5516 -> 0.6197, 594 -> 513), so high weight buys precision at the
cost of recall and TE is what adjudicates. Weight 1000 is clearly past useful.

**Not swept, and the natural next lever: the edge cost MEAN.** Every round from B1
through B11 held it at -1284, inherited from the t10 operating point, and varied
only the slope. That is now the obvious untested direction on this cost, but it is a
different axis and was deliberately left alone here.

**Also worth a re-check, cheaply:** `max_children` was bracketed in B2 at weight 87
on `flow_base` (optimum 12-15). Both the flow and the weight have moved a long way
since, and k interacts with the drift cost directly -- it decides which edges are
candidates at all. One run each at k = 12 and k = 20 at the new operating point
would confirm 15 still holds. Each is a fresh graph-cache key, so ~20 min per run.

#### B12 results — the inherited cost mean was already right; the drift cost closes

At `drift_weight = 500`, varying only `drift_constant` (area and intensity costs are
**off** on this dataset — the solver logs "Skipping area cost" / "Skipping intensity
cost" — and the three edge constants are degenerate, so `drift_constant` alone is
the offset).

| run | constant | cost mean | in cost std | TE | AOGM | purity | fn_edg | fp_edg |
|---|---|---|---|---|---|---|---|---|
| **`dw500`** | -8123 | **-1284** | **-0.311** | **0.50699** | 4854.0 | 0.6195 | 1522 | 513 |
| `cm3700` | -10539 | -3700 | -0.895 | 0.50609 | 4856.0 | 0.5885 | 1508 | 536 |
| `cm2500` | -9339 | -2500 | -0.605 | 0.50586 | 4850.0 | 0.6011 | 1510 | 527 |
| `cm5000` | -11839 | -5000 | -1.209 | 0.50383 | 4909.5 | 0.5739 | 1525 | 564 |
| `cm600` | -7439 | -600 | -0.145 | 0.50068 | 4893.0 | 0.6166 | 1542 | 522 |
| `cm7000` | -13839 | -7000 | -1.693 | 0.49369 | 4948.5 | 0.5524 | 1537 | 585 |

- **Nothing beat the inherited -1284**, and it is interior (-600 worse above, -2500
  worse below), so the t10 value was already correct and the axis is bracketed.
- **Huh7's edge-cost depth does not transfer.** `cm3700` sits exactly at Huh7's
  hand-tuned -0.895 edge-std, the depth that explained Huh7's SSVM linking deficit,
  and it *loses* 0.0009 TE here. That heuristic is dataset-specific, not a rule.
- `fn_nodes` is 43 at every mean, as everywhere else on this dataset.
- Going deeper does lower `fn_edges` (1522 -> 1508 at -3700) but raises `fp_edges`
  (513 -> 536), and TE prices that trade as not worth taking.

**The drift cost is now fully explored** — slope over 18 values (B8-B11) and mean
over 6 (B12) — and the operating point stands at `drift_weight = 500`,
`drift_constant = -8123`, TE 0.50699 / AOGM 4854.0.

### B13 — SSVM regularizer calibration (prepared, needs a bsub)

Config `scratch_configs/ssvm/NC281-high-resT/01_train_t30/ssvm_regsweep.toml`,
submit script `scratch_configs/submit_ssvm_regsweep_nc281_hrt_01_train_t30.sh`.

`ssvm_reg` is not portable: on Huh7 the 0.1 default was the entire apparent SSVM
deficit (TRA 0.9508 / LNK 0.8707 at 0.1 vs 0.9653 / 0.9746 on the 0.0261-0.0147
plateau), so it is calibrated per dataset before any SSVM result here means
anything. 19-value twelfth-decade grid, 0.1 down to 0.00316, ranked on
`target_effectiveness` (the script's default and this dataset's metric). Fits land
in `<D>/ssvm/sweeps/t30regsweep/`.

- **One job by design** — `sweep_ssvm_reg.py` builds the graph, GT and
  candidate<->GT overlaps once and reuses them across the grid. It therefore
  **cannot go through the sweep watcher**, which only accepts `launch_sweep` specs,
  so it is a hand-over script. The job chains fit -> `run_evals.py` -> `--collect`.
- **`ablate_curvature = true` is required, not optional.** The fit path adds every
  cost not excluded by its `ablate_*` flag, and this graph has **893,875 edge pairs
  through a node** at `max_children = 15` — 4.3x the 208k that already made a single
  Huh7 loss-augmented solve exceed 10 min. Curvature is off in the operating point
  anyway.
- Inputs are the B11/B12 operating point (seg `otsu_ss1.0_os1.0`, flow
  `flow_l4w25`, `max_children` 15); every cost weight/constant is 0, since the fit
  learns them and those keys only declare which features exist.
- **Area and intensity are ON for this fit** (Jennifer, 2026-11-12), to learn
  whether they carry usable signal; they are off in the tracking operating point.
  No config change was needed: under `force_all` the fit includes every cost whose
  `ablate_*` flag is unset, so the `*_weight = 0.0` lines are placeholders the fit
  overwrites, and `area_diff` / `intensity_diff` already exist on all 64,708
  candidate edges regardless of whether their cost is active. The config now says so
  explicitly, because those zeros read as "off" to anyone who does not know the
  `force_all` semantics.
- **Pre-read on whether they can discriminate** (repo screen: `std/mean` < 0.3
  discriminates poorly), from the cached candidate graph:

  | attribute | mean | std | std/mean | weight for cost std 1000 |
  |---|---|---|---|---|
  | `intensity_diff` | 37.97 | 31.35 | **0.826** | 32 |
  | `area_diff` | 0.643 | 0.484 | **0.753** | 2067 |
  | `drift_dist` | 13.68 | 8.27 | 0.605 | 121 |
  | `adhesion` | 0.760 | 0.351 | 0.461 | 2852 |
  | `cohesion` | 0.955 | 0.115 | **0.121** | 8675 |

  Area and intensity both have *more* spread than drift, so they clear the screen
  comfortably. Spread is necessary and not sufficient — it says the feature varies,
  not that it varies in a way that separates correct links from wrong ones, which is
  what the learned weights will answer. **Judge the fit's output by
  weight x attribute std (the cost std), not by the raw weights.**
- **Incidental: `cohesion` fails the same screen** (std/mean 0.121, median exactly
  1.0 — most candidates are fragments) yet is one of only two active costs in the
  operating point. At weight -500 its raw cost std is **58 against drift's 4135**,
  ~70x weaker; the `num_leaves` scaling lifts that somewhat but not to parity. The
  node cost may be doing very little work here, which is directly testable by zeroing
  it and is already queued as "the flat node cost".
- Config validated as far as is possible without running: `check_gt_amount_config`
  passes, `resolve_inputs` resolves, all five input paths exist, and
  `selection_metric` is a recognized key. Note the fit path does **not** run
  `validate_tracking_config`, which is why `ssvm_*` / `gt_tracks` / `gt_seg` are
  legal here; this config uses the current `z_flow_min_confidence` keys rather than
  the retired `z_flow_conf_threshold` that Huh7's converted config still carries.

### B14 — `max_children` re-checked at the new operating point: the optimum MOVED

Two single-run sweeps (`t30mcr12`, `t30mcr20`) at drift 500 / -8123 on
`flow_l4w25`; k = 15 is `sweeps/t30dw2/runs/dw500`, not re-run. Costs held fixed
across k as in B2, so k is not confounded with the cost scale.

| run | k | TE | AOGM | TF | purity | TRA | LNK | fn_n | ns | fn_edg | fp_edg |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **`mc20`** | 20 | **0.50992** | 4859.0 | **0.5760** | **0.6221** | 0.9088 | 0.5791 | 43 | 319 | 1524 | 515 |
| `mc15` | 15 | 0.50699 | **4854.0** | 0.5744 | 0.6195 | 0.9089 | 0.5798 | 43 | 319 | 1522 | 513 |
| `mc12` | 12 | 0.50586 | **4854.0** | 0.5734 | 0.6197 | 0.9089 | 0.5798 | 43 | 319 | 1522 | 513 |

**The k optimum is not where B2 left it.** At weight 87 on `flow_base`, B2 measured
k = 20 as *worse* than 15 (TE 0.4865 vs 0.4921) and closed the axis at 12-15. At
weight 500 on `flow_l4w25`, k = 20 is *better* (+0.0029 TE over 15). B2's mechanism
explains it: extra candidates buy back never-candidate true links while handing the
solver more ways to be wrong, and a 5.7x stronger drift slope prices wrong long
edges far higher, so the solver can now afford a candidate set that previously hurt
it. **This is a worked example of why a closed axis reopens when an interacting
parameter moves a long way** — B2's conclusion was correct for its operating point
and wrong for this one.

- `fn_nodes` 43 and `ns_nodes` 319 at every k, as in B2 — k touches only candidate
  edges, detection stays at the segmentation ceiling.
- `mc12` and `mc15` share AOGM (4854.0), `fn_edges` (1522) and `fp_edges` (513) but
  differ in TE, TF and purity, so the solutions differ in *which* edges are chosen,
  not how many.
- AOGM mildly prefers 15 (4854.0 vs 4859.0) while TE prefers 20; the ranking rule
  resolves that in TE's favour, and the TE gap (0.0029) is well outside the
  degeneracy band seen on the drift axis (~0.001).

### B15 — bracketing `max_children` above (requests `t30mcr25_20261112-184236`, `t30mcr30_20261112-184238`)

k = 20 sits at the top edge of {12, 15, 20}, so the re-check is unfinished.
`scratch_configs/sweeps/t30mcr{25,30}_nc281_hrt_01_train_t30.toml`, same held costs.
Candidate edges grow about linearly with k (64708 at 15, ~81k at 20), so ~120k at
30; the solve stays ~30 s but each k is a fresh graph-cache key, ~20 min of build.

Hypothesis: "TE turns over by k = 30. The B2 trade still governs, just at a higher
balance point, so never-candidate FN edges keep falling while ILP-rejected ones keep
rising; `fn_nodes` stays 43. If TE is still climbing at 30, the candidate set is no
longer the binding constraint at this drift weight and the axis should be left wide
rather than pushed further, since graph build time grows with k."

#### B15 results — `max_children` saturates; operating point moves to k = 25

| run | k | cand. edges | TE | AOGM | TF | purity | fn_n | fn_edg | fp_edg |
|---|---|---|---|---|---|---|---|---|---|
| **`mc25`** | 25 | 94433 | **0.51014** | **4853.5** | 0.5761 | 0.6202 | 43 | 1521 | 514 |
| `mc30` | 30 | 105410 | **0.51014** | **4853.5** | 0.5761 | 0.6202 | 43 | 1521 | 514 |
| `mc20` | 20 | 81045 | 0.50992 | 4859.0 | 0.5760 | **0.6221** | 43 | 1524 | 515 |
| `mc15` | 15 | 64708 | 0.50699 | 4854.0 | 0.5744 | 0.6195 | 43 | 1522 | 513 |
| `mc12` | 12 | ~53600 | 0.50586 | 4854.0 | 0.5734 | 0.6197 | 43 | 1522 | 513 |

**k = 25 and k = 30 return the identical solution** — every metric and both edge
counts match exactly — so the ~11,000 extra candidate edges between them change
nothing. The axis is **exhausted by saturation rather than by turning over**: at
this drift weight the solver rejects the extra candidates consistently, which is
the expected end state given B1 found only 19 of 4436 GT edges were never
candidates already at k = 15. There is nothing above 25 to find, so k = 40 was not
run.

**Operating point: `max_children = 25`** — identical result to 30 on a 10 % smaller
graph (94433 vs 105410 candidate edges), so it is the cheaper of the two tied
points. Against k = 15 it is +0.0032 TE for ~46 % more candidate edges, i.e. a
longer graph build per run from here on.

`fn_nodes` is 43 at every k from 12 to 30, as in B2 and B14.

**Current operating point for `01_train_t30`** (seg `otsu_ss1.0_os1.0`, flow
`flow_l4w25`): `drift_weight = 500`, `drift_constant = -8123`,
`cohesion_weight = -500`, `cohesion_constant = 450`, adhesion 0,
`appear = disappear = 0`, `max_children = 25`, `max_edge_distance = 35`,
`size_threshold = 0`, `divisions = false`. **TE 0.51014 / AOGM 4853.5**, against the
B3 starting point of TE 0.49301 / AOGM 4963.0 — **+0.0171 TE and -109.5 AOGM in one
session**, almost all of it from the drift weight (+0.0140) and `max_children`
(+0.0032), with the whole flow campaign contributing +0.0009.

**Lesson recorded for the rest of this campaign:** the drift weight moved by 5.7x,
and that reopened `max_children`, an axis B2 had closed. Any axis tuned at weight 87
is potentially stale. Still untouched at the new operating point: the flat node cost
(`cohesion_constant`), `size_threshold`, `max_edge_distance`, and `appear`/
`disappear` — all of which were inherited from t10 or set at the old weight.

#### B13 results — SSVM BEATS hand-tuning once `ssvm_reg` is calibrated

19 fits, all `status = "ok"`, `n_labeled = 69859`. Scored against `gt/manual` with
the CTC matcher, at `max_children = 15`.

| `ssvm_reg` | TE | purity | | `ssvm_reg` | TE | AOGM | purity | fp_edg |
|---|---|---|---|---|---|---|---|---|
| 0.1000 | 0.41659 | 0.7703 | | 0.00681 | 0.51217 | 4826.0 | 0.7015 | 419 |
| 0.0464 | 0.43756 | 0.7321 | | 0.00562 | 0.51195 | 4816.0 | 0.6996 | 429 |
| 0.0316 | 0.45830 | 0.7223 | | 0.00464 | 0.51916 | 4820.5 | 0.6921 | 439 |
| 0.0215 | 0.47904 | 0.7218 | | 0.00383 | 0.51961 | 4803.0 | 0.6928 | 432 |
| 0.0147 | 0.49301 | 0.7167 | | **0.00316** | **0.52187** | 4804.5 | 0.6889 | 433 |
| 0.0100 | 0.50090 | 0.7011 | | hand-tuned k=25 | 0.51014 | 4853.5 | 0.6202 | 514 |

**The best fit dominates the hand-tuned operating point on every metric**: TE
0.52187 vs 0.51014 (+0.0117), AOGM 4804.5 vs 4853.5 (-49), TF 0.5905 vs 0.5761,
purity 0.6889 vs 0.6202 (+0.069), `fn_edges` 1513 vs 1521, `fp_edges` 433 vs 514
(-81). And it does so at **`max_children` 15**, where the hand-tuned point needs 25.
`fn_nodes` is 43 in every fit, as everywhere on this dataset.

- **The 0.1 default is badly over-regularized here too** (TE 0.41659, -0.105 against
  the best fit) — the third dataset after Huh7 and NC281-sparse where it is far from
  right. Treat 0.1 as a placeholder, never a default to run with.
- **This is the first dataset in the project where SSVM beats hand-tuning.** On
  MDA231 the fit lost badly on LNK; on Huh7 calibration brought it to parity on 01
  but it lost linking on held-out 02. Here it wins outright on train. **The held-out
  question is open and matters** — Huh7's lesson is that a fit can match on the
  fitting split and lose linking when transferred.
- **`track_purity` falls monotonically as the regularizer weakens** (0.7703 ->
  0.6889) while TE rises, so the fit trades purity for coverage across the grid —
  yet even its *least* pure fit is far purer than hand-tuning (0.6889 vs 0.6202).
- **Area and intensity:** learned weights are non-zero but roughly an order of
  magnitude below drift throughout (preliminary — see the scaling caveat below).
  Suggestive that neither carries much signal on this dataset, but not yet settled.

**Caveat on reading the learned weights.** structsvm is pinned to the
`scale-features-and-costs` SHA and it is **not verified** whether motile un-scales
the weights before writing `learned_weights.toml`. Until that is checked, the
learned weights must NOT be converted to the hand-tuned cost-std scale (weight x raw
attribute std) or compared with the hand-tuned 4135/58 — the naive conversion gives
drift ~1-3, which is three orders of magnitude off and is more likely an artifact of
the comparison than a real finding. `solve_many_weights.py` solves with learned
weights through `run_tracking.py`'s own path and would settle it in one run.

**Not finished: the winner is at the bottom edge**, with TE monotone all the way down
and no turnover — the same thing the script's `DEFAULT_REGS` comment records
happening on the dataset it was built for.

### B16 — lower extension (prepared, needs a bsub)

`scratch_configs/ssvm/NC281-high-resT/01_train_t30/ssvm_regsweep_lo.toml` plus
`scratch_configs/submit_ssvm_regsweep_lo_nc281_hrt_01_train_t30.sh`. Continues the
twelfth-decade spacing one decade lower: 0.00261 down to 0.000316, i.e. effective
reg 182 down to 22 against 220.8 at the current winner.

**New `regsweep_id` (`t30regsweep_lo`) on purpose:** the token index defines the run
directory, so re-running a different grid under `t30regsweep` would silently repoint
the existing `r00..r18` at different regularizers. The grid is set with
`ssvm_reg_sweep`, which the script reads in preference to `DEFAULT_REGS`, so no code
change is needed.

Hypothesis: "TE turns over inside 0.00261-0.000316, bracketing the optimum. The risk
at these weak regularizers is the bundle method failing to converge within
`ssvm_max_iter = 100`, so check `status` per row and do not select a fit that did
not converge."

#### B16 results — TE brackets at reg 0.000383, but the low-reg fits buy TE with detections

The two sweeps share everything but the grid and `regsweep_id`, so the 31 fits read
as one curve. All report `status = "ok"` — no convergence failures even at the
weakest regularizers.

| token | reg | TE | AOGM | **fn_n** | ns | fn_edg | fp_edg | purity |
|---|---|---|---|---|---|---|---|---|
| `r17` hi | 0.00383 | 0.51961 | **4803.0** | **43** | 327 | 1516 | 432 | 0.6928 |
| `r18` hi | 0.00316 | 0.52187 | 4804.5 | **43** | 328 | 1513 | 433 | 0.6889 |
| `r00` lo | 0.00261 | 0.52096 | 5031.0 | 65 | 329 | 1514 | 437 | 0.6829 |
| `r04` lo | 0.00121 | 0.52818 | 5121.5 | 72 | 339 | 1499 | 434 | 0.6634 |
| `r09` lo | 0.000464 | 0.53922 | 5179.0 | 73 | 352 | 1488 | 434 | 0.6489 |
| **`r10` lo** | 0.000383 | **0.54103** | 5211.0 | 74 | 358 | 1488 | 426 | 0.6439 |
| `r11` lo | 0.000316 | 0.53674 | 5320.5 | 79 | 364 | 1505 | 430 | 0.6378 |
| hand-tuned k=25 | — | 0.51014 | 4853.5 | 43 | 319 | 1521 | 514 | 0.6202 |

**TE brackets**: the optimum is `r10` (reg 0.000383), interior between 0.000464
(0.53922) and 0.000316 (0.53674). The axis is closed on TE.

**But AOGM runs the other way below reg ~0.003, and `fn_nodes` is why.** It rises
**43 -> 79**. That number had been pinned at 43 through every tracking sweep in this
campaign because 43 *is* the floor — B1 decomposed it as 1 segmentation miss, 0
solver misses, 42 CTC non-split matcher misses. So these fits are not sitting on a
ceiling, they are **adding up to 36 solver-caused detection misses**. At AOGM's
weights (10 per FN node, 5 per NS) the extra FN nodes and the NS rise (328 -> 364)
account for the whole ~+400. `fn_edges` meanwhile *falls* (1513 -> 1488): the fit is
trading detections for track continuity, and TE — a per-GT-track matched fraction —
rewards exactly that trade while AOGM punishes it.

**Recommended operating point: reg 0.00383-0.00316 (`r17`/`r18`), not the TE
argmax.** There the fit dominates hand-tuning on *every* axis at once — TE 0.51961
vs 0.51014, AOGM 4803.0 vs 4853.5, purity 0.6928 vs 0.6202, `fp_edges` 432 vs 514 —
with `fn_nodes` still at the 43 floor. `r10` buys +0.019 TE over `r18` for 31 more
missed cells and +406 AOGM.

**This exposes a gap in the ranking rule.** TE -> AOGM -> FN nodes was set
(2026-11-11) when `fn_nodes` was invariant at 43, so the third criterion never bound
and the ordering was never tested against a conflict. Read literally it selects
`r10` and accepts a near-doubling of detection misses. If that is not the intent, the
rule needs a **floor on `fn_nodes`** (e.g. "no solver-added detection misses above
the segmentation ceiling") rather than a tie-break. **Jennifer's call — flagged, not
assumed**, and the recommendation above is held at `r17`/`r18` pending it.

**Still open on the SSVM side:**
- **The fits are on the `max_children` = 15 graph** (64708 edges), because the config
  predates B14/B15 moving the operating point to 25 (94433). That makes the result
  *stronger* — the fit wins from a smaller candidate set — but the fit has not been
  given the better graph. One re-fit at k = 25 at the chosen reg would settle it, and
  it must use `ssvm_reg_normalize = true`: `n_labeled` grows with k, so the same
  `ssvm_reg` is a stronger effective regularizer on the bigger graph.
- **Held-out transfer is untested.** This is the first dataset in the project where
  SSVM beats hand-tuning on the fitting split; Huh7's lesson is that train parity can
  still lose linking on transfer.
- **The learned-weight scaling question** (see B13) is unresolved, so area/intensity
  remain "non-zero but about an order of magnitude below drift" and nothing stronger.

### B17 — SSVM fits on the k = 25 graph (prepared, needs a bsub)

`scratch_configs/ssvm/NC281-high-resT/01_train_t30/ssvm_regsweep_k25.toml` +
`scratch_configs/submit_ssvm_regsweep_k25_nc281_hrt_01_train_t30.sh`.
`regsweep_id = "t30regsweep_k25"` (new id, so the k = 15 runs are not renumbered).

B13/B16 ran at `max_children` = 15 because the config predated B14/B15 moving the
operating point to 25. The fit beat hand-tuning from that smaller candidate set, so
the question is whether the better graph helps it further: k = 25 bought hand-tuning
+0.0032 TE, and the fit was already the more precise of the two (`fp_edges` 432 vs
514), so extra candidates may cost it less than they cost hand-tuning.

**The grid is set in EFFECTIVE-reg terms, not in `ssvm_reg`.** Effective reg is
`ssvm_reg x n_labeled`, and `n_labeled` is labeled nodes + edges: 69859 at k = 15
(5151 + 64708), expected **99584** at k = 25 (5151 + 94433). The same `ssvm_reg`
therefore regularizes ~43 % harder on the bigger graph, and comparing the sweeps at
equal `ssvm_reg` would confound k with regularization strength.

**`ssvm_reg_normalize` does not do this for us.** It appears in `SWEEP_KEYS` but is
only implemented in `run_gt_amount_experiment.py` (stage 2); `sweep_ssvm_reg.py`
reads `ssvm_reg_sweep` / `DEFAULT_REGS` and nothing else, so the normalization is
done by hand in the grid. Worth knowing before anyone reaches for that key in a
stage-1 sweep.

| effective reg | `ssvm_reg` (k=25) | equivalent `ssvm_reg` at k=15 |
|---|---|---|
| 600 | 0.006025 | 0.00859 |
| 500 | 0.005021 | 0.00716 |
| 400 | 0.004017 | 0.00573 |
| 320 | 0.003213 | 0.00458 |
| 260 | 0.002611 | 0.00372 |
| **221** | **0.002219** | **0.00316** |
| 180 | 0.001808 | 0.00258 |
| 150 | 0.001506 | 0.00215 |
| 120 | 0.001205 | 0.00172 |

221 is both the k = 15 winner's effective reg and the point where the FN-node floor
began to bind there, so the grid brackets it on both sides. If the summary's
`n_labeled` is not 99584, recompute the effective values from it before comparing
the sweeps.

Hypothesis: "the FN-node floor binds inside this grid, as it did at k = 15 (43 held
down to effective 221, then 65 at 182). Under the amended ranking rule the winner is
the best-TE fit still at `fn_nodes` = 43, so **read `fn_nodes` per row before TE**.
The extra candidates help the fit more than they helped hand-tuning, so the best
eligible k = 25 fit beats the k = 15 best (TE 0.51961 / AOGM 4803.0) — but if the
floor binds at a *higher* effective reg here, the bigger candidate set is costing
detections and k = 15 stays the better graph for fitting."

---

## 2026-11-12 — MHAT vs HOCT vs TrackMate, point matcher (first evals under the new rule)

Figure spec `Y:\jennifer\mhat\scratch_configs\evaluation\mhat_vs_competitor_nc281_hrt_t30.toml`
→ `<D>/figures/mhat_vs_competitor_nc281_hrt_t30.png` (rendered by
`mhat_vs_competitor_nk_cells.py`). All evals are `manual_point5_basic+f1_aogm+track_overlap_*`.

TrackMate (`tracking/trackmate`, 8.1.6): 3D LoG radius 6 px / threshold 31.3,
uncalibrated (voxel depth 1, so the "sphere" is 6 slices = 16.8 um tall), sparse LAP
linking max 75 px (~ MHAT's 35 um = 76.5 px in xy), no gap closing. Converted by
`trackmate_to_geff.py` (points only; 17 untracked spots dropped). Position check: median
offset to the nearest GT node is ~0 on every axis, so no conversion error; 87 % of its
spots are within 5 um of a GT node (MHAT/HOCT 99.7 %).

| run | TE | AOGM | Det FN | Det FP | Node R | Edge R | TF | purity | (CTC TE / AOGM) |
|---|---|---|---|---|---|---|---|---|---|
| **MHAT SSVM `r18`** | **0.5002** | **6389.0** | 387 | 17 | 0.9170 | 0.7250 | 0.5590 | 0.6620 | 0.5219 / 4804.5 |
| MHAT SSVM `r17` | 0.4973 | 6387.5 | 386 | 17 | 0.9172 | 0.7234 | 0.5571 | 0.6645 | 0.5196 / 4803.0 |
| MHAT hand-tuned `mc25` | 0.4878 | 6449.5 | 377 | 17 | 0.9191 | 0.7184 | 0.5435 | 0.5964 | 0.5101 / 4853.5 |
| HOCT `t30tune1/b4_dt1_tta4` | 0.4624 | 6751.0 | 376 | 17 | 0.9193 | 0.6930 | 0.5065 | 0.5328 | 0.4777 / 5142.0 |
| TrackMate | 0.2809 | 18385.0 | 1292 | 508 | 0.7227 | 0.4202 | 0.3255 | 0.3375 | — |

- **The MHAT ranking survives the switch** (r18 > r17 > mc25 on TE), so `r18` is the
  figure's "Ours". The FN-node floor is not yet re-derived under the point matcher, so
  r18's eligibility is assumed from its CTC result (`fn_nodes` 43), not re-checked.
- **HOCT's tuning sweep (`t30tune1`) was ranked under the CTC matcher**;
  `b4_dt1_tta4` is plotted as instructed, but its CTC runners-up
  (`b4_dt1_tta4_bias07`, TE 0.4806 vs 0.4777) were not re-scored, so it is not
  known to be HOCT's best under the point matcher. The automatic HOCT evals should
  switch to the point config too.
- **Update (Jennifer, same day): the figure's HOCT bar is now `t30tune1/b5_k10`**
  (`n_neighbors` 10, `edge_bias` 0.7, tta 4, `max_delta_t` 1), using HOCT's own
  point eval `manual_basic+f1_aogm+track_overlap_2026-11-12_17-27-08` (same settings:
  point, 5 um, no `gt_seg`): **TE 0.4696, Det FN 376, AOGM 6743.5.** MHAT `r18` still
  leads on TE (+0.031) and AOGM (-354.5); HOCT has 11 fewer FN detections.
- **Caveat for the text:** the GT was seeded from MHAT's `otsu_ss1.0_os1.0`
  segmentation, and HOCT runs on the same fragments, so both sit ~0.08 um from GT
  centroids, while TrackMate's own LoG centroids sit 0.64 um away (median). At a 5 um
  threshold that hardly matters for matching, but it is a home-ground advantage in
  detection that TrackMate doesn't share.

---

## 2026-11-13 — the SSVM reg sweeps re-scored under the point matcher (5 um)

**Both sweeps were evaluated with the CTC matcher.** `ssvm_regsweep.toml` and
`ssvm_regsweep_lo.toml` both set `eval_matcher = "ctc"` /
`eval_metrics = ["ctc", "f1_aogm", "track_overlap"]`, every generated eval config in
both sweeps reads `matcher = "ctc"`, and every eval directory is named
`*_ctc+f1_aogm+track_overlap_*`. So the whole B16 table above — including the
`fn_nodes` 43 -> 79 argument — is CTC-matched. Only 5 of the 31 fits (`r14`-`r18` of
the first sweep) had ever been scored with the point matcher, as one-offs for the
competitor figure; `t30regsweep_lo` had none.

All 31 fits are now scored at point / 5 um, the dataset's matcher since 2026-11-12
(`manual_point5_basic+f1_aogm+track_overlap_2026-11-13_10-*`, 29 new + the 2 existing
reused). Configs in
`scratch_configs/evaluation/t30regsweep_point5/`; no `gt_seg` and diagnostics off,
copied verbatim from the canonical `manual_point5` evals. The solutions were not
refit — only re-scored.

**The `fn_nodes` floor has no counterpart here, as expected.** On `r18` the same
solution reads `fn_nodes` 43 / `ns_nodes` 328 under CTC and `fn_nodes` 387 /
`ns_nodes` 0 under the point matcher: the 42 CTC non-split matcher misses move out of
`ns_nodes` and into the detection count. Dropping the gate follows from the switch.

**But the trade the gate was catching is still there — it just shows up in AOGM.**
Across the 31 fits, as the regularizer weakens, Detection FN rises monotonically
**384 -> 467**, Detection FP falls 16 -> 10 and Edge Recall rises 0.6468 -> 0.7351.
The fit buys track continuity with detections at every step of the grid, exactly as
it did under CTC.

| token | reg | TE (pt) | AOGM | Det FN | Det FP | fn_edg | fp_edg | purity | TE (ctc) |
|---|---|---|---|---|---|---|---|---|---|
| `r11` hi | 0.0121 | 0.47430 | 6446.5 | **384** | 16 | 1295 | 648 | 0.6768 | 0.49820 |
| `r17` hi | 0.00383 | 0.49729 | **6387.5** | 386 | 17 | 1227 | 670 | 0.6645 | 0.51961 |
| `r18` hi | 0.00316 | 0.50023 | 6389.0 | 387 | 17 | 1220 | 672 | 0.6620 | 0.52187 |
| `r07` lo | 0.000681 | 0.51060 | 6860.5 | 437 | 11 | 1195 | 687 | 0.6308 | 0.53291 |
| **`r09` lo** | 0.000464 | **0.51668** | 6942.5 | 446 | 10 | 1187 | 692 | 0.6233 | 0.53922 |
| `r10` lo | 0.000383 | 0.51646 | 6993.5 | 454 | 10 | 1175 | 681 | 0.6171 | **0.54103** |
| `r11` lo | 0.000316 | 0.51465 | 7160.0 | 467 | 10 | 1192 | 692 | 0.6122 | 0.53674 |
| hand-tuned `mc25` | — | 0.48783 | 6449.5 | **377** | 17 | 1249 | 789 | 0.5964 | 0.51014 |

**The matcher switch barely reorders the curve** (Spearman rho = 0.9944 between CTC
and point TE over all 31; the only rank shifts above one step are four rows inside
the flat low-reg plateau). The TE argmax moves one grid step, from `r10` lo (CTC) to
`r09` lo (point) — and `r09`/`r10` differ by 0.00022 TE, which is below the
resolution of this grid. Read as a plateau, the TE optimum is `r07`-`r11` lo
(0.51060-0.51668).

**TE and AOGM still point in opposite directions.** TE argmax is `r09` lo
(AOGM 6942.5); AOGM min is `r17` hi (TE 0.49729). Moving from `r18` hi to `r09` lo
buys **+0.0165 TE for +553.5 AOGM and 59 more missed detections** (387 -> 446).
Under `TE -> AOGM` with the gate dropped, read literally, the winner is **`r09` lo**
(or `r07` lo if the plateau is tie-broken on AOGM, 6860.5). **Jennifer's call —
flagged, not assumed.**

**One correction to B16 under the new matcher.** B16 said `r17`/`r18` dominate
hand-tuning on *every* axis with `fn_nodes` tied at the 43 floor. Point-matched, they
still win TE (0.497/0.500 vs 0.488), AOGM (6387.5/6389.0 vs 6449.5), purity
(0.6645/0.6620 vs 0.5964) and `fp_edges` (670/672 vs 789) — but hand-tuning has
**fewer detection misses than any fit in the grid** (377 vs a best of 384). The CTC
tie was an artifact of the non-split bookkeeping; the point matcher shows a real
9-10 cell detection deficit for the fits.

**Unchanged:** B17 (`t30regsweep_k25`, the k = 25 refit) is still unsubmitted — no
sweep directory and no logs. Its config comment justifies the grid in terms of the
CTC-era FN-node floor, which should be reread before it is launched.

### B17 results — k = 25 buys the fit essentially nothing

Job 155382078, Successfully completed, **28 min** wall (fits + evals + collect), all 9
fits `status = "ok"`. Scored at point / 5 um, so directly comparable to the
2026-11-13 curve above. Summary:
`<D>/ssvm/sweeps/t30regsweep_k25/regsweep_summary.json`.

**`n_labeled` came back 99584, exactly the predicted value**, so the effective-reg
grid is valid as written and no rescaling was needed.

| token | reg | eff | TE | AOGM | Det FN | fn_edg | purity | Edge R |
|---|---|---|---|---|---|---|---|---|
| `r00` | 0.006025 | 600 | 0.48174 | 6436.5 | 385 | 1273 | 0.6714 | 0.7130 |
| `r02` | 0.004017 | 400 | 0.48963 | 6404.5 | 385 | 1245 | 0.6689 | 0.7193 |
| `r03` | 0.003213 | 320 | 0.49617 | 6391.5 | 385 | 1233 | 0.6629 | 0.7220 |
| **`r04`** | 0.002611 | 260 | 0.50023 | **6369.0** | **385** | 1220 | 0.6625 | 0.7250 |
| `r05` | 0.002219 | 221 | 0.49977 | 6374.5 | 386 | 1217 | 0.6638 | 0.7257 |
| `r06` | 0.001808 | 180 | 0.50271 | 6624.5 | 410 | 1219 | 0.6564 | 0.7252 |
| `r07` | 0.001506 | 150 | **0.50586** | 6648.5 | 414 | 1213 | 0.6589 | 0.7266 |
| `r08` | 0.001205 | 120 | 0.50564 | 6710.0 | 420 | 1210 | 0.6455 | 0.7272 |

**At matched effective reg the two graphs are nearly superimposed.** Across the nine
pairs, TE differs by at most 0.005 and mostly by ~0.002, AOGM by ~20, Detection FN by
0-2. At the two exactly matched points: eff 221 gives k25 0.49977 / 6374.5 / 386
against k15 0.50023 / 6389.0 / 387, and eff 150 gives 0.50586 / 6648.5 / 414 against
0.50338 / 6655.0 / 414. **The hypothesis — that the extra candidates would help the
fit more than they helped hand-tuning — is falsified.** The fit does not exploit the
46 % larger candidate set.

**The detection cliff is a property of the effective regularizer, not of the graph.**
Detection FN holds at 385-386 from eff 600 down to 221, then breaks: 410 at 180, 414
at 150, 420 at 120. At k = 15 the same cliff sits in the same place (384-387 down to
eff 221; 412 at 182, 414 at 150, 419 at 124). Two different candidate graphs, the
same breakpoint to within one grid step — which is the strongest evidence yet that
effective reg, not `ssvm_reg`, is the quantity to hold fixed across graphs.

**New best fit under TE -> AOGM: `r04` (eff 260, `ssvm_reg` 0.002611).** It is
strictly better than the previous k = 15 pick on all three axes — TE 0.50023 vs
`r18`'s 0.50023 (equal), AOGM 6369.0 vs 6389.0, Detection FN 385 vs 387 — and beats
the k = 15 AOGM minimum (`r17`, 6387.5 / 0.49729 / 386) on every axis at once. Against
hand-tuned `mc25` (0.48783 / 6449.5 / 377) it wins TE and AOGM and still concedes
8 detections.

**Caveat — the grids do not cover the same range.** k = 15 spans effective 6986 down
to 22; k = 25 only 600 down to 120. The global TE maximum is still the k = 15
`r09` lo (eff 32, TE 0.51668) at AOGM 6942.5 and 446 detection misses, and the k = 25
grid simply never goes there. So **"k25's TE argmax is lower" is grid coverage, not a
result**; at matched eff the curves agree. The weak turnover at `r08` is likewise not
the optimum — at k = 15 TE keeps climbing below eff 120 all the way to ~32. Extending
the k = 25 grid down would find the same thing, and pay the same detection cliff.

**Where this leaves the choice.** TE and AOGM still point in opposite directions, as
they have since B16: within the k = 25 grid, `r07` buys +0.0056 TE over `r04` for
+279.5 AOGM and 29 more missed cells. Nothing in B17 resolves that — it only shows
the graph size is not the lever. Jennifer's call.

### Figure choice (Jennifer, 2026-11-13): the MHAT bar is SSVM `r18` hi

The "Ours" bar in `mhat_vs_competitor_nc281_hrt_t30` stays
**`ssvm/sweeps/t30regsweep/runs/regsweep_r18`** (`ssvm_reg` 0.00316, effective 221,
the k = 15 graph), scored point / 5 um:
**TE 0.50023, AOGM 6389.0, Detection FN 387, purity 0.6620.**

**Rationale: it is an even balance between TE and AOGM, and it beats HOCT on both** —
against `t30tune1/b5_k10` (TE 0.4696, AOGM 6743.5, Det FN 376) that is **+0.031 TE and
-354.5 AOGM**, with HOCT keeping an 11-cell detection advantage.

**It is not the best fit on either metric, and that is accepted.** Across all 40
fits now scored at point / 5 um (19 + 12 at k = 15, 9 at k = 25):

- **TE: rank 15 of 40.** The maximum is 0.51668 (`r09` lo, effective 32), +0.0165 above
  it — but that fit carries AOGM 6942.5 and 446 detection misses.
- **AOGM: rank 4 of 40.** The minimum is 6369.0 (k25 `r04`, effective 260), 20 below it.

**What justifies the pick is that nothing beats it on both at once** — `r18` sits on
the TE/AOGM Pareto front, and every fit with higher TE has worse AOGM. So "not best on
either" is the expected price of refusing to pick a side in a conflict that has been
open since B16, not a sign the selection was sloppy.

**One exception to know about if the figure is ever regenerated: k25 `r04` weakly
dominates it.** The two are near-identical solutions — *bit-identical* TE
(0.5002254283137962), `fn_edges` (1220), `fp_edges` (672), Detection FP (17) and Edge
Recall (0.72498) — differing only in that `r04` detects **2 more cells** (385 vs 387
Det FN), which is the whole of its 20-point AOGM edge, plus a hair more purity
(0.66248 vs 0.66197). `r04` is also on k = 25, the campaign's current tracking
operating point, whereas `r18` is on k = 15. Nothing about the comparison with HOCT
changes either way; `r18` is the choice for now.

---

## 2026-11-13 — `01_train_t10` opens: the 10 s arm of the same movie

`01_train_t10` is the combined (green + red) movie at **10 s/frame, 120 frames**,
and `01_train_t30.zarr[i]` is `01_train_t10.zarr[3i]` voxel for voxel — t30's GT
was made by subsampling *this* dataset's GT, stride 3. So the two are one movie at
two cadences, and the comparison between them is only worth anything if everything
except the cadence is held fixed.

It starts from almost nothing. The dataset carried **only** `gt/`
(`gt/manual`, finalized 2026-11-09: 13 996 nodes / 13 769 edges, `correct_seg.zarr`
labeled by node id), `raw.toml` and `videos/`. Every t10-era pipeline run was on the
split `01_train_t10_green` / `_red` datasets, and the combined movie was never in
`run_nc281_hrt_01_seg_flow.sh`'s `DATASETS` list — so it has no segmentation, no
flow, no tracking. It carries no `DO_NOT_USE_FOR_TRAIN_OPTIMIZATION.md` (those sit
only on the five `*_test_*` dirs, and `01_test_t30`'s text names the t10 train
datasets as permitted).

**Note for later: there is no `01_test_t10`.** The combined-channel test counterpart
exists only as `01_test_t10_green` / `_red` and `01_test_t30`, so this cadence
currently has nothing to hold out. That has to be decided before any t10 number is
quoted as final; it does not block the train work.

### Eval rule (Jennifer, 2026-11-13): identical to `01_train_t30`

`matcher = "point"`, `point_threshold = 5.0` µm, `gt_tracks` = `gt/manual`, **no
`gt_seg`** in the eval, `metrics = ["basic", "f1_aogm", "track_overlap"]`,
`eval_name = "manual_point5"`. **Rank TE, then AOGM.** The 5 µm justification is a
property of the movie, not the cadence — GT nuclei are ~5.4 µm equivalent-sphere
diameter and the median nearest-neighbor spacing is 6.1 µm — so it carries over
unchanged. Recorded in CLAUDE.md's matcher table.

**No FN-node floor** (it was a CTC artifact, dropped 2026-11-13), but **read
Detection FN per row**: at t30 it rose monotonically 384 → 467 across the SSVM reg
grid as edge recall climbed, i.e. the fit buys track continuity with detections at
every step. That trade is Jennifer's call, flagged not assumed.

### What the 3× *shorter* frame interval changes

Re-derived on the GT itself (`logs/nc281_hrt_t30/gt_displacement_and_rank.py`, which
scores both datasets):

| | t10 (10 s, 13 769 edges) | t30 (30 s, 4436 edges) |
|---|---|---|
| GT displacement mean / median / p99 / max (µm) | 1.93 / **1.60** / 7.05 / 20.04 | 4.71 / **4.14** / 15.73 / 25.30 |
| true-successor rank ≤ 1 | **96.29 %** | 66.75 % |
| ≤ 3 | 99.83 % | 90.31 % |
| ≤ 5 | **99.99 %** | 96.98 % |
| ≤ 8 | 100.00 % | 99.12 % |

1. **`max_edge_distance = 35` is not binding** — the largest GT displacement is
   20.04 µm and 99.99 % of edges are inside 20.
2. **`max_children` can come down a long way.** k = 5 reaches 99.99 % here against
   k = 15 for 99.80 % at t30. But that is a *ceiling* — the real candidate pool is
   denser than the GT — and t30 showed it under-reads: its coverage-matched k was 15
   and the measured optimum was **25**, saturating at 25/30. Scaling that ~1.7×
   onto t10's k = 3 coverage point gives ~5, so **k = 5 and k = 8 bracket it**.
   Carrying t30's k = 25 over would be wrong: it exists because 30 s displacement is
   large against the nucleus spacing, which is exactly what changed.

### Phase 0 — segmentation is held IDENTICAL to t30

`otsu_ss1.0_os1.0`, same `exp_uid`, same params (`spot_sigma` = `outline_sigma` = 1.0,
`merge_threshold` 1.0, `smoothing [1,1,1]`, zyx neighborhood). Config
`scratch_configs/segmentation/NC281-high-resT/01_train_t10/otsu_ss1.0_os1.0.toml`
diffs **clean** against the t30 one apart from `raw_path` / `output_dir`.

`spot_sigma` < 1.0 stays an open item and is deliberately **not** touched here — it
would break the only thing this dataset is for.

Submitted with **4 slots**, not 1: `generate_fluorescent_affinities` materializes the
whole movie's affinities as one `(120, 3, 20, 512, 512)` float32 array = 7.55 GB and
the global normalization holds temporaries on top. The same 120-frame shape on
`01_train_t10_green` peaked at **14 870 / 14 982 / 10 755 MB** — two of three runs
within 20 MB of the 15 GB a single slot gets. Otsu, so no GPU. ~4–6 min.

### Phase 1 — the flow axis is RE-OPENED, not transferred

t30's `flow_l4w25` is the winner of a campaign that measured and closed
`frame_averaging`, `levels`, `pyr_scale`, `winsize`, the AHE kernel, `poly_n` and
`iterations`. All of that was selected against a **9.0 px** median in-plane
displacement. t10's is **3.2 px**. Two scalings disagree about what that does:

- Farneback's window should scale with the displacement it has to explain, which
  maps t30's 25 px onto **~9 px** here.
- B7 showed t30's mechanism is **noise, not resolution**: a wider window yields a
  longer *coherent* segment-mean vector (`|mean v|` 4.95 at w25 vs 4.60 at w9)
  because noise and signal share a spatial scale. That spatial scale — ~20 px
  nuclei, 6.1 µm spacing — is **unchanged** at t10 while the per-pair displacement is
  3× smaller, i.e. the SNR is *worse*, which argues for **more** smoothing.

Five full 2D+3D arms, `scratch_configs/opticalflow/NC281-high-resT/01_train_t10/`,
submitted by `scratch_configs/submit_seg_flow_nc281_hrt_01_train_t10.sh` together
with the seg job (all six read only the raw array, so they run in parallel):

| uid | `levels` | `winsize` (2d / 3d) | |
|---|---|---|---|
| `flow_base` | 3 | 15 / [5,15,15] | the t10_green incumbent; the `levels` control |
| `flow_l4w09` | 4 | 9 / [5,9,9] | brackets the window below — the scale-with-displacement prediction |
| `flow_l4w15` | 4 | 15 / [5,15,15] | separates `levels` from `winsize` |
| `flow_l4w25` | 4 | 25 / [5,25,25] | **t30's winner, verbatim** |
| `flow_l4w35` | 4 | 35 / [5,35,35] | brackets the window above |

Everything else held at t30's values. `levels` is capped at 4 by OpenCV's 32 px
floor (512 · 0.5⁴ = 32); verified here that
`min_size_for_farneback_3d(0.5, levels, poly_n=3)` is **6 / 11 / 22** at levels
3 / 4 / 5, so every arm in this batch needs **zero** z-padding against the 20 slices
available (levels 5, which t30 used in two arms, would pad 2).

**Naming caution:** these are *not* t30's `flow_w15` / `flow_w9`. Those held `[3d]`
`winsize` at the incumbent `[5, 25, 25]` on purpose, to make each arm a single-factor
change in the in-plane field. This batch sweeps the integration window as one
physical lever, so `[3d]` follows `[2d]` — hence `flow_l4w15` / `flow_l4w09`.
`flow_base`, `flow_l4w25` and `flow_l4w35` **do** mean exactly what they mean on t30.

Full 2D+3D for every arm rather than t30's 2D-only exploratory pattern: a 2D-only uid
cannot be tracked at all (`Dataset.flow_dirs` hard-requires the 3D directory and
`pipeline.build_track_graph` refuses "3D data with a 2D flow but no 3D flow"), so the
winner would need a re-run anyway, and at ~1250–2100 s per arm that is the cheaper
path.

**Screen** (~1 min per flow, no tracking runs):

```
python logs/nc281_hrt_t30/flow_rank_by_density.py --dataset=01_train_t10 \
    flow_base flow_l4w09 flow_l4w15 flow_l4w25 flow_l4w35
python logs/nc281_hrt_t30/score_flows_rank.py --dataset=01_train_t10 \
    flow_base flow_l4w09 flow_l4w15 flow_l4w25 flow_l4w35
```

Both scripts gained an optional `--dataset=` argument defaulting to `01_train_t30`;
the default output was checked bit-for-bit against the recorded t30 table
(`flow_l4w25` 78.70 / 94.05 / 1.493 / 3.5354 / 3.1013, `flow_base` 76.26 / 93.33 /
1.570 / 3.7082 / 3.2730), so every t30 number stays reproducible from these files.

Rank on the **`<30 px` crowding bin** (primary), with residual std and `top-3` as
corroboration. Do **not** substitute a cheaper proxy: the t30 campaign burned four —
residual mean (B3), `top-1` (B4), coherence (B7) and `|mean v|` (`it20`) each
inverted against a new arm.

**Hypothesis:** "the window optimum moves *down* with the displacement, so
`flow_l4w15` or `flow_l4w09` beats `flow_l4w25` in the `<30 px` bin. If instead
`flow_l4w25` or `flow_l4w35` wins, the window is set by the spatial scale of the
noise rather than by the motion, and t30's result transfers unchanged." Either way,
**if the winner sits at a swept edge (9 or 35) the axis is not bracketed** and needs
another arm — the mistake B1 made on `drift_weight`, where a flat interior hid a
boundary optimum worth 15× the whole flow campaign.

Expect the crowding bin to be *more* dominant than t30's 87 %: this is the combined
movie, denser than the green-only datasets the earlier t10 work used.
`flow_rank_by_density.py` prints the bin populations, so this gets read off.

### Phase 2 — SSVM regularizer sweeps at k = 5 and k = 8 (prepared, needs the flow)

Configs `scratch_configs/ssvm/NC281-high-resT/01_train_t10/ssvm_regsweep_k{05,08}.toml`,
submit script `scratch_configs/submit_ssvm_regsweep_nc281_hrt_01_train_t10.sh`. Both
diff against t30's `ssvm_regsweep_k25.toml` in exactly eight keys — the four paths,
`regsweep_id`, `max_children`, `flow_result` and `ssvm_reg_sweep` — and nothing else.

The fit goes first, skipping a hand-tuning campaign, because on t30 it **beat**
hand-tuning once `ssvm_reg` was calibrated. `ablate_curvature = true` is required
(t30 had 893 875 edge pairs at k = 15 and t10 has ~3× the frames); area and intensity
stay **on** as at t30; `graph_cache = false` explicitly (inert in this path, but not
in `SWEEP_KEYS`, so a stray `true` would be copied into every run's config and imply
a cache that never existed).

Both ship with `flow_result = "FLOW_TBD"` and **the submit script refuses to run
until it is replaced** with the screen's winner. It also refuses an existing
`regsweep_id` — re-running one *resumes* it, silently skipping grid points whose run
directory exists, which is wrong if the grid changed — and pre-flights both configs
through `check_gt_amount_config` + `resolve_inputs`, because `sweep_ssvm_reg.py`
never calls `validate_tracking_config` and a misspelled key would otherwise run a
different experiment in silence.

**Grid: 13 quarter-decade points, `ssvm_reg` 0.1 → 0.0001, the same list for both k.**
t30's useful span was effective reg (`ssvm_reg × n_labeled`) ≈ **22 to 845** with the
winner at 221. Estimating `n_labeled` from t30's 128.8 candidate nodes/frame
(~15 450 nodes over 120 frames) plus ~k edges/node gives ≈ 92 000 at k = 5 and
≈ 138 000 at k = 8, so this grid spans effective reg ~9200 → ~9 and ~13 800 → ~14
respectively, with six points inside t30's useful span:

| | r04 | r05 | r06 | r07 | r08 | r09 | r10 |
|---|---|---|---|---|---|---|---|
| `ssvm_reg` | 0.01 | 0.00562 | 0.00316 | 0.00178 | 0.001 | 0.000562 | 0.000316 |
| effective @ k = 5 | 920 | 517 | **291** | **164** | **92** | **52** | **29** |
| effective @ k = 8 | 1380 | 776 | 436 | **246** | **138** | **78** | **44** |

A cross-*dataset* effective-reg transfer has never been tested, which is why the grid
brackets it rather than betting on it. **Compare the two sweeps on effective reg, not
on `ssvm_reg`** — computed from each sweep's own reported `n_labeled`, as the t30
k15/k25 comparison did. `ssvm_reg_normalize` does **not** do this: despite appearing
in `SWEEP_KEYS` it is only implemented in `run_gt_amount_experiment.py`, stage 2.

**Values are appended, never reordered or inserted** — the token index defines the
run directory, so editing one in place silently repoints `regsweep_rNN` at a
different regularizer.

**Hypothesis:** "the fit beats hand-tuning here as it did at t30, and the TE optimum
sits at an effective reg within a factor of ~3 of t30's 221. k = 8 buys little over
k = 5 — at t30, k = 25 over k = 15 bought the fit essentially nothing (TE within
0.005, AOGM within ~20) even though it bought hand-tuning +0.0032 TE."

Budget: t30's 19-value k = 15 sweep ran fits + evals + collect in 54 min at 2.1 GB;
t10 is ~3× the graph, so 2–4 h and ~4–7 GB per job. Both go on `local`, `-n 8`,
`-W 24:00`, one job per k (`sweep_ssvm_reg.py` builds the graph, GT and
candidate↔GT overlaps once and reuses them across the grid, so it cannot be fanned
out and cannot go through the sweep watcher).

### Phase 0 results — the segmentation is as identical as the inputs allow

Job 155390566, **Successfully completed, 744 s (12.4 min), peak 14 581 MB.** The
4-slot call was right and not by much: a single slot gets 15 GB and this peaked
**419 MB** under it. `config.toml` reads `completed = true` and diffs clean against
t30's apart from `raw_path` / `output_dir`. `merge_history.csv` has 2549 rows
against t30's 850 — ratio 2.9988, i.e. exactly 3×, as it should be for 3× the
frames.

Because `01_train_t30.zarr[i]` *is* `01_train_t10.zarr[3i]`, "same parameters" is a
testable claim rather than a hope: t10 frame 3i must reproduce t30 frame i.
Checked on 8 evenly spaced frames (`logs/nc281_hrt_t10/seg_compare_t10_t30.py`):

| t30 f | t10 f | fragments | roots | merges | fg voxels differing | affinity ratio |
|---|---|---|---|---|---|---|
| 0 | 0 | 97 / 97 | 76 / 76 | 21 / 21 | 0 of 13 832 | 0.99591 |
| 11 | 33 | 105 / 105 | 80 / 80 | 25 / 25 | 5 of 16 769 | 0.99581 |
| 22 | 66 | 110 / 110 | 90 / 90 | 20 / 20 | 5 of 17 413 | 0.99583 |
| 39 | 117 | 116 / 116 | 91 / 91 | 25 / 25 | 18 of 19 200 | 0.99533 |
| mean over 8 | | **107.2 / 107.2** | **86.6 / 86.6** | | | |

**Every structural count matches exactly on every sampled frame** — fragments,
merge-tree roots and merges per frame. The merge *tree* is the same tree. Two small
effects remain, and they have different causes:

**1. A global affinity rescale of 0.4 %, from the normalization pool.**
`generate_fluorescent_affinities` min-max normalizes over the **whole movie**, and
t10's pool is 120 frames against t30's 40, including 80 frames t30 never saw. At
frame 0 — where the raw is *bit-identical* — the two affinity arrays are related by
an exactly affine map: restricted to written voxels, `af10 = 0.9959054 * af30 +
4.0946e-3` with **residual max 8.7e-8**, float32 epsilon, and `corr(diff, af30) =
-1.000000`. It propagates straight through: merge costs at every corresponding
frame are the same values scaled by **0.9953-0.9960**, the same factor.

(Worth noting for anyone re-running this check: including the `unwritten_mask`
planes breaks the fit. They are forced to 0.0 in *both* movies after the inversion,
so they do not obey the affine relation and inflate the apparent residual to 4e-3 —
which is how this first read as "structured difference" rather than "global scale".)

**This is harmless here and would not be everywhere.** The watershed topology cannot
change under a monotone affine rescale, which is why every count matches. Merge costs
shift by a constant factor, but `cohesion` / `adhesion` are min-max normalized over
the merge history, which absorbs most of it — and the SSVM *learns* the weight, so a
global feature scale is absorbed exactly. It would matter if hand-tuned weights were
ever transferred between t10 and t30: don't, without rescaling.

**2. The raw movies are NOT bit-identical, and by more than the log said.** The
2026-11-11 entry recorded "up to a single LSB … max 1". Measured here: **max 2 at
t30 frame 22 and max 4 at frame 39**, over 0.07-0.60 % of voxels, from the separate
green+red channel-merge passes. Frame 0 is exact. The effect on the segmentation is
5-18 boundary voxels flipping per frame out of ~17 000 foreground (≤ 0.09 %), which
is where the handful of non-identical fragment partitions come from. Still
negligible, but the "max 1" claim is wrong and should not be quoted.

**Candidate-graph estimate confirmed.** 107.2 fragments + ~21 merges per frame ≈ 128
candidate nodes/frame, matching t30's measured 128.8 — so the Phase 2 `n_labeled`
estimates (~92 k at k = 5, ~138 k at k = 8) stand.

### Phase 1 results — the window axis is FLAT at 10 s, and `winsize` 9 is the only arm that separates

All five arms completed cleanly (jobs 155390567–71). Runtimes 1073–1363 s at
2.3–2.5 GB, at the bottom of the 1250–2100 s estimate. **Runtime is not monotone in
`winsize`**: `flow_l4w09` was the *slowest* arm (1363 s, 5.8 s/iteration in the 3D
pass) and `flow_l4w35` among the faster (1262 s, 3.5 s/it) — worth knowing before
budgeting a sharp-window batch as "cheap".

Screens over all 13 769 GT edges; `<30 px` is the crowding bin (11 890 edges, 86.4 %
of the total, against t30's 87 %).

| flow | `<30 px` (primary) | top-1 | top-3 | mean rk | resid | res std |
|---|---|---|---|---|---|---|
| **`flow_l4w25`** | **97.67** | **97.96** | **99.88** | **1.026** | 1.2493 | 1.2689 |
| `flow_l4w35` | 97.65 | 97.94 | 99.87 | 1.027 | 1.2777 | 1.2923 |
| `flow_l4w15` | 97.60 | 97.91 | 99.87 | 1.028 | **1.2424** | **1.2608** |
| `flow_base` | 97.55 | 97.86 | 99.86 | 1.028 | 1.2465 | 1.2766 |
| `flow_l4w09` | 96.84 | 97.24 | 99.80 | 1.036 | 1.3108 | 1.3386 |

**The headline is not which arm won — it is that the whole axis collapsed.**
t30's `flow_base` scored 76.26 overall / 73.19 crowded; t10's scores **97.86 /
97.55**. The discrimination failure that the entire t30 flow campaign was built
around — wrong links beating right ones after flow correction — is **largely absent
at 10 s**. The spread across five arms here is 0.12 points among the top four,
against 2.54 points across t30's comparable set: a **~20× smaller** axis.

**So the arms were tested properly rather than ranked on their marginals.** The five
are scored on the *same* GT edges, so the marginal rates are not the right
statistic; `logs/nc281_hrt_t10/flow_paired_test.py` does McNemar on the discordant
pairs in the crowding bin, against `flow_l4w25`:

| flow | Δ vs ref | wins | loses | discordant | p |
|---|---|---|---|---|---|
| `flow_l4w35` | −0.02 | 36 | 38 | 74 | **0.908** |
| `flow_l4w15` | −0.07 | 50 | 58 | 108 | **0.501** |
| `flow_base` | −0.12 | 49 | 63 | 112 | **0.219** |
| `flow_l4w09` | −0.83 | 62 | 161 | 223 | **4e-9** |

**Verdict: the top four are statistically indistinguishable; only `winsize` 9 is
separated, and it is separated downward.** The window axis is *flat* from 15 to 35
at this cadence and falls off only at 9. Reading `flow_l4w25`'s 0.12-point lead over
`flow_base` as a win would have been over-reading — and the residual std already
said so from the other side, ranking `flow_l4w15` best. That is the **fifth** cheap
proxy to invert against a new arm in this campaign (residual mean B3, `top-1` B4,
coherence B7, `|mean v|` on `it20`, now residual std here). The crowding-bin top-1
remains the only screen that has not inverted — but at this effect size even it
cannot resolve the top four, which is a limit of the *data*, not of the proxy.

**Hypothesis: falsified, in the informative direction.** The prediction was that the
optimum tracks the displacement, so `l4w15` or `l4w09` should beat `l4w25` at
3.2 px. Instead `winsize` 9 is the one clear loser at *both* cadences, 3× apart in
displacement. B7's mechanism survives the cadence change intact: **noise and signal
share a spatial scale, and that spatial scale is a property of the nuclei (~20 px,
6.1 µm spacing), not of the motion.** The window is set by the image, not by how far
things move.

The axis is bracketed with an interior optimum (9 < 15 ≈ 25 ≈ 35), so it is closed —
not at an edge, and nothing here justifies another arm.

**Operating point: `flow_l4w25`.** It tops the primary screen, and since the top four
are tied the tie-break is that it is **t30's operating point under the same uid**,
which maximizes comparability between the two cadences — the reason this dataset
exists. Set in both SSVM configs.

**What this implies for the rest of the campaign.** At top-1 97.96 % the flow is
nearly saturated against this ceiling, so t10's errors are not where t30's were.
Expect the binding constraints to be detection (the segmentation's fragment-fusion
floor) and the regularizer, not linking discrimination. Phase 2's Detection FN column
is therefore the one to watch, and `max_children` should matter *less* here than its
t30 bracket suggests: 96.29 % of true successors are already rank 1 among next-frame
GT nodes before any flow correction.

### Phase 2 results, part 1 — `t10regsweep_k08` (k = 8): AOGM brackets cleanly, TE does not

Job 155391185, **Successfully completed**, all 13 fits `status = "ok"`. `n_labeled`
**128 862** against the 138 000 the grid was designed on (ratio 0.934) — close enough
that 7 of 13 points land inside t30's useful effective-reg span of 22–845.

| token | `ssvm_reg` | effective | TE | AOGM | Det FN | Det FP | fn_edg | fp_edg | EdgeRec | purity |
|---|---|---|---|---|---|---|---|---|---|---|
| r00 | 0.1 | 12886 | 0.48115 | 16565.0 | 1228 | 53 | 2456 | 548 | 0.82163 | 0.8645 |
| r01 | 0.0562 | 7242 | 0.49343 | 16191.5 | 1214 | 55 | 2337 | 491 | 0.83027 | 0.8676 |
| r02 | 0.0316 | 4072 | 0.50904 | 15918.5 | 1199 | 56 | 2249 | 499 | 0.83666 | 0.8582 |
| **r03** | 0.0178 | 2294 | 0.52742 | **15731.0** | **1191** | 56 | 2182 | 492 | 0.84153 | 0.8599 |
| r04 | 0.01 | 1289 | 0.53344 | 16024.0 | 1226 | 36 | 2144 | 512 | 0.84429 | 0.8489 |
| r05 | 0.00562 | 724 | 0.54615 | 15979.0 | 1229 | 36 | 2108 | 491 | 0.84690 | 0.8452 |
| r06 | 0.00316 | 407 | 0.55610 | 16106.5 | 1243 | 34 | 2093 | 503 | 0.84799 | 0.8416 |
| r07 | 0.00178 | 229 | 0.55676 | 16252.5 | 1258 | 34 | 2087 | 508 | 0.84843 | 0.8419 |
| **r08** | 0.001 | 129 | 0.56126 | 16487.5 | 1282 | 30 | **2083** | 513 | **0.84872** | 0.8245 |
| r09 | 0.000562 | 72 | 0.56438 | 16712.0 | 1299 | 27 | 2102 | 542 | 0.84734 | 0.8142 |
| r10 | 0.000316 | 41 | 0.56431 | 17328.0 | 1353 | 19 | 2146 | 560 | 0.84414 | 0.8027 |
| **r11** | 0.000178 | 23 | **0.56860** | 18147.0 | 1425 | 15 | 2202 | 579 | 0.84008 | 0.7962 |
| r12 | 0.0001 | 12.9 | 0.56467 | 18913.0 | 1491 | 16 | 2262 | 594 | 0.83572 | 0.7880 |

**AOGM is cleanly bracketed**: interior minimum at **r03** (effective 2294), rising
monotonically to 18 913 at the bottom. Det FN is minimized at the same point.

**TE is NOT bracketed, and the grid cannot resolve it.** It climbs to 0.56860 at r11,
one point off the bottom edge, and the only turnover is a **0.0039 dip at r12**. The
top five points (r08–r12) span 0.5613–0.5686 **non-monotonically** — r10 (0.56431)
sits *below* r09 (0.56438) — so that is a plateau with noise-level wobble, not a
resolved optimum. This is exactly the pattern `DEFAULT_REGS`'s own comment flagged on
the original t30 grid, where a 0.0019 dip at the final point was judged "too thin to
call a turnover".

**But extending the grid downward is the wrong response here, and the other columns
say why.** Past r08 (effective 129) *every* metric except TE degrades:

- `fn_edges` bottoms at **2083** (r08) and rises to 2262
- Edge Recall peaks at **0.84872** (r08) and falls to 0.83572
- `track_purity` falls 0.8645 → 0.7880
- **Detection FN rises monotonically 1191 → 1491, +300 cells (+25 %)**, while
  Detection FP falls 56 → 15

So past effective reg ~129 the fit is **not buying better linking at all** — it is
discarding detections. TE creeps up only because it is a track-level metric: the
surviving tracks cover their GT tracks more completely while being less pure. A lower
regularizer would buy more of the same, so the plateau is a property of the objective,
not of the grid resolution.

**The TE/AOGM conflict is ~4× sharper here than at t30.** Going from the AOGM optimum
(r03) to the TE optimum (r11) costs **+2416 AOGM and 234 more missed cells** for
+0.0412 TE. The t30 equivalent was +553.5 AOGM and 59 cells for +0.0165 TE. Same
trade, much steeper price.

**Three defensible operating points, and the choice is Jennifer's:**

| | token | eff | TE | AOGM | Det FN | why |
|---|---|---|---|---|---|---|
| detections / AOGM | `r03` | 2294 | 0.52742 | **15731** | **1191** | AOGM min *and* fewest missed cells |
| **linking** | `r08` | 129 | 0.56126 | 16487 | 1282 | min `fn_edges`, max Edge Recall — the best *linking* in the sweep |
| TE, read literally | `r11` | 23 | **0.56860** | 18147 | 1425 | TE argmax, but worst on every other column |

`r08` is the suggested middle: it is where the fit stops improving links and starts
only dropping cells, costing 91 extra detection misses against `r03` rather than
`r11`'s 234, for all but 0.007 of the available TE. **Not adopted — flagged.**

### Phase 2 results, part 2 — `t10regsweep_k05` (k = 5), and the k comparison

Job 155391184, **Successfully completed**, all 13 fits `status = "ok"`. `n_labeled`
**87 799** against the 92 000 estimate (ratio 0.954).

| token | `ssvm_reg` | effective | TE | AOGM | Det FN | Det FP | fn_edg | fp_edg | EdgeRec | purity |
|---|---|---|---|---|---|---|---|---|---|---|
| r00 | 0.1 | 8780 | 0.48951 | 16250.0 | 1214 | 55 | 2368 | 503 | 0.82802 | 0.8711 |
| r01 | 0.0562 | 4934 | 0.50396 | 16016.0 | 1203 | 56 | 2288 | 498 | 0.83383 | 0.8613 |
| **r02** | 0.0316 | 2774 | 0.51972 | **15806.5** | **1192** | 56 | 2217 | 505 | 0.83899 | 0.8564 |
| r03 | 0.0178 | 1563 | 0.53039 | 16045.0 | 1227 | 36 | 2154 | 508 | 0.84356 | 0.8540 |
| r04 | 0.01 | 878 | 0.54172 | 16009.0 | 1228 | 36 | 2128 | 501 | 0.84545 | 0.8506 |
| r05 | 0.00562 | 493 | 0.55291 | 16032.5 | 1236 | 34 | 2097 | 493 | 0.84770 | 0.8455 |
| r06 | 0.00316 | 277 | 0.55705 | 16242.0 | 1258 | 33 | 2088 | 497 | 0.84836 | 0.8473 |
| **r07** | 0.00178 | 156 | 0.56148 | 16393.0 | 1276 | 29 | **2076** | 490 | **0.84923** | 0.8411 |
| **r08** | 0.001 | 88 | **0.56250** | 16635.5 | 1296 | 25 | 2093 | 511 | 0.84799 | 0.8286 |
| r09 | 0.000562 | 49 | 0.56061 | 17237.5 | 1346 | 18 | 2141 | 548 | 0.84451 | 0.8124 |
| r10 | 0.000316 | 28 | 0.56199 | 17929.0 | 1405 | 18 | 2194 | 570 | 0.84066 | 0.7967 |
| r11 | 0.000178 | 15.6 | 0.55937 | 18843.0 | 1485 | 16 | 2262 | 584 | 0.83572 | 0.7870 |
| r12 | 0.0001 | 8.8 | 0.55959 | 19587.5 | 1545 | 16 | 2337 | 616 | 0.83027 | 0.7780 |

Same shape as k = 8: AOGM bracketed with an interior minimum (r02, effective 2774),
TE on a wobbling plateau from r07 down (0.5594-0.5625, non-monotone), Detection FN
rising monotonically 1192 → 1545 (**+353 cells, +30 %**) while Detection FP falls
55 → 16. k = 5's TE argmax (r08) *is* nominally interior, but r10 sits above r09, so
it is the same unresolved plateau, not a real bracket.

#### `max_children` 8 over 5 buys essentially nothing — hypothesis CONFIRMED

Compared at **matched effective regularizer** (`logs/nc281_hrt_t10/compare_k.py`,
k = 5's curve interpolated linearly in log effective reg onto k = 8's grid points —
comparing at equal `ssvm_reg` would confound k with regularization strength, since
k = 8 has 1.47× the labeled variables):

| effective | ΔTE | ΔAOGM | ΔDet FN |
|---|---|---|---|
| 129 | −0.0006 | +13.4 | −1 |
| 229 | −0.0018 | −39.6 | −6 |
| 407 | +0.0018 | +4.1 | 0 |
| 724 | +0.0007 | −37.9 | −2 |
| 1289 | −0.0007 | −9.0 | −1 |
| **over 12 overlapping points** | **mean +0.0017, median +0.0013** | **mean −63.4, median −38.7** | mostly −0 to −14 |

**k = 8 weakly and consistently dominates k = 5 — and the margin is ~0.2 % of TE and
~0.3 % of AOGM.** In the region that matters (effective 129-1289) ΔTE is within
±0.002 and ΔAOGM within ±40, i.e. nothing. The visible gaps are all at the
over-regularized and under-regularized ends. This reproduces t30's k = 15 → 25
result (which bought the fit "essentially nothing" while buying hand-tuning
+0.0032 TE), and it confirms the hypothesis on record.

**Recommendation: k = 5.** Same answer for 32 % fewer labeled variables (87 799 vs
128 862) and a correspondingly cheaper graph. k = 8 is defensible if the marginal
AOGM is wanted, but nothing in this grid justifies going higher, and t10's GT already
says 100 % of true successors are within rank 8.

#### The linking optimum sits at effective reg ~130-160 **independently of k**

`fn_edges` bottoms at **2076 at k = 5 r07 (effective 156)** and **2083 at k = 8 r08
(effective 129)**, with Edge Recall peaking at the same two points. Two different
candidate graphs, 47 % apart in size, put the best linking at the same effective
regularizer to within one grid step.

That is the same structural result t30 produced from the other side — there the
*detection cliff* was a property of the effective regularizer and not of the graph,
breaking at effective ~221 at both k = 15 and k = 25. **Effective reg, not `ssvm_reg`
and not k, is the quantity that controls where the fit stops improving links and
starts trading cells for them**, and it lands within a factor of ~1.5 of t30's value
on a dataset with 3× the frames and a 3× shorter interval. That is the first evidence
in this project that the effective regularizer transfers *across datasets*, not only
across graph sizes — worth testing deliberately rather than relying on.

#### Selection across both sweeps — Jennifer's call, not adopted

| | run | eff | TE | AOGM | Det FN | fn_edg | EdgeRec |
|---|---|---|---|---|---|---|---|
| fewest misses / AOGM min | `k08` r03 | 2294 | 0.52742 | **15731** | **1191** | 2182 | 0.84153 |
| **best linking** | `k05` r07 | 156 | 0.56148 | 16393 | 1276 | **2076** | **0.84923** |
| best linking (k8) | `k08` r08 | 129 | 0.56126 | 16487 | 1282 | 2083 | 0.84872 |
| TE argmax | `k08` r11 | 23 | **0.56860** | 18147 | 1425 | 2202 | 0.84008 |

Going from `k08` r03 to `k08` r11 buys **+0.0412 TE for +2416 AOGM and 234 more
missed cells** — the t30 trade at ~4× the price. **`k05` r07 is the suggested middle**:
the best linking in either sweep, 85 extra detection misses against r03 rather than
234, and within 0.007 TE of the plateau top.

**Rank is TE → AOGM, which read literally selects `k08` r11.** Recording explicitly
that this is the literal reading and that it is the worst run in either sweep on Det
FN, purity and AOGM — the same conflict as t30, and the same person's call.

---

## 2026-11-16 — how TE scales with cadence: t10 vs t30, length-controlled

Jennifer's question before any winner is recorded: is t10's TE only slightly above
t30's because its tracks are 3x longer? **No — and the length effect runs the other
way.** Script `logs/nc281_hrt_t10/te_vs_cadence.py` (point / 5 um, same matcher as the
evals): it scores a run, then re-scores **the same solution** with both graphs
restricted to every 3rd frame, i.e. t30's sampling carrying t10's linking. Its
stride-3 GT reproduces `01_train_t30/gt/manual` exactly (4660 nodes / 4436 edges /
224 tracks), and its TE, `track_fractions`, purity, Detection FN and `fn_edges`
reproduce the logged eval values to the digit. Only `fp_edges` differs (+14 on t30,
+26 on t10): traccuracy does not charge an edge that hangs off an FP node, so the
AOGM below runs 0.2-0.4 % high. Use the logged AOGM for anything quoted.

| | t30 `r18` (30 s) | t10 `k05 r07` **scored @ 30 s** | t10 `k05 r07` (10 s) |
|---|---|---|---|
| GT nodes / edges / tracks | 4660 / 4436 / 224 | 4660 / 4436 / 224 | 13996 / 13769 / 227 |
| mean GT track **duration** | 10.4 min | 10.4 min | 10.3 min |
| TE | 0.50023 | 0.54576 | 0.56148 |
| `track_fractions` | 0.55904 | 0.59940 | 0.63071 |
| `track_purity` | 0.66197 | 0.82588 | 0.84110 |
| Detection FN | 387 (8.30 %) | 415 (8.91 %) | 1276 (9.12 %) |
| `fn_edges` | 1220 (27.50 %) | 1017 (22.93 %) | 2076 (15.08 %) |
| Edge Recall | 0.72498 | 0.77074 | 0.84923 |
| AOGM (logged) | 6389.0 | — (6000 here) | 16393.0 |
| **AOGM normalized**, `1 - AOGM/AOGM0` | 0.8798 | 0.8873 | 0.8978 |
| error-free run, edge-weighted | 7.30 min | 7.78 min | 7.36 min |

Offsets 1 and 2 give TE 0.54964 / 0.54903, so the stride-0 figure is not a phase
artifact.

**The two datasets cover the same 20 minutes.** t10's tracks are 3x longer in *frames*
and the same length in *minutes* (10.3 vs 10.4 mean). TE is an edge fraction, so it is
to first order the fraction of a track's **duration** held by one predicted track —
already cadence-normalized. There is no 3x handicap to correct for.

**Decomposition of the +0.0613 TE.** Linking quality at matched sampling
0.50023 -> 0.54576 (**+0.0455**); scoring the same solution at the finer sampling
0.54576 -> 0.56148 (**+0.0157**). The second term is *positive*: at 10 s a break costs
10 s of the run instead of 30 s, so fine sampling is mildly forgiving. Jennifer's
"longer tracks are depressing TE" would hold only for a longer *movie*.

**Why the cadence gain is modest.** Per link t10 is much better (Edge Recall 0.849 vs
0.725) but it needs three links per 30 s. Chained, it reaches 0.771 against t30's
0.725 — **+4.6 pp**, not the 3x the per-link numbers suggest. (Independent links would
predict 0.849^3 = 0.612, far below the measured 0.771, so the errors are strongly
clustered — consecutive misses of the same nucleus.)

**`track_fractions` is not the length-robust alternative.** It is the same per-track
covered fraction as TE, only unweighted across tracks instead of weighted by track
length, so short tracks get a full vote; it sits ~0.03-0.07 above TE throughout and
moves *more* than TE under subsampling (-0.031 vs -0.016). It answers "the typical
track", not "the typical cell-hour". It is not a correction for track length.

**AOGM is 2.56x t30's, not 3x, and normalized it is better.** Components t10/t30:
Detection FN **3.30x** (3.00x the GT nodes -> the same per-node miss rate, as it must
be on an identical segmentation), `fn_edges` 1.70x against 3.10x the GT edges,
`fp_edges` 0.75x. At 10 s, 78 % of AOGM is the FN-node term (60 % at t30) — **AOGM at
this cadence is a detection metric**. Raw AOGM is not comparable across the two; the
CTC-normalized form `1 - AOGM/(10*nodes + 1.5*edges)` is, and gives 0.8978 (t10) vs
0.8873 (t10 @ 30 s) vs 0.8798 (t30), the same ordering as TE.

**Cadence-invariant continuity.** Per GT track, label each GT edge with the predicted
tracklet covering it and take maximal runs. The edge-weighted mean run — the error-free
stretch containing a randomly chosen correctly-linked edge — is **7.36 min at 10 s,
7.30 min at 30 s, 7.78 min for the t10 solution read at 30 s**, against a 10.4 min mean
GT track. That is the physically interpretable number: *MHAT follows a nucleus for
about 7.5 minutes before it breaks or switches, at either cadence*. The unweighted mean
run (2.27 / 2.54 / 2.95 min) is dominated by short runs and is the less useful summary.

**Biggest non-TE difference: purity, 0.662 -> 0.841.** Systematic across the grids
(t30 0.612-0.677, t10 0.778-0.871) and it survives subsampling (0.826), so it is a real
property of the 10 s solutions and not a sampling artifact.

**Suggested reporting** when the two cadences appear together: TE and `track_purity` as
now, **normalized** AOGM rather than raw, Detection FN as a rate rather than a count,
and the error-free run in minutes as the interpretable continuity number. Raw AOGM and
raw FN counts between cadences only restate the 3x node count.

---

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
