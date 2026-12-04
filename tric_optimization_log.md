# Fluo-N3DL-TRIC — tracking optimization log

## RESUME HERE — 2026-12-01: the frame-removal curve is **COMPLETE AND SCORED**. **RESULT 25 is the curve to quote**; RESULTS 17, 19, 21 and 24 are superseded. Nothing is running.

### HANDOFF 2026-12-01 (evening) — written 18:15 EST, updated 18:55 EST when the curve completed

**State: NOTHING IS RUNNING. Tracking 20/20 and pruned evals 20/20 are complete and
collected into RESULT 25, which is the curve of record.**

#### Arms of record (this is the naming that matters)

| label | `drift_weight` | sweep | notes |
|---|---|---|---|
| `noflow` | 100/k | `tricdt<k>b` | cadence-scaled, RESULT 22 |
| `flow_w100` | 100 (every stride) | `tricdt<k>b` | RESULT 24 option 2 — **the flow arm of record** |
| `flow` | 100/k | `tricdt<k>b` | under-weighted; kept on disk and NOT reported, but it is the measurement behind RESULT 25's crossover table, so do not delete it |

`collect_dt_curve.py` reads `noflow` + `flow_w100` by default; `--underweighted-flow`
reads `flow` instead, `--fixed-weight` reads the superseded first run (`tricdt<k>`).
Delta-t 1's dataset is `02_cells`, not `02_cells_dt1`. The collected curve is cached at
`logs/tric_dt_sweep/curve.csv`.

#### What was done 2026-12-01

**Both fixes took, on every run.** All 20 tracking logs carry `Set parameter MIPGap to
value 0.001` — the job-local `gurobi.env` in `logs/tric_dt_sweep/gurobi_env/` was read in
every case, Delta-t 1 included. **Zero OOMs, zero walltime kills, no empty solutions.**
Peak memory 36–101 GB against a 240 GB request, re-confirming RESULT 24: the Gurobi gap,
not the candidate graph, was what killed the old no-flow arms. `submit_noflow_bigmem.sh`
(48 slots / 720 GB) is unnecessary and should not be run.

Delta-t 1 was rerun as `tricdt1b` for both arms so the curve's anchor is solved to the
same 1e-3 tolerance as the other nine. RESULT 25 shows the gap cost nothing: dt1/flow is
0.9465 under both tolerances.

#### Reproducing the numbers

    python logs/tric_dt_sweep/collect_dt_curve.py

Each eval was produced by `submit_dt_pruned_evals.sh <arm> [strides]`, which prunes its
own run to the 196 frame-0 CTC seeds and then scores it; there is no separate pruning
pass. **If one ever needs rerunning, drop its prune line first** — `prune_to_ctc_seeds`
calls `Dataset.check_new_run`, which refuses an existing `<arm>_ctcseeded` directory.

#### Open, in priority order

1. **Nothing blocks the write-up.** RESULT 25's tables are final, and the figure is
   drawn: `experiments/Fluo-N3DL-TRIC/figures/tric_frame_removal_curve.{png,pdf}`, from
   `scripts/07_plotting/frame_removal_curve_tric.py`. See RESULT 25's "The figure" for
   what the caption must state about Ultrack's three points.
2. **Per-arm, per-stride drift calibration (RESULT 24 option 3)** is measured-plausible
   but judged not worth ten more tracking jobs — see RESULT 25's crossover section for
   the reasoning and the numbers that would change.
3. The Delta-t 6/7 and 8/9 inversions are reproducible across two solves and are left
   unexplained on purpose.

#### Loose ends

- **`logs/tric_dt_sweep/monitor_rescaled.sh` watches TRACKING only** and will now report
  20/20 settled and exit immediately. It does not watch evals.
- **The watcher is DOWN and that is understood.** It died 2026-11-30 19:13:30 EST when its
  interactive job ended (`sweep_queue/watcher.out` just stops, no traceback). None of the
  frame-removal jobs went through it — they are direct `bsub`s from a login node — so
  nothing here is blocked on it. It cannot be restarted from inside the Claude sandbox:
  `~/sweep_watcher/` is invisible there ($HOME is tmpfs), every LSF call fails `External
  authentication failed`, and `sweep_watcher.py` refuses to run from anywhere under
  `sandbox_writable_roots` by design. **`start_watcher.sh`'s own guard does NOT catch the
  sandbox** — `LSB_JOBID` and `hostname -s` both match inside it — so it must simply not
  be attempted there. Restart from a fresh interactive job: `bsub -Is -n 4 -W 24:00 -q
  local bash`, then `module load gurobi`, then `bash ~/sweep_watcher/start_watcher.sh`.
  Run `tmux` on the submit host first or it dies with the connection again.
- **`bjobs` fails `eauth` from the sandbox; `bhist` works but takes ~50 MINUTES to
  return** (measured 2026-12-01 on `bhist -a -n 0 -J 'tricdt*'`). Treat `bhist` as a
  background job you collect much later, never as a status check. Read state from the run
  directories instead (`config.toml`'s `completed`, the presence of
  `runs/<arm>_ctcseeded/evaluation/*/track_metrics.json`) and from the job logs — that is
  what the whole curve was tracked with, and it was never the bottleneck.

## FRAME-REMOVAL EXPERIMENT (Ultrack Extended Data Fig. 2d) — opened 2026-11-30

**Goal.** Ultrack plot tracking accuracy against Delta-t = 1..10 on this dataset
(quoting 0.927/0.929 at Delta-t 1, 0.571/0.756 at 5, 0.443/0.623 at 10 for
unregistered vs registered). We reproduce the whole curve: ten cadences, each tracked
**with and without flow**. Metric is **TRA** under the `ctc` matcher on the seed-pruned
run, as everywhere else on TRIC.

**TRA is the only metric comparable across Delta-t.** It is normalised by AOGM_0; AOGM,
Detection FN and every raw count scale with the GT node count, which falls 34253 -> 3485.
Division F1 rests on 21-22 events at every stride and is a diagnostic.

### HANDOFF — written 2026-11-30 14:38 EST (19:38 UTC), session ending

Everything below was submitted and was still running when the session ended. **Nothing
here needs rebuilding or re-deciding — the job is to collect, then launch the flow arms.**

#### STATUS CHECK — 2026-11-30 17:35 EST (22:35 UTC)

**Flow (A): all nine `tricflow_dt2..dt10` are `completed = true`, 2d and 3d.** Step 4's
precondition is met for every stride; nothing is waiting on flow any more.

**Tracking (B): 5 of 10 landed, 2 died, 3 still solving.**

| Delta-t | arm | state | nodes / edges (unpruned) |
|---|---|---|---|
| 1 | flow | **completed** | 725621 / 717140 |
| 2 | noflow | **completed** | 352392 / 347168 |
| 3 | noflow | **completed** | 230906 / 226157 |
| 4 | noflow | **completed** | 172923 / 168454 |
| 5 | noflow | **completed** | 136672 / 132411 |
| 6 | noflow | **OOM-KILLED** (job 155958992) | — |
| 7 | noflow | **OOM-KILLED** (job 155958994) | — |
| 8, 9, 10 | noflow | still in the ILP root node | — |

dt1/flow finished 16:55 EST, ahead of the 17:00-17:30 estimate. No empty solutions among
the five.

**RESULT 16 — the ILP solve, not the I/O, is what breaks at high Delta-t, and it breaks
on MEMORY.** Both failures are `TERM_MEMLIMIT`, inside Gurobi's branch-and-bound, after
the root node had already reached a tiny gap:

| Delta-t | slots | requested | peak | gap at death | run time |
|---|---|---|---|---|---|
| 6 | 12 | 180 GB | 184.9 GB | 0.01 % | 6936 s |
| 7 | 8 | 120 GB | 125.1 GB | 0.01 % (`H` lines) | 8399 s |

Both overshot their request by only ~3-4 %, so **16 track slots (240 GB, the watcher's
`max_track_slots`) should clear both** — dt2 ran at 16 and dt4/dt5 at 12 without trouble.
The cause is the candidate graph, which grows with `max_edge_distance` (80 / 94 against
29 at Delta-t 2) and `max_children` (12 / 14 against 5) faster than the frame count
falls; the scaling rule in the spec header sizes the *graph*, and nobody re-sized the
*job*. **dt8/dt9/dt10 are on the same 8 slots / 120 GB with denser graphs still
(`max_children = 16`, `max_edge_distance` 106-131) and have not yet started branching, so
they are on the same trajectory.** They also hit their 8 h walltime at ~22:00 EST.

**ACTION TAKEN 2026-11-30 17:42 EST.** Delta-t 6 and 7's partial run directories were
deleted (Jennifer's say-so; each held only `config.toml`, `candidate_edges.npy` and
`normalized_merge_history.csv` -- no `pred_tracks.zarr`, no `pred_seg.zarr`), and
Delta-t 8, 9 and 10 were **killed through the watcher** (`sweep_request.py kill`) rather
than left to OOM or hit walltime: all three were still in the ILP root node after 2.6 h,
on the same 8 slots that killed Delta-t 7, with denser graphs. Their partial directories
were deleted the same way. All five were then resubmitted at 16 slots / 24 h:

| Delta-t | request id | jobs |
|---|---|---|
| 6 | `tricdt6_m16_20261130-223900` | 155962193 / 155962194 |
| 7 | `tricdt7_m16_20261130-223900` | 155962195 / 155962196 |
| 8 | `tricdt8_m16_20261130-224047` | submitted |
| 9 | `tricdt9_m16_20261130-224047` | submitted |
| 10 | `tricdt10_m16_20261130-224047` | submitted |

The spec generator `logs/tric_dt_sweep/make_tracking_configs.py` now carries the sizing
rule and the reason; Delta-t 1-5's specs are byte-identical to what ran. **Delta-t 6-10
still have no measured memory ceiling** -- 185 GB and 125 GB are the caps the two deaths
hit, not requirements -- so 240 GB is a reasoned bet, not a guarantee. If one dies again,
its peak is finally informative and the next lever is `NodefileStart` (exact, spills the
node tree to disk) rather than more slots, since 16 is the watcher's maximum.

**The failed runs cannot be resubmitted in place.** `Dataset.check_new_run` refuses a
non-empty run directory, and `tricdt6/runs/noflow` and `tricdt7/runs/noflow` each hold a
`config.toml`, `candidate_edges.npy` and `normalized_merge_history.csv` (34 MB, no
`pred_tracks.zarr`, no `pred_seg.zarr`) from the pre-solve stage. `collect_dt_curve.py`
hardcodes `sweeps/tricdt<k>/runs/<arm>_ctcseeded`, so keeping the path means deleting
those two directories first; the alternative is a new label and a collector change.

#### What is in flight

**A. Optical flow, 9 GPU jobs — Jennifer submitted them 2026-11-30 ~14:13 EST.**

| job | stride | expected wall | writes |
|---|---|---|---|
| 155959103 | dt2 | ~2.7 h (longest) | `02_cells_dt2/opticalflow/{2d,3d}/tricflow_dt2` |
| 155959104 | dt3 | ~1.8 h | ... `tricflow_dt3` |
| 155959105 | dt4 | ~1.35 h | ... |
| 155959106 | dt5 | ~1.1 h | ... |
| 155959107 | dt6 | ~0.9 h | ... |
| 155959108 | dt7 | ~0.77 h | ... |
| 155959109 | dt8 | ~0.67 h | ... |
| 155959110 | dt9 | ~0.6 h | ... |
| 155959111 | dt10 | ~0.54 h | ... `tricflow_dt10` |

Those estimates are scaled from `tricflow02` (19 390 s / 210 frames at 12 a100 slots)
and assume no contention. **Nine of them ran concurrently alongside ten tracking jobs on
the same NFS mount, so expect 1.5-2x those numbers.** ~384 GB total.
`bhist -a -J 'tric_flow_dt*'` works in the sandbox; `bjobs` does not.

**B. Tracking, 10 sweeps through the watcher** (requests `tricdt<k>_20261130-*`, states in
`sweep_queue/status/`). Δt = 1 is the **flow** arm; Δt = 2..10 are the **noflow** arms.

At 14:38 EST: dt3..dt10 were all at "Solving tracking with motile" (minutes away), dt2 was
at timepoint 71/105, and **dt1/flow was at 50/210 and is the long pole — expect it to
finish around 17:00-17:30 EST.** It is the I/O-heaviest run in the set because it reads
both flow stores (199 GB).

#### What to do, in order

**1. Collect the noflow arms (dt2..dt10) as their tracking finishes.**
A run is usable only when `.../tracking/sweeps/tricdt<k>/runs/noflow/config.toml` has
`completed = true`. **An empty solution is also a finished run**, so check the node count
too. Then hand Jennifer, for the finished strides:

    bash logs/tric_dt_sweep/submit_dt_pruned_evals.sh noflow 3 5 6 7 8 9 10

(she runs it from a LOGIN NODE; the sandbox cannot bsub). The script takes an arm and an
optional stride list, so call it in batches as runs land rather than waiting for all ten.

**2. Read the result — ONLY from the pruned evals.**

    python logs/tric_dt_sweep/collect_dt_curve.py

**RESULT 14: the sweep's own evals are unpruned and anti-correlate with pruned TRA
(Spearman -0.70). Never quote them.** `collect_dt_curve.py` only reads
`<run>_ctcseeded/evaluation/`, so it is safe by construction.

**3. The dt1/flow number is the first thing to report.** It is the RESULT 15 test: flow
cuts 02's GT drift residual 45 % at native cadence, so this arm may beat RESULT 13's
no-flow TRA 0.9438 and move the headline Ultrack comparison. Its pruned eval:

    bash logs/tric_dt_sweep/submit_dt_pruned_evals.sh flow 1

**4. Launch the flow arms dt2..dt10 once each `tricflow_dt<k>` is complete.** Check with
`is_complete()` on `02_cells_dt<k>/opticalflow/3d/tricflow_dt<k>/config.toml` (a missing
`completed` key means complete; `false` means killed or still running). Then **first**
measure whether the flow actually helps at that cadence:

    PYTHONPATH=src python logs/tric_dt_sweep/check_flow_gate.py <k> [<k> ...]

A flow that helps has a SMALLER corrected median than raw (dt1: 2.000 -> 1.100). Record
the number per stride — the raw-vs-corrected curve against Delta-t is a result in its own
right, independent of tracking. Then submit the arm:

    python scripts/04_tracking/sweep_request.py submit \
        scratch_configs/sweeps/tricdt<k>_tric_02cells.toml --only flow \
        --id tricdt<k>_flow_<yyyymmdd-hhmmss>

**`--id` is required on the second launch** — the request id from the noflow submission is
already taken and `write_request` refuses a duplicate. The spec is unchanged; `--only`
picks the arm. Watcher caps: 30 runs/request, 80 unfinished jobs, so all nine at once is
fine (18 jobs).

#### Gotchas that will bite

- **`prune_to_ctc_seeds` refuses an existing run** (`Dataset.check_new_run`). If a job
  dies *after* pruning, drop its prune line before resubmitting that stride.
- **Never add `ctc_seg_dir` to a subsampled eval.** `compute_ctc_seg` indexes
  `pred_seg[t]` with `t` from the `man_seg` filename — the SOURCE frame number — so on a
  21-frame dt10 run it indexes frame 57 and raises. SEG is not part of this experiment;
  the segmentation is identical across strides, so 02's 0.8211 is the number for all.
  `ctc_tra_dir` DOES stay: the prune reads only its first `man_track` tif, and offset 0
  keeps frame 0 at every stride.
- **Δt = 1's flow uid is `tricflow02`, not `tricflow_dt1`.** Already fixed in the spec;
  do not "correct" it.
- **Δt = 1's noflow arm is the pre-existing `tracking/dw100_dv250_ctcseeded`**, not a
  sweep member. `collect_dt_curve.py` and the submit script both know this and skip it.
- **Raw AOGM, FN and every other count are NOT comparable across strides** (GT falls
  34253 -> 3485). Only TRA is normalised. AOGM stays CTC-weighted on TRIC.
- The regenerated configs come from `logs/tric_dt_sweep/make_*.py`. **Edit the
  generators, not the emitted files.**

#### Loose ends

- **`max_children` is a GT-density floor.** If Delta-t >= 7 underperforms, doubling it is
  the first thing to try — but it is a PROTECTED key, so it needs its own spec per value
  (copy the stride's spec, change `sweep_id` and `max_children` in `[base]`).
- The stride-1 identity-gate artifact (`01_cells_short_dt1`, dataset + raw zarr, 1.2 GB)
  was **deleted 2026-11-30** at Jennifer's say-so. The result it proved is recorded above
  and the gate is ~15 min to reproduce if it is ever wanted:
  `subsample_dataset.py --stride 1 --seg-uid sweeps/tricseg1/runs/base` on
  `01_cells_short`, then track it with `scratch_configs/tracking/Fluo-N3DL-TRIC/
  dt1_identity.toml` (kept) and diff against `tracking/trictrk1_noflow`.
- Nothing is committed. `git add src/mhat/evaluation/subsample.py
  scripts/05_evaluation/subsample_dataset.py tests/test_subsample.py
  tric_optimization_log.md` (`logs/` and `scratch_configs/` are gitignored).

### RESULT 17 — the no-flow curve, Delta-t 1-5, and it lands ON Ultrack's UNREGISTERED line

Pruned evals (CTC matcher, seed-pruned runs), collected 2026-11-30 17:44 EST. Only TRA is
comparable across strides; the counts are per-stride diagnostics.

| Delta-t | frames | MHAT noflow TRA | Ultrack unreg | Ultrack reg |
|---|---|---|---|---|
| 1 | 210 | **0.9438** | 0.927 | 0.929 |
| 2 | 105 | 0.8568 | | |
| 3 | 70 | 0.7188 | | |
| 4 | 53 | 0.6376 | | |
| 5 | 42 | **0.5695** | **0.571** | 0.756 |

| Delta-t | GT nodes | DET | LNK | AOGM ctc | AOGM unw | Det F1 | Div F1 | TE | TF |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 34253 | 0.9469 | 0.9231 | 22124.0 | 6830 | 0.9392 | 0.1746 | 0.8801 | 0.8741 |
| 2 | 17157 | 0.8607 | 0.8306 | 28207.5 | 6840 | 0.8829 | 0.1164 | 0.7531 | 0.7424 |
| 3 | 11464 | 0.7242 | 0.6827 | 36983.5 | 7423 | 0.8130 | 0.1159 | 0.6572 | 0.6584 |
| 4 | 8639 | 0.6441 | 0.5932 | 35899.0 | 7315 | 0.7440 | 0.1314 | 0.5720 | 0.5879 |
| 5 | 6902 | 0.5784 | 0.5085 | 34039.0 | 6661 | 0.7067 | 0.1176 | 0.5031 | 0.5333 |

**At Delta-t 1 the no-flow run beats both Ultrack points** (0.9438 against 0.927 / 0.929).
**At Delta-t 5 it lands on Ultrack's UNREGISTERED number to within 0.0015** (0.5695 against
0.571), while their registered run is 0.756. The two methods therefore degrade almost
identically without registration, which makes the flow arms the headline of this
experiment rather than a control: what is being compared is specifically what registration
buys each method, from a shared unregistered baseline.

Division F1 sits at 0.116-0.175 across the strides, but it rests on 21-22 events at every
stride and is a diagnostic, not a trend.

### RESULT 18 — the flow gate inverts with Delta-t: raw drift is BALLISTIC, the corrected residual is DIFFUSIVE

`logs/tric_dt_sweep/check_flow_gate.py`, run over all ten strides 2026-11-30 17:46-18:11
EST; per-stride output and `gate_summary.json` in `logs/tric_dt_sweep/flow_gate/`.
Delta-t 1 is RESULT 15's measurement on `tricflow02`.

| Delta-t | GT edges | raw median | corrected median | corrected / raw |
|---|---|---|---|---|
| 1 | 34055 | 2.000 | 1.100 | 0.550 |
| 2 | 16959 | 3.606 | 1.613 | 0.447 |
| 3 | 11266 | 5.099 | 2.019 | 0.396 |
| 4 | 8441 | 7.071 | 2.307 | 0.326 |
| 5 | 6704 | 8.544 | 2.562 | 0.300 |
| 6 | 5571 | 10.050 | 2.829 | 0.281 |
| 7 | 4757 | 11.402 | 3.082 | 0.270 |
| 8 | 4189 | 13.416 | 3.371 | 0.251 |
| 9 | 3706 | 14.866 | 3.609 | 0.243 |
| 10 | 3287 | 16.279 | 3.920 | 0.241 |

**The two curves obey different power laws, and that is the whole mechanism.** Fitting
`median = a * Delta-t^b` over the ten strides:

| | exponent b | a | R^2 |
|---|---|---|---|
| raw displacement | **0.921** | 1.939 | 0.9988 |
| flow-corrected residual | **0.538** | 1.100 | 0.9965 |

Raw drift is near-**ballistic** (b ~ 1): the tissue moves coherently, so displacement
accumulates linearly with the gap. The flow-corrected residual is near-**diffusive**
(b ~ 1/2): Farneback removes the coherent component and what is left behind accumulates
like a random walk, as uncorrelated per-frame error would. `corrected/sqrt(Delta-t)` is
flat to within 13 % across a tenfold range (1.100 -> 1.240), against a raw value that
grows eightfold.

The ratio therefore falls as `Delta-t^-0.38`, which says **registration's relative value
grows without bound as cadence coarsens** -- the quantitative form of the experiment's
premise, measured on the GT alone with no tracking involved. It is also, independently of
MHAT, why Ultrack's registered curve holds up (0.623 at Delta-t 10) while their
unregistered one collapses (0.443).

Two cautions. The exponents are empirical fits, not derived; 0.921 and 0.538 are close to
1 and 1/2 but the sub-ballistic raw exponent means trajectories do turn somewhat over long
gaps. And **the gate does not predict the size of a tracking gain** -- RESULT 19 shows a
45 % residual cut at Delta-t 1 buying only +0.0027 TRA, because the solver already absorbs
that much motion through `drift_weight`. The gate bounds where flow *can* help; only the
tracking run says how much it does.

### RESULT 19 — flow wins at Delta-t 1, by +0.0027 TRA, matching Ultrack's own registration gain

The RESULT 15 test, scored 2026-11-30 18:0x EST on the pruned run. `flow_result = ""` on
`02_cells` was inherited from `01_cells` and never re-measured; this re-measures it.

| arm | TRA | DET | LNK | AOGM ctc | AOGM unw | Det F1 | Div F1 | TE | TF |
|---|---|---|---|---|---|---|---|---|---|
| noflow | 0.9438 | 0.9469 | 0.9231 | 22124.0 | 6830 | 0.9392 | 0.1746 | 0.8801 | 0.8741 |
| **flow** | **0.9465** | 0.9496 | 0.9259 | 21052.0 | 6498 | 0.9425 | 0.1732 | 0.8850 | 0.8787 |

Every metric moves the same way (Division F1 excepted, 0.1746 -> 0.1732 on 22 events), so
the gain is real rather than noise -- but it is **+0.0027**, against a 45 % cut in the
drift residual. **Our registration gain at native cadence is essentially Ultrack's**
(+0.002, 0.927 -> 0.929). Both methods get almost nothing from registration at Delta-t 1.

So the headline Ultrack comparison moves only from 0.9438 to 0.9465 and the interesting
claim is not "flow was wrongly disabled on 02". It is that registration's value is a
function of cadence, which RESULT 18 quantifies and the flow arms at Delta-t 2-10 test.

### RESULT 20 — FLOW MAKES THE ILP TRACTABLE. The no-flow arm does not solve at Delta-t >= 6.

Measured 2026-11-30/12-01. Every arm ran at 16 slots = 240 GB, the watcher's maximum.
Peak RSS and outcome, `TERM_MEMLIMIT` meaning Gurobi's branch-and-bound exhausted memory:

| Delta-t | noflow peak | noflow | flow peak | flow | flow runtime |
|---|---|---|---|---|---|
| 2 | 38.4 GB | ok | 37.7 GB | ok | 5647 s |
| 3 | 41.4 GB | ok | — | ok | 4126 s |
| 4 | 48.7 GB | ok | — | ok | 4313 s |
| 5 | 62.0 GB | ok | 59.4 GB | ok | 5050 s |
| 6 | 245.8 GB | **KILLED** | **75.4 GB** | ok | 5193 s |
| 7 | 245.9 GB | **KILLED** | **89.2 GB** | ok | 6037 s |
| 8 | 248.6 GB | **KILLED** | **103.5 GB** | ok | 10473 s |
| 9 | 247.0 GB | **KILLED** | 246.8 GB | **KILLED** | — |
| 10 | 246.5 GB | **KILLED** | **84.1 GB** | ok | 7834 s |

**Below Delta-t 6 the two arms cost the same; from Delta-t 6 up the no-flow arm needs
more than 240 GB while the flow arm needs 75-104 GB.** That is a factor of ~2.5 at
Delta-t 8 and the difference between solving and not solving. Delta-t 9 is the one flow
arm that also blew up, so this is a strong tendency, not a guarantee.

**The mechanism is RESULT 18.** `drift_dist` is what the ILP pays for an edge. Without
flow the residual at Delta-t 10 has median 16.3 and std 26.5, against a
`max_edge_distance` of 131 -- the true link is barely distinguishable from its
competitors, the LP relaxation is loose, and branch-and-bound explores an enormous tree.
With flow the residual is median 3.9 against the same candidate set, the correct link is
clearly cheapest, the relaxation is tight and the tree stays small. The ballistic-vs-
diffusive scaling therefore shows up twice: once in accuracy, once in **solver
tractability**, and the second effect is the larger one.

**This is a problem for the experiment, not just a curiosity.** The curve needs the
no-flow arm at Delta-t 6-10 and 240 GB is the watcher's ceiling, so the remaining levers
are (a) Gurobi `NodefileStart`, which spills the node tree to disk and stays exact but
needs a `gurobi.env` in the job's cwd -- shared by every job in this repo, so it is not a
change to make silently; (b) a hand-written `bsub` outside the watcher at more than 16
slots; or (c) accepting that the no-flow arm is intractable past Delta-t 5 and SAYING SO,
which is itself a defensible result given Ultrack's unregistered curve is the comparison.
Jennifer's call.

### RESULT 21 — THE HEADLINE. MHAT + flow beats Ultrack at every published point, and the margin WIDENS with Delta-t

Pruned evals, CTC matcher, collected 2026-12-01 11:01 EST. Delta-t 2, 3, 4 and 9 were
still scoring; every no-flow arm at Delta-t >= 6 is unsolved (RESULT 20).

| Delta-t | MHAT flow | Ultrack reg | margin | MHAT noflow | Ultrack unreg |
|---|---|---|---|---|---|
| 1 | 0.9465 | 0.929 | **+0.0175** | 0.9438 | 0.927 |
| 5 | **0.8783** | 0.756 | **+0.1223** | 0.5695 | 0.571 |
| 10 | **0.7861** | 0.623 | **+0.1631** | not solved | 0.443 |

Intermediate flow points: Delta-t 6 0.8392, 7 0.8403, 8 0.8096. (6 and 7 invert by
0.0011, which is noise at this resolution, not structure.)

| Delta-t | arm | GT nodes | DET | LNK | AOGM ctc | AOGM unw | Det F1 | Div F1 | TE | TF |
|---|---|---|---|---|---|---|---|---|---|---|
| 5 | flow | 6902 | 0.8848 | 0.8337 | 9623.5 | 2684 | 0.8890 | 0.1176 | 0.7925 | 0.7751 |
| 6 | flow | 5769 | 0.8463 | 0.7903 | 10618.5 | 2795 | 0.8605 | 0.1310 | 0.7776 | 0.7547 |
| 7 | flow | 4955 | 0.8493 | 0.7779 | 9050.5 | 2505 | 0.8577 | 0.0879 | 0.7643 | 0.7495 |
| 8 | flow | 4387 | 0.8202 | 0.7354 | 9548.5 | 2410 | 0.8519 | 0.1231 | 0.7329 | 0.7235 |
| 10 | flow | 3485 | 0.7985 | 0.6985 | 8510.5 | 2224 | 0.8254 | 0.1125 | 0.6939 | 0.6898 |

**At Delta-t 5 flow is worth +0.3088 TRA** (0.5695 -> 0.8783), against **+0.0027** at
Delta-t 1 (RESULT 19) -- a 114x larger effect, and the quantitative confirmation of
RESULT 18's `Delta-t^-0.38` ratio. Registration is nearly worthless at native cadence and
decisive at coarse cadence, for both methods; ours simply extracts far more from it.

Retention from Delta-t 1 to Delta-t 10, and this is the cleanest way to state the result:

| | Delta-t 1 | Delta-t 10 | retained |
|---|---|---|---|
| MHAT + flow | 0.9465 | 0.7861 | **83.1 %** |
| Ultrack registered | 0.929 | 0.623 | 67.1 % |
| Ultrack unregistered | 0.927 | 0.443 | 47.8 % |

The MHAT flow curve decays as `Delta-t^-0.074` (R^2 0.90) -- nearly flat over a tenfold
change in cadence.

**The unregistered arms agree to 0.0015 at Delta-t 5** (0.5695 vs 0.571), which is what
makes the registered gap interpretable: the two methods are not merely differently tuned,
they degrade identically without registration and diverge only once it is applied.

Two cautions. **AOGM falls along the flow column** (9623 -> 8510 from Delta-t 5 to 10)
purely because the GT shrinks 6902 -> 3485 nodes; only TRA is cadence-normalised, and no
count may be read along a row. And Division F1 (0.088-0.131) rests on 21-22 events at
every stride -- a diagnostic, not a trend.

### RESULT 22 — CONFOUND: `drift_constant` never scaled with Delta-t, so the no-flow arm is MISCALIBRATED, not merely unregistered

Found 2026-12-01 while asking whether the no-flow arm's memory blow-up (RESULT 20) was a
graph-size problem. It is not, and the reason matters for RESULT 21's framing.

**The ILP is near-minimal already.** The only active costs in every stride's config are
`drift_weight = 100`, `drift_constant = -1500`, `division_weight = 250` and
`appear = disappear = 1000`. Area, intensity, curvature, cohesion and adhesion are all
zero. There is nothing to ablate, and cost *count* is not what makes the solve hard.

**The model is bit-for-bit identical between the two arms.** Gurobi reports the same
rows, columns and nonzeros for flow and no-flow at every stride (Delta-t 6: 14043119 rows,
13444440 binaries, 161464172 nonzeros; Delta-t 8: 18594425 / 18138374 / 223380887). Flow
changes only objective *coefficients*. So graph size cannot explain why one arm solves in
75-104 GB and the other exceeds 240 GB.

**What differs is where the solve stops.** Every finished flow arm reports
`Explored 1 nodes` -- it reaches Gurobi's default `MIPGap` of 1e-4 at the ROOT and never
branches. The no-flow arms sit just outside it (true gaps ~1.1e-4 to 2.2e-4 read off the
log's 4-digit display) and branch to close the last sliver; branching a 13-18 M binary
model is what exhausts memory. Root relaxation time tells the same story: Delta-t 10 is
4529 s no-flow against 342 s with flow, on the identical model.

**The cause: `drift_constant` is fixed at -1500 and `drift_weight` at 100 at every
stride, while `max_edge_distance` scales 15 -> 131.** The break-even displacement,
`-drift_constant / drift_weight`, is therefore **pinned at 15.0 world units for all ten
strides** while the actual displacement grows eightfold. Per-edge cost at the GT median,
`100 * median - 1500`:

| Delta-t | noflow median | cost | break-even in std | flow median | cost | break-even in std |
|---|---|---|---|---|---|---|
| 1 | 2.000 | **-1300** | 4.63 | 1.100 | -1390 | 10.95 |
| 2 | 3.606 | -1139 | 2.07 | 1.613 | -1339 | 4.31 |
| 3 | 5.099 | -990 | 1.21 | 2.019 | -1298 | 2.51 |
| 4 | 7.071 | -793 | 0.73 | 2.307 | -1269 | 1.81 |
| 5 | 8.544 | -646 | 0.48 | 2.562 | -1244 | 1.35 |
| 6 | 10.050 | -495 | 0.31 | 2.829 | -1217 | 0.99 |
| 7 | 11.402 | -360 | 0.19 | 3.082 | -1192 | 0.83 |
| 8 | 13.416 | -158 | 0.07 | 3.371 | -1163 | 0.70 |
| 9 | 14.866 | -13 | 0.01 | 3.609 | -1139 | 0.59 |
| 10 | 16.279 | **+128** | -0.05 | 3.920 | -1108 | 0.53 |

**At Delta-t 10 the median true GT edge carries a POSITIVE cost** -- the ILP is penalised
for making the correct link, against `appear + disappear = +2000` for not making it. The
flow arm's median edge stays at -1108 to -1390 at every stride, essentially constant,
because the diffusive residual never approaches the fixed break-even.

This explains both failures at once. Where the break-even sits on top of the median
(no-flow, Delta-t >= 6, break-even under 0.35 std from the median), about half the true
edges cost more than nothing, enormous numbers of near-equal-cost configurations exist,
the LP relaxation is loose, and branch-and-bound explodes. Accuracy and tractability are
the same phenomenon.

**Consequence for RESULT 21.** The no-flow arm at high Delta-t is not "MHAT without
registration" -- it is MHAT without registration AND with a drift constant calibrated for
Delta-t 1. The +0.3088 flow margin at Delta-t 5 is therefore an upper bound on what
registration itself contributes; part of it is the no-flow arm running at a progressively
worse operating point. RESULT 21 must be re-stated or re-measured before it is quoted.
**Nothing is wrong with the flow arms' own numbers** -- their operating point is stable
across strides, which is exactly what the table shows.

**Do not spend 720 GB on the no-flow arm before settling this**; it would buy a number for
a configuration already known to be miscalibrated.

**Scaling options, Jennifer's call.** The invariance that matters is the ratio between a
true edge's cost and the `appear + disappear` alternative.
1. **Rescale `drift_weight` per stride**, `weight_k = 100 * median_1 / median_k`, leaving
   the constant and appear/disappear alone. This reproduces Delta-t 1's economics exactly
   (Delta-t 10 no-flow: weight 12.3 gives cost -1300, break-even 122 against
   `max_edge_distance` 131). Cheap to test and likely fixes tractability too.
2. **Leave it fixed and re-frame**, reporting the curve as "what happens when a pipeline
   tuned at native cadence is applied to coarser cadence" -- a legitimate and arguably the
   most practically relevant question, but then the no-flow collapse must be described as
   partly a tuning artifact, not as evidence that registration is essential.
3. **Tune each arm at each stride independently** -- the fairest, the most expensive, and
   it needs a selection protocol.

**A calibration caveat for option 1 or 3.** Setting the weight from the GT's measured
median is selection on the evaluation data. A GT-free estimator exists and is good: the
flow MAGNITUDE tracks the raw median closely (16.393 against 16.279 at Delta-t 10, 2.248
against 2.000 at Delta-t 1), and for the no-flow arm the median nearest-neighbour
displacement of the detections themselves would serve. Use one of those, not the GT.

### RESULT 23 — WHAT ULTRACK ACTUALLY DOES. Their published configs, read 2026-12-01

Jennifer asked whether the no-flow arm should carry a `drift_weight` at all, since
Ultrack "registers the images before tracking". Checked against their published configs
and the paper. **Her conclusion is right and her stated reason is wrong**, and two
further findings bear directly on RESULTS 20 and 22.

Sources: `royerlab/ultrack_CTC_submission@submission-2023-10/Fluo-N3DL-TRIC/config.toml`
(their actual CTC entry for THIS dataset), `royerlab/ultrack/examples/flow_field_3d/
tribolium_cartograph.ipynb` (the Tribolium flow-registration example), and the Ultrack
configuration docs.

**1. Ultrack does NOT register the images. It applies flow to the candidate
segmentations during tracking -- exactly as MHAT does.** From the paper: *"The movement
vector fields can be integrated into the tracking step, applying local movement to each
candidate segmentation. This approach avoids altering the original image data."* The
notebook's pipeline is `segment -> add_flow -> link -> solve`, where `add_flow` "adds the
flow to each segmentation hypothesis, must be called before `link`". So our flow arm is
mechanically the same thing as their registered arm, which is good for the comparison.

**2. They use NO Euclidean distance penalty.** `LinkingConfig.distance_weight` defaults
to **0.0** -- documented as "Euclidean distance penalty factor gamma applied as
`weight_pq - gamma*|c_p - c_q|_2`" -- and it is **not set in either config**:

| | CTC submission (TRIC) | Tribolium flow example |
|---|---|---|
| `max_distance` | 25.0 | 20.0 |
| `max_neighbors` | 5 | 5 |
| `distance_weight` | unset (0.0) | unset (0.0) |
| `link_function` / `power` | power / 4 | defaults |
| `appear_weight` | -0.01 | -0.01 |
| `disappear_weight` | -0.001 | -0.001 |
| `division_weight` | -0.001 | 0 |
| `window_size` | 50 | 70 |
| `solution_gap` | **0.001** | default |

**Their edge weight is overlap-based, `IoU^4`**, bounded in [0, 1] and MAXIMISED. It
decays toward 0 as cells move apart and **never becomes a penalty**. MHAT's
`drift_weight * drift_dist` is unbounded above. That is the real structural difference,
and it is what RESULT 22 measured: our no-flow arm's true edges eventually cost MORE than
not linking, which cannot happen in Ultrack's model.

**3. But `drift_weight = 0` is NOT the Ultrack analogue -- it is strictly weaker.**
Ultrack still discriminates among candidate links, via `IoU^4`. MHAT has no overlap edge
attribute at all (`COST_FEATURE_PARAMS` is drift_dist, area_diff, intensity_diff,
curvature) and area/intensity are zeroed here, so `drift_weight = 0` plus a flat
`base_edge_constant` gives **every candidate edge an identical cost**. With
`MaxParents(1)`/`MaxChildren(1)` the ILP then reduces to an arbitrary maximum matching:
many exactly-equal optima, chosen by tie-breaking. That is degenerate as a method and
likely far WORSE for tractability than the current arm, since symmetry is what
branch-and-bound handles least well.

**4. They do NOT scale `max_distance` with Delta-t** (20-25 fixed). So in their
experiment the unregistered arm fails mostly because true links fall OUTSIDE the
candidate radius -- a graph-construction effect. We scale `max_edge_distance` 15 -> 131,
so our no-flow arm keeps those links as candidates and punishes them through cost
instead. Same direction, different mechanism; worth saying explicitly if the two curves
are ever put side by side.

**5. `solution_gap = 0.001` -- Ultrack solves to a 0.1 % MIP gap, 10x looser than the
Gurobi default 1e-4 we used. This materially qualifies RESULT 20.** Our no-flow arms died
needing 1.1e-4 to 2.2e-4; **at Ultrack's own tolerance every one of them would have
terminated at the root node.** "The no-flow arm is intractable" is therefore too strong as
stated -- it is intractable *at a stricter optimality tolerance than the method we are
comparing against uses*. Matching `solution_gap = 0.001` is both more comparable AND the
cheapest fix for the memory problem, far cheaper than 720 GB.

**6. `window_size = 50-70`: Ultrack never solves the movie globally**, but in overlapping
temporal windows. We solve all 21-210 frames at once (13-18 M binaries). That, not the
cost model, is the main reason their ILP stays small.

**Recommendation.** Keep the cadence-scaled `drift_weight = 100/k` (RESULT 22) as the
no-flow arm: it keeps the edge cost graded and non-punishing, which is the property of
Ultrack's `IoU^4` that matters, and it is the closest analogue reachable with existing
knobs. Separately adopt a 1e-3 gap to match `solution_gap`. True structural fidelity would
need an overlap/IoU edge attribute in `src/mhat/tracking/utils.py` -- a core change on
`mhat_dicty`, not to be started without Jennifer's say-so.

### RESULT 24 — the rescaled curve. The gap fix WORKED; the weight fix helped no-flow and HURT flow

Sweep `tricdt<k>b`, `drift_weight = 100/k`, `MIPGap = 1e-3`. 16 of 18 runs settled
2026-12-01 13:24 EST (Delta-t 8 both arms still solving); 15 pruned evals scored.
**This supersedes RESULTS 17, 19 and 21.**

**The MIPGap change alone retired the memory problem. Zero OOMs, and every job read the
job-local `gurobi.env`.** The no-flow arms that had exhausted 240 GB now peak at a third
of it, and the two arms peak within ~1 % of each other, which is what you expect once
neither is branching:

| Delta-t | noflow before (1e-4) | noflow now (1e-3) | flow now |
|---|---|---|---|
| 6 | 245.8 GB KILLED | **72.1 GB** | 72.5 GB |
| 7 | 245.9 GB KILLED | **92.7 GB** | 92.7 GB |
| 9 | 247.0 GB KILLED | **94.2 GB** | 93.6 GB |
| 10 | 246.5 GB KILLED | **78.0 GB** | 80.5 GB |

So RESULT 20's "the no-flow arm is intractable" is **retired**: it was never intractable,
it was stalling on the last sliver of optimality gap. `submit_noflow_bigmem.sh` (48 slots
/ 720 GB) is unnecessary and should not be run.

**TRA, and the change from the superseded run:**

| Delta-t | noflow old | noflow new | change | flow old | flow new | change |
|---|---|---|---|---|---|---|
| 1 | 0.9438 | 0.9438 | — | 0.9465 | 0.9465 | — |
| 2 | 0.8568 | **0.9154** | **+0.0586** | 0.9366 | 0.9369 | +0.0003 |
| 3 | 0.7188 | **0.7664** | **+0.0476** | 0.8981 | 0.9105 | +0.0124 |
| 4 | 0.6376 | 0.6459 | +0.0083 | 0.8904 | 0.8928 | +0.0024 |
| 5 | 0.5695 | 0.5788 | +0.0093 | 0.8783 | 0.8755 | -0.0028 |
| 6 | not solved | 0.5206 | | 0.8392 | 0.8232 | **-0.0160** |
| 7 | not solved | 0.5014 | | 0.8403 | 0.8000 | **-0.0403** |
| 9 | pending eval | | | — | 0.7533 | |
| 10 | not solved | 0.4670 | | 0.7861 | **0.7118** | **-0.0743** |

**RESULT 22 is confirmed for the no-flow arm** -- rescaling bought +0.0586 and +0.0476 at
Delta-t 2 and 3, so the fixed weight really was costing it accuracy.

**But the same rule HURT the flow arm, and increasingly with Delta-t** (-0.016, -0.040,
-0.074 at Delta-t 6, 7, 10). The cause is RESULT 18: `100/k` assumes displacement grows
like `Delta-t^1.0`, which is about right for the raw drift (measured exponent **0.921**)
and badly wrong for the flow-corrected residual (**0.538**). At Delta-t 10 the flow arm's
own calibration would be `100 * 1.100/3.920 = 28.1`, not 10. At weight 10 its cost spread
across candidate edges collapses and drift stops discriminating -- the arm is
under-weighted, not mis-centred.

**Forcing both arms to one weight is not the clean control it looks like.** It holds a
parameter fixed while the quantity that parameter exists to track differs ~4x between the
arms. The honest control is each arm at its own calibrated point, derived by the same rule
from the same Delta-t 1 measurement.

**Against Ultrack this is nonetheless a BETTER result than RESULT 21, because the
baselines now agree:**

| | Delta-t 1 | Delta-t 5 | Delta-t 10 |
|---|---|---|---|
| MHAT noflow | 0.9438 | 0.5788 | 0.4670 |
| Ultrack unregistered | 0.927 | 0.571 | 0.443 |
| difference | +0.0168 | **+0.0078** | **+0.0240** |
| MHAT flow | 0.9465 | 0.8755 | 0.7118 |
| Ultrack registered | 0.929 | 0.756 | 0.623 |
| difference | +0.0175 | **+0.1195** | **+0.0888** |

Our unregistered arm now tracks theirs to within 0.008-0.024 at all three published
points, and retention over the tenfold cadence change matches almost exactly (0.495
against 0.478). That agreement is what licenses reading the registered gap as a real
difference between the methods rather than a tuning difference. Our flow arm beats their
registered arm by +0.089 to +0.120, with retention 0.752 against 0.671.

**OPEN DECISION: whether to recalibrate the flow arm.** Options:
1. **Leave it.** The curve is self-consistent and the Ultrack comparison is already
   favourable; the flow arm is simply reported at a conservative operating point.
2. **Give the flow arm `drift_weight = 100` at every stride** (its residual grows only
   1.1 -> 3.9 over a tenfold change, so the Delta-t 1 value stays near-calibrated). Simple,
   uses one GT measurement per arm, and is what the superseded run already measured --
   those flow numbers were 0.8392 / 0.8403 / 0.7861 at Delta-t 6 / 7 / 10.
3. **Per-arm, per-stride calibration** from each arm's own measured median. Most accurate,
   most GT-dependent, and needs a stated selection protocol.

Nothing is blocked on this -- it changes the flow arm's numbers, not the no-flow arm's and
not the conclusion.

### RESULT 25 — THE CURVE IS COMPLETE. All 20 runs, all 20 pruned evals, one gap, two arms

Sweep `tricdt<k>b`, `MIPGap = 1e-3` on every run. Arms of record: `noflow` at
`drift_weight = 100/k` (RESULT 22) and `flow_w100` at `drift_weight = 100` (RESULT 24
option 2). Tracking finished 2026-12-01 17:58 EST, the last 11 pruned evals 2026-12-01
~18:45 EST. **This is the curve to quote. It supersedes RESULTS 17, 19, 21 and 24.**

| Delta-t | frames | noflow | flow | d(flow) | Ultrack unreg | Ultrack reg |
|---|---|---|---|---|---|---|
| 1 | 210 | 0.9436 | 0.9465 | +0.0029 | 0.927 | 0.929 |
| 2 | 105 | 0.9154 | 0.9360 | +0.0206 | | |
| 3 | 70 | 0.7664 | 0.8974 | +0.1310 | | |
| 4 | 53 | 0.6459 | 0.8905 | +0.2446 | | |
| 5 | 42 | 0.5788 | 0.8781 | **+0.2993** | 0.571 | 0.756 |
| 6 | 35 | 0.5206 | 0.8408 | +0.3202 | | |
| 7 | 30 | 0.5014 | 0.8471 | +0.3457 | | |
| 8 | 27 | 0.4819 | 0.8033 | +0.3214 | | |
| 9 | 24 | 0.4840 | 0.7947 | +0.3107 | | |
| 10 | 21 | 0.4670 | 0.7783 | **+0.3113** | 0.443 | 0.623 |

**Against Ultrack at the three published points:**

| | Delta-t 1 | Delta-t 5 | Delta-t 10 | retention 10/1 |
|---|---|---|---|---|
| MHAT noflow | 0.9436 | 0.5788 | 0.4670 | 0.495 |
| Ultrack unregistered | 0.927 | 0.571 | 0.443 | 0.478 |
| difference | +0.0166 | **+0.0078** | **+0.0240** | |
| MHAT flow | 0.9465 | 0.8781 | 0.7783 | **0.822** |
| Ultrack registered | 0.929 | 0.756 | 0.623 | 0.671 |
| difference | +0.0175 | **+0.1221** | **+0.1553** | |

The unregistered baselines agree to 0.008-0.024 and retain almost identically (0.495
against 0.478). **That agreement is what licenses reading the registered gap as a real
difference between the methods rather than a tuning difference**, and the registered gap
is now +0.12 to +0.16, widening with Delta-t.

**The 1e-3 gap costs nothing.** Delta-t 1 / flow scores 0.9465 under the new gap and
0.9465 under Gurobi's default 1e-4 -- identical to four decimals. Delta-t 1 / noflow moves
0.9438 -> 0.9436. Four further strides where both solves used `drift_weight = 100` agree
to within 0.007 (dt2 0.9366/0.9360, dt4 0.8904/0.8905, dt6 0.8392/0.8408, dt7
0.8403/0.8471). So the memory relief of RESULT 24 was free.

#### The figure

    experiments/Fluo-N3DL-TRIC/figures/tric_frame_removal_curve.{png,pdf}

Drawn by `scripts/07_plotting/frame_removal_curve_tric.py` from
`logs/tric_dt_sweep/curve.csv` (written by `collect_dt_curve.py --csv`). Four lines:
**color is the method** (ours Wong blue `#0072B2`, Ultrack gray, the ours-in-color /
competitor-in-gray convention of `ultrack_vs_mhat_nk_cells.toml`) and **line style is the
motion-correction axis** (solid = flow-corrected / registered, dashed = neither), so the
two comparable pairs read off directly. Ten points for ours, three for Ultrack.

It takes no `configs/evaluation/` spec — its input is the CSV, as `gt_amount_curve.py`
reads a `csv_path`. **Its default paths are CLUSTER paths**; from Windows pass `--csv`
and `--output-dir` or it will create literal `groups/` directories.

**The figure lives at the EXPERIMENT root, not under a dataset.** It spans ten datasets
(`02_cells` + `02_cells_dt2..dt10`) and belongs to none of them, so `<D>/figures/` has no
right home for it. That is a deliberate exception to the output layout.

**CAPTION MUST SAY** that Ultrack's lines rest on the three points quoted in Bragantini et
al. 2025, Extended Data Fig. 2d, and not on ten measured values — the figure itself no
longer states it (the gray footnote was removed 2026-12-02 at Jennifer's request), and the
straight gray segments between Delta-t 1-5 and 5-10 are interpolation, not their curve.

#### The flow arm's weight rule CROSSES OVER near Delta-t 5 — neither run rule is optimal

| Delta-t | `100/k` (label `flow`) | `100` (label `flow_w100`) | better |
|---|---|---|---|
| 2 | 0.9369 (w 50) | 0.9360 | tie |
| 3 | **0.9105** (w 33) | 0.8974 | 100/k by 0.0131 |
| 4 | 0.8928 (w 25) | 0.8905 | tie |
| 5 | 0.8755 (w 20) | 0.8781 | tie |
| 6 | 0.8232 (w 17) | **0.8408** | 100 by 0.0176 |
| 7 | 0.8000 (w 14) | **0.8471** | 100 by 0.0471 |
| 9 | 0.7533 (w 11) | **0.7947** | 100 by 0.0414 |
| 10 | 0.7118 (w 10) | **0.7783** | 100 by 0.0665 |

The flow arm's optimum weight falls with stride, but **far more slowly than `1/k`**, which
is exactly RESULT 18's measured exponents: the flow-corrected residual grows 1.1 -> 3.9
over the tenfold cadence change (exponent 0.538), so a calibrated weight should fall
100 -> ~28, not 100 -> 10. `100/k` drops below that curve around Delta-t 5 and is
increasingly under-weighted after it; a flat 100 is increasingly over-weighted before it.

**RESULT 24's option 3 (per-arm, per-stride calibration) now has measured support rather
than only a theoretical argument.** It would likely buy ~0.013 at Delta-t 3 and little
elsewhere. **Not worth ten more tracking jobs**: it changes no Ultrack margin and no
conclusion, and option 2 is a single stated rule derived from one Delta-t 1 measurement,
which is easier to defend than a per-stride fit. Report option 2; state the crossover.

#### Diagnostics, read DOWN a column only

The no-flow arm's collapse is a LINKING collapse, not a detection one: DET falls
0.9466 -> 0.4831 while the flow arm's holds 0.9496 -> 0.7907, and LNK falls 0.9232 ->
0.3532 against 0.9259 -> 0.6910. TE 0.8801 -> 0.3861 against 0.8850 -> 0.6873.

**Delta-t 7 scores ABOVE Delta-t 6 in the flow arm (0.8471 vs 0.8408), and the superseded
fixed-weight run shows the same inversion (0.8403 vs 0.8392).** Reproducing across two
independent solves at different gaps makes it a property of the data and the scaled
candidate graph, not solver noise. Delta-t 9 sits 0.0021 above Delta-t 8 in the no-flow
arm for the same reason. Worth a sentence in the write-up; not worth chasing.

**Division F1 is NOISE at every stride and must not be read as a flow-vs-noflow
difference.** It rests on 21-22 GT events, and the no-flow arm often scores HIGHER
(Delta-t 5: 0.3243 against 0.1143) purely because it tracks so little that it produces few
false divisions. It is a diagnostic, as the experiment header says.

### What the GT says before anything was run (measured 2026-11-30)

`subsample_graph` applied to 02's real GT at each stride. **Offset 0, so frame 0 and all
196 CTC seeds survive at every stride** and `prune_to_ctc_seeds` works unchanged.

| Delta-t | frames | GT nodes | GT edges | div | disp p50 | p90 | **p99** | max | in-plane p99 | succ. rank p99 / max |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 210 | 34253 | 34055 | 22 | 2.00 | 6.40 | 12.65 | 30.0 | 12.6 | 1 / 2 |
| 2 | 105 | 17157 | 16959 | 21 | 3.61 | 12.73 | 24.22 | 57.0 | 24.2 | 2 / 5 |
| 3 | 70 | 11464 | 11266 | 21 | 5.10 | 19.05 | 35.23 | 82.0 | 35.2 | 3 / 7 |
| 4 | 53 | 8639 | 8441 | 21 | 7.07 | 24.84 | 45.71 | 106.0 | 45.7 | 4 / 9 |
| 5 | 42 | 6902 | 6704 | 21 | 8.54 | 31.14 | 56.57 | 131.0 | 56.6 | 5 / 10 |
| 6 | 35 | 5769 | 5571 | 21 | 10.05 | 36.95 | 67.51 | 147.0 | 67.5 | 6 / 12 |
| 7 | 30 | 4955 | 4757 | 21 | 11.40 | 43.20 | 79.14 | 170.0 | 79.1 | 7 / 13 |
| 8 | 27 | 4387 | 4189 | 21 | 13.42 | 48.06 | 89.02 | 176.1 | 89.0 | 9 / 15 |
| 9 | 24 | 3904 | 3706 | 21 | 14.87 | 53.69 | 100.56 | 217.0 | 100.5 | 10 / 18 |
| 10 | 21 | 3485 | 3287 | 21 | 16.28 | 60.14 | 110.25 | 240.0 | 110.3 | 12 / 22 |

"successor rank" = rank of a GT node's true successor among the next kept frame's GT
nodes by distance. Three consequences, and they set every scaled parameter:

- **The GT topology survives intact.** Max out-degree stays 2, divisions 21, no isolated
  nodes, 196 frame-0 roots. Nothing breaks at Delta-t = 10.
- **`max_edge_distance` must scale**: 15 at Delta-t = 1 is 1.19x the GT p99.
- **`max_children = 5` structurally fails at high Delta-t** — at Delta-t = 10 the true
  successor is outside the 5 nearest *GT* neighbours for 9.8 % of links, and the
  candidate graph is ~20x denser than the GT (frag/GT 20-29), so these ranks are a FLOOR.
- **Axial motion stays negligible**: |dz| p99 is 1 voxel at Delta-t 1 and 4 at 10. The 3D
  flow's only job is vz, so its parameters are carried unchanged and only the 2D pyramid
  depth scales.

### RESULT 14 — selection CANNOT use the sweep's own unpruned evals

Measured on the 20 existing `tricb3` runs, which have both an unpruned and a pruned eval:
unpruned `target_effectiveness` **anti-correlates** with pruned TRA, **Spearman -0.70**
(Pearson -0.74). The four highest-TE runs are the four worst TRA — `dw100_dv2000` scores
TE 0.954 at TRA 0.777. Unpruned TF is -0.34; unpruned LNK is +0.25 on rank. **There is no
shortcut**: every tuning round needs the pruned eval pass. This closes the question of
whether the cheap sweep eval could be used to rank frame-removal conditions.

### RESULT 15 — FLOW ALREADY HELPS ON 02 AT Delta-t = 1. Result 2 does not transfer.

Measured 2026-11-30 with `logs/tric_dt_sweep/check_flow_gate.py` against `tricflow02`,
which has sat unused on disk since 2026-11-24 for exactly this test. Over all 34055 GT
edges of `02_cells`, flow-corrected vs raw displacement:

| | mean | std | **median** | flow magnitude |
|---|---|---|---|---|
| no flow (raw displacement) | 2.827 | 2.810 | **2.000** | — |
| farneback (`tricflow02`) | 1.353 | 1.269 | **1.100** | 2.248 |

**The residual the ILP pays for through `drift_weight` falls by 45 %.** That is the
opposite of RESULT 2, which measured Farneback making the residual WORSE (0.818 ->
0.911) and is why `flow_result = ""` is the settled operating point.

**RESULT 2 WAS MEASURED ON 01, AND 01 IS A SLOWER FIELD.** 01's GT displacement is
in-plane p50 1.00 px / p99 5.00; 02's is p50 2.00 / p99 12.65 — about 2x per frame. At
01's displacements Farneback's correction is below its own noise floor and adds error; at
02's it is signal. That is the same mechanism the whole frame-removal experiment is built
on, and it says 02 at Delta-t = 1 is **already past the break-even point**.

Consequences:

- **`flow_result = ""` on 02 was inherited from 01, never re-measured.** RESULT 13's
  TRA 0.9438 is a NO-FLOW number, and the `dt1/flow` arm may beat it. That arm is in
  `scratch_configs/sweeps/tricdt1_tric_02cells.toml` and should be submitted first of
  all — it is the cheapest test of this, needs no new flow, and if it wins it moves the
  headline Ultrack comparison number.
- **Ultrack's own Delta-t = 1 pair (0.927 unregistered / 0.929 registered) is a +0.002
  gain.** If our flow arm gains much more than that at the same cadence, that is a
  difference between the methods worth saying out loud, not a bug.
- A lower drift residual is not automatically a better TRA — it bounds where a sensible
  `drift_weight`/`drift_constant` break-even sits, and RESULT 2's reasoning was that the
  residual predicts the tracking benefit. Here it predicts a gain. The tracking run is
  what settles it.

Do NOT retro-fit this onto 01: 01's measurement stands on 01's own data.

### The segmentation is reused, not recomputed — and that is exact

Re-segmenting nine movies would be 9 x up to 36 h on `gpu_a100`. Unnecessary: cellpose
produces fragments frame by frame and waterz agglomerates frame by frame. The one
whole-movie step is the affinity min/max normalisation, and frame 0 (always kept) has a
stored max of exactly 1.0, which *proves* `min_val` is attained inside it. `max_val`
could in principle live in a dropped frame, rescaling all affinities affinely — but
`normalize_costs` is itself a min-max over the retained merge-history rows, so an affine
change cancels exactly, and the only non-cancelling consumer is waterz's
`merge_threshold`, at 1.0 against costs running to 0.1835. Holding the segmentation fixed
is also the right control: the only thing varying across the curve is cadence.

**Verified end to end, not argued.** A stride-1 build of `01_cells_short` reproduced the
source exactly (GT 1230 nodes / 1107 edges = source; merge history 3228/3228 rows), and
tracking it with `trictrk1_noflow`'s config gave **identical node ids, identical edge set
and a bit-identical `pred_seg`** against the original run (36314 nodes / 32633 edges).
That artifact was deleted on 2026-11-30 once the result was recorded; the recipe to
reproduce it is in the HANDOFF's loose ends.

Note that `normalize_costs` runs over the KEPT history, so a stride-k run's normalised
merge costs are deliberately not the full run's restricted to those frames — a fresh run
on the subsampled movie would do the same.

### The nine datasets, as built (2026-11-30)

`experiments/Fluo-N3DL-TRIC/02_cells_dt<k>/` with `raw.toml`, `gt/ctc/` and
`segmentation/cpm2/`; raw at `data/Fluo-N3DL-TRIC/02_cells_dt<k>.zarr`. Every GT count
matches what `subsample_graph` predicted before anything was written.

| Delta-t | frames | GT nodes | GT edges | merge-history rows (of 315900) | dataset size |
|---|---|---|---|---|---|
| 2 | 105 | 17157 | 16959 | 158452 | 3.9 GB |
| 3 | 70 | 11464 | 11266 | 105651 | 2.7 GB |
| 4 | 53 | 8639 | 8441 | 79966 | 2.1 GB |
| 5 | 42 | 6902 | 6704 | 63975 | 1.7 GB |
| 6 | 35 | 5769 | 5571 | 53123 | 1.5 GB |
| 7 | 30 | 4955 | 4757 | 45790 | 1.3 GB |
| 8 | 27 | 4387 | 4189 | 40779 | 1.1 GB |
| 9 | 24 | 3904 | 3706 | 36199 | 1.0 GB |
| 10 | 21 | 3485 | 3287 | 32416 | 0.9 GB |

~25 min in-session for all nine, ~20 GB total — the uint32 label stores compress far
harder than the 42 GB estimate. The kept merge costs span 1.19e-07 .. 0.1835 at every
stride, which is the measurement that closes the "subsampling is exact" argument: waterz's
`merge_threshold` of 1.0 is nowhere near binding, so no affine rescale of the affinities
could change the tree.

### Tooling (new, `experiments` only)

| path | what |
|---|---|
| `src/mhat/evaluation/subsample.py` | `subsample_array`, `subsample_merge_history`, `subsample_segmentation_run`; reuses `kept_frames` from `gt_subsample` |
| `scripts/05_evaluation/subsample_dataset.py` | one stride end to end: raw -> `raw.toml` via `bind_raw` -> GT -> segmentation, then verifies |
| `tests/test_subsample.py` | 9 tests: frame map, time-axis scaling by `type` not index, merge-history renumber / row order / int ids / CRLF |
| `logs/tric_dt_sweep/make_flow_configs.py` | the nine flow configs + `submit_dt_flow.sh` |
| `logs/tric_dt_sweep/make_tracking_configs.py` | the ten sweep specs, 20 eval configs + `submit_dt_pruned_evals.sh` |
| `logs/tric_dt_sweep/build_all.sh` | builds dt2..dt10 in-session |

`affinities` is NOT copied into the subsampled segs (nothing outside stage 02 reads it;
77 of 85 GB). Re-run with `--arrays fragments,segmentations,affinities` if ever needed.

**`subsample_gt` had unit tests but had never been run on real data before today.** The
stride-1 identity above is its first real validation.

### Scaled parameters per stride

| Delta-t | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| `max_edge_distance` | 15 | 29 | 42 | 54 | 67 | 80 | 94 | 106 | 119 | 131 |
| `max_children` | 5 | 5 | 6 | 8 | 10 | 12 | 14 | 16 | 16 | 16 |
| GT rank coverage at that k | 1.0000 | 1.0000 | 0.9999 | 0.9998 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.9995 | 0.9988 |
| hyperedges rel. to Delta-t 1 | 1.00 | 0.50 | 0.50 | 0.70 | 0.90 | 1.10 | 1.30 | **1.50** | 1.33 | 1.20 |
| `[2d] levels` (flow) | 3 | 4 | 4 | 5 | 5 | 5 | 6 | 6 | 6 | 6 |

`max_edge_distance = round(15 * p99(k)/p99(1))`. `max_children` covers the GT successor
rank at >= 0.999 but is **capped at 16 by the ILP** — division hyperedges go as C(k,2),
so 24 at Delta-t 10 would be 276 pairs per node against 10 at Delta-t 1; the table keeps
the hyperedge total within 1.5x of the Delta-t = 1 graph (2.24 M candidate edges ->
9.05 M after hyperedges, 7.7 M binaries, 387 s to solve). Both keys are in
`launch_sweep.PROTECTED_KEYS` with the watcher's `allow_protected = false`, so they sit
in each spec's `[base]` — free, because every stride is a different `output_dir` and
needs its own spec regardless.

2D flow `levels` scales because Farneback's reach is ~`(winsize/2) * 2^(levels-1)` = 30 /
60 / 120 / 240 px at winsize 15, against an in-plane p99 of 12.6 -> 110.3. **6 is the hard
cap** (1745 * 0.5^6 = 27.3 < 32, a seventh level is a silent no-op). The `[3d]` table and
`frame_averaging = 3` are carried unchanged, so pyramid depth is the single varying axis.

### `ctc_seg_dir` is omitted from EVERY subsampled eval, and must stay omitted

`compute_ctc_seg` indexes `pred_seg[t]` with `t` read from the `man_seg_{t}_{z}.tif`
filename — the **source** frame number — so on a 21-frame Delta-t = 10 run it would index
frame 57 and raise. Every eval would crash. Nothing is lost: the segmentation is identical
across strides by construction, so 02's SEG of 0.8211 is the number for all of them.
`ctc_tra_dir` DOES stay (the same `02_GT/TRA` at every stride): `prune_to_ctc_seeds` reads
only its first `man_track` tif, and offset 0 keeps frame 0.

## The 02_cells build (2026-11-23 .. 2026-11-25)


**PROTOCOL CHANGE, Jennifer, 2026-11-23 — this supersedes every "02 is held
out" sentence below, including the one in the 2026-11-19 block.** TRIC is used
*purely* to compare against Ultrack, and Ultrack tuned its parameters directly
on the sequence it reports. Matching that means we may tune on 02 too, so
**once the first 02 result exists, continuing to optimize against the 02 GT is
allowed.** The "exactly one 02 run" rule and the "do not spend the 02 holdout"
warning in the Ultrack-comparison section are both retired. Nothing about 01
changes, and the first 02 run is still a clean transfer — see below.

**How 02 was built (all stages complete).** The 01 operating point (`cpm2` +
`dw100_dv250`, TRA 0.9334) was transferred to 02 with NOTHING retuned:

| # | step | where | state |
|---|---|---|---|
| 0 | raw tifs copied into `ctc/Fluo-N3DL-TRIC/02/` | Jennifer | done 2026-11-23 |
| 1 | `ctc_to_zarr.py` → `data/Fluo-N3DL-TRIC/02_cells.zarr` | in-session | **done** — (210, 1, 13, 2440, 1745) uint16, byte-identical to the source tifs on t=0/105/209 |
| 2 | `convert_ctc_gt.py` → `02_cells/gt/ctc/` | in-session | **done** — 34253 nodes / 34055 edges / 242 track ids, exactly what `man_track.txt` implies |
| 3a | flow `tricflow02` | job **155680221** | **DONE** 2026-11-24 — 19 390 s (5 h 23 m), 8.6 GB, 2d and 3d both `completed = true` |
| 3b | seg `cpm2` | job **155680220** | **DONE** 2026-11-25 06:26 — 129 953 s (36 h 6 m), **270 GB peak** of the 480 GB on 12 a100 slots, `completed = true`, 315 900 merges |
| 4 | tracking `dw100_dv250` | job **155764773** | **DONE** — 10 650 s (2 h 58 m), well inside the 48 h booked; `completed = true` |
| 5 | prune to the 196 seeds + evaluate | job **155764774** | **DONE** 2026-11-25 13:45 — 4 571 s (1 h 16 m); metrics below |

Configs: `scratch_configs/{segmentation,opticalflow,tracking,evaluation}/Fluo-N3DL-TRIC/02_cells_*.toml`.
The tracking config differs from `tricb3/runs/dw100_dv250` only in `raw_path`,
`output_dir`, `seg_result`, `exp_uid` and `verbose` — verified by diff, no cost
key moved.

**02 IS A DIFFERENT FIELD AND 3.2x LONGER.** 210 frames of 13x2440x1745
(uint16) against 01's 65 frames of 13x2454x1693 (float64), 242 tracks and
**196 frame-0 markers** against 01's 305 and 123. Consequences that are not
obvious:

- **Raw AOGM and FN counts do not compare across the two sequences** — they are
  raw error counts and scale with dataset size. TRA does compare (it is
  normalized by AOGM_0), and TRA is the Ultrack comparison number anyway.
- **The prune keeps lineages from 196 seeds, not 123**, so a larger share of
  the movie survives pruning than on 01.
- Resource estimates scale off 01's measured runs: seg ~34 h / ~210 GB
  (01: 37 094 s / 83.7 GB at T=65), flow ~4.6 h (01: 782 s at T=10), eval
  volume ~46 GB (01: 14 GB). The submit scripts carry the arithmetic.
- The raw is ingested at the TIFFs' native **uint16**, where 01 is float64.
  Cellpose percentile-normalizes to float32 and `affinities` casts to float32
  explicitly, so this is numerically inert; it saves ~70 GB of the seg job's
  resident set.

**THE GT STRUCTURE IS NOT A SCALED-UP 01 — read this before interpreting
Division F1.** Counted from the two `man_track.txt` (read-only, 2026-11-23):

| | 01 | 02 |
|---|---|---|
| frames | 65 | **210** |
| tracks | 305 | 242 |
| lineage roots | 123 | 198 |
| roots at frame 0 (= what the prune keeps) | 123 | **196** |
| **divisions** | **91** | **22** |
| invalid rows | — | none |

02 is 3.2x longer with **4x fewer divisions** and fewer tracks: it is a quieter
stretch of the embryo, not more of the same. Consequences:

- **Division F1 on 02 rests on 22 events.** On 01 it is a usable selection
  metric over 91; here it is a noisy diagnostic. **TRA is the headline** — it
  is the Ultrack comparison number regardless.
- `division_weight = 250` was chosen on 01 against 60-70 FALSE divisions out of
  ~124 predicted. With only 22 true divisions available on 02, the same setting
  faces a much worse true:false ratio, so a Division F1 drop on 02 is the
  expected transfer behavior and is **not** by itself evidence the setting is
  wrong. If divisions are retuned on 02 later (now permitted), retune against
  02's own counts, not 01's.
- **2 of 02's 198 roots start after frame 0** and are dropped by the seed
  prune; 01 has none. That is ~1 % of lineages and is the CTC's own rule, not
  a defect.

### RESULT 13 — THE 02 TRANSFER IS SCORED (2026-11-30). TRA 0.9438, ABOVE 01 AND ABOVE ULTRACK'S 0.929.

The 2026-11-25 handoff checklist is discharged: both jobs reached a terminal
state, the solve is non-empty, and the eval scored SEG against the unpruned run
(`seg_track_result = "dw100_dv250"`, confirmed in the saved `eval_config.toml`).

Run `02_cells/tracking/dw100_dv250` -> pruned `dw100_dv250_ctcseeded`, eval
`tric02_pruned_ctc+f1_aogm+track_overlap_2026-11-25_13-45-39`. **Nothing was
retuned** -- this is the 01 operating point (`cpm2`, `max_children = 5`,
`flow_result = ""`, drift 100 / -1500, appear = disappear 1000,
`division_weight` 250) transferred verbatim.

| | 01 (`tricb3/dw100_dv250`) | **02 (transfer)** |
|---|---|---|
| **TRA** | 0.9334 | **0.9438** |
| DET | 0.9358 | 0.9469 |
| LNK | 0.9171 | 0.9231 |
| SEG | 0.7194 | **0.8211** |
| Detection F1 | 0.9518 | 0.9392 |
| Division F1 | 0.5490 (91 GT) | **0.1746 (22 GT)** |
| target_effectiveness | 0.9002 | 0.8801 |
| track_fractions | 0.8809 | 0.8741 |
| track_purity | 0.9518 | 0.9246 |

AOGM (CTC weights, the TRIC exception) **22 124.0** from fp_nodes 2348,
fn_nodes 1324, ns_nodes 522, fp_edges 9, fn_edges 2580, ws_edges 47 (unweighted
sum 6830). **Do not compare these counts to 01's** -- 02 is 3.2x longer; TRA is
the number that transfers.

**The headline: the operating point generalizes, and generalizes UPWARD.** TRA
is +0.0104 over 01 and SEG is +0.1017, on a different field, a different frame
count and a different raw dtype, with zero parameters touched. Nothing about
the 01 tuning was overfit to 01.

**Against Ultrack's 0.929 we are now at +0.015 on the sequence they most likely
used.** The Ultrack section argues circumstantially that their Extended Data
Fig. 2d experiment ran on 02 (subsampling at dt = 10 leaves 7 frames of 01 but
21 of 02). If that inference holds, 0.9438 vs 0.929 is a cleaner margin than
the 01 parity claim (0.9334 vs 0.929, inside our own drift-axis spread). The
caveats that survive: their number is one arm of a registration ablation, and
our TRA comes from our geff conversion and our `prune_to_ctc_seeds`, not the
CTC binaries. **Settling which sequence they used is now worth more than any
further tuning** -- it is the difference between "parity" and "ahead".

**Division F1 0.1746 is the expected transfer behavior, not a regression.**
11 TP / 93 FP / 11 FN against 22 GT divisions and 104 predicted. The 2026-11-23
block predicted exactly this: `division_weight = 250` was chosen on 01 against
91 true divisions, and 02 offers 22, so the same setting faces a 4x worse
true:false ratio. The false-division *count* is in fact slightly lower than
01's (93 vs 57 over 3.2x the movie -- i.e. ~9x fewer per frame), so the solver
is not dividing more eagerly; there is simply almost nothing true to find.
Read it as a diagnostic. If divisions are retuned on 02 (now permitted),
retune against 02's own 22 events.

**Where the 1324 FN nodes come from** (`diagnostics/fn_nodes_report.txt`):
solver miss 703, matcher miss 574, **segmentation miss only 47**. The
segmentation is not the limit on 02 -- that is the same shape as 01 and
consistent with SEG 0.8211. Of the 1498 GT edges with no TP counterpart,
**1388 have an unmatched endpoint** and only 110 join two matched nodes
(66 ILP-rejected, 44 never a candidate). So the edge errors are overwhelmingly
*inherited* from node errors, and the gap-closing skip edges of NEXT STEPS 8
remain the lever with real headroom.

**Still open from the handoff: the per-frame error plot.** The GT thins
196 -> 61 across the movie, so AOGM is an early-frame quantity here and a
movie-wide rate hides where the errors are. Not done yet.

**SEG RESULT (2026-11-25) — the cost model from 01 held, and the detection
decline over the movie is THE DATA, NOT A SEGMENTATION FAILURE.** 36 h 6 m and
270 GB against the 34 h / 210 GB predicted from 01 (time +7 %, memory +29 %;
the memory shortfall is the fragments/affinities estimate, so budget from 270 GB
if TRIC is ever segmented at this length again). `data.zarr` is 85 GB,
`02_cells/` as a whole 284 GB (flow is 199 GB of that).

Fragment counts **fall by a factor of 2.6 across the movie** and median fragment
volume nearly doubles:

| t | GT nodes | fragments | frag/GT | median frag vol | raw mean |
|---|---|---|---|---|---|
| 0 | 196 | 4497 | 22.9 | 2863 | 530 |
| 30 | 210 | 4787 | 22.8 | 2770 | 516 |
| 60 | 209 | 4608 | 22.0 | 2841 | 501 |
| 90 | 202 | 3993 | 19.8 | 2832 | 485 |
| 120 | 179 | 3539 | 19.8 | 2825 | 463 |
| 150 | 135 | 2952 | 21.9 | 2943 | 437 |
| 180 | 76 | 2005 | 26.4 | 4407 | 400 |
| 209 | 61 | 1756 | 28.8 | 5404 | 383 |

**Do not read this as late-movie under-segmentation.** The GT falls in lockstep
(196 -> 210 -> 61) because tracks END as cells leave the unrolled surface, and
`frag/GT` stays flat at 20-29 throughout — the same order as 01's pool. The raw
also dims (mean 530 -> 383), but detections track the *annotation*, not the
intensity. Two consequences:

- **AOGM and TRA on 02 are dominated by the early frames.** Half the movie
  carries under a third of the GT nodes, so a per-frame error plot is the right
  diagnostic here, not a movie-wide rate.
- The median-volume climb starts at t=180 (2943 -> 4407 -> 5404) on only 2005
  and 1756 fragments against 76 and 61 GT cells. Fragments are getting larger
  exactly where the field is emptying, which is consistent with the remaining
  cells being bigger or dimmer-but-fused; it is thin evidence either way and
  carries little AOGM weight.

**Flow result (2026-11-24), for whoever re-tests Result 2 on 02.** `tricflow02`
is on disk and verified: both stores carry a `channel_order` marker (`[y, x]`
and `[z, y, x]`), so neither is a legacy x-first store, and both end in the
expected all-zero placeholder frame. Mid-movie magnitudes are **mean |v| 0.84 px
in-plane (2d) and 1.22 px (3d)** — the same order as 01's measured GT
displacement (p50 1.00 px, p99 5.00). That is *consistent with* Result 2 (a
correction the size of the signal it is correcting), but it is NOT a
measurement of whether flow helps: that needs a with-flow tracking run and its
`gt_drift_report.txt`. **It costs 199 GB** (75 GB 2d + 124 GB 3d) against the
17 GB raw — worth knowing before generating flow on any other long movie.

**Flow is generated but NOT used.** `flow_result = ""` stays, per Result 2.
`tricflow02` runs in parallel with the segmentation purely so Result 2 can be
re-tested on 02 later without another 34 h wait. It is not an input to this
result.


## 2026-11-19 — batch 3 is SCORED. The 01_cells operating point, SETTLED at dw100 + division_weight 250; cost axes exhausted.

**State in one line:** segmentation `sweeps/tricfull1/runs/cpm2`,
`max_children = 5`, `flow_result = ""`, `drift_weight` 100 /
`drift_constant` −1500, `appear` = `disappear` 1000, `division_weight` 250 —
**TRA 0.9334 / AOGM 7516.5 / Division F1 0.5490** (`tricb3/runs/dw100_dv250`).
From `tricb1`'s 0.8030 / 22212.5 / 0.1965. RESULT 12 has the full table;
`dw100_dv500` is the alternative if Division F1 is the headline (0.5744 for
−0.0017 TRA).

**dw50 vs dw100 is CLOSED (dw100)** — RESULT 12. **The cost axes are
exhausted**: every knob is now swept and the remaining headroom in all of
them together is ~0.001 TRA.

**Next, in order:** (1) the two missing 2D cells `(ad2000, dv250)` and
`(ad2000, dv500)` at dw100, which closes the cost tuning; (2) gap-closing
skip edges (NEXT STEPS 8) — **~50 % of the remaining AOGM** (RESULT 11) and
the only lever left with real headroom, a `mhat_dicty` change; (3) one run at
`max_children = 8`, cheap now that Result 9's cost estimate is known to have
been far too pessimistic; (4) the `02_cells` run. **(4) is SUPERSEDED by the
2026-11-23 block above: 02 is no longer held out and is being built now.**

**Nothing from this batch is queued** — every sweep and evaluation described
below has finished. The 02_cells pipeline opened 2026-11-23 is tracked in the
block above, not here.

**AOGM here uses the CTC weights (NS 5, FN 10, FP 1, FP-edge 1, FN-edge 1.5,
WS 1), deliberately.** Unweighted AOGM is the project default now, but TRIC is
the named exception: the Ultrack comparison number is a published CTC TRA we
cannot recompute, and TRA is defined from the weighted AOGM. Do not "fix" this
dataset to unweighted without also dropping the Ultrack comparison.

### Where the results live (they are NOT in numeric order)

| | what | section |
|---|---|---|
| RESULT 1-3 | pilot saturated; flow is a wash; the full movie is where seg breaks | bottom third |
| RESULT 4 | divisions are a segmentation problem, not a solver one | 2026-11-16 block |
| RESULT 5 | area/intensity are nearly redundant with drift | 2026-11-16 block |
| RESULT 6 | the pruned loss is break events x ~18 amplification | 2026-11-17 block |
| **RESULT 7** | `cpm2` on the full movie | below |
| **RESULT 8** | *partly refuted by 10* — max_children and divisions | below |
| **RESULT 9** | the division-edge rank: k = 5 | below |
| **RESULT 10** | batch 2 scored: k = 5 wins everywhere | below |
| **RESULT 11** | where the remaining error is (the error budget) | **after RESULT 12** |
| **RESULT 12** | batch 3 scored: the current operating point | below |
| — | the Ultrack comparison number | after RESULT 11 |

The sections below are the record of how this was reached.

### RESULT 7 — `cpm2` on the full movie: recall 0.9349 → 0.9870, divisions 42/91 → 67/91

Seg job 155548118 finished 2026-11-19 00:01: **37 094 s (10 h 18 m), 83.7 GB**
on 12 slots `gpu_a100`, `Successfully completed`, `completed = true`. That is
within 3 % of `base` (38 507 s / 83.8 GB), as the crop predicted. The det job
(155548119) ran behind it and **the collect job was NOT rejected after all** —
155548120 ran at 00:06 and wrote `results.csv`, so the purged-dependency
warning above did not bite. No by-hand collect was needed.

| | base (65 frames) | predicted from the crop | **actual cpm2** |
|---|---|---|---|
| recall | 0.9349 (639 misses) | most of the 639 recovered | **0.9870 — 128 misses, 511 gained, 0 lost** |
| divisions resolved | 42 / 91 (0.462) | well above 42 | **67 / 91 (0.736)** |
| over_merge_rate | 0.0000 | ~0.008 | **0.0103** (100 nodes) |
| collision_rate | 0.0092 (90 in 45 blobs) | ~0.018 | **0.0110** (108 in 54 blobs) |
| pool/frame | 4403.3 | +4.5 % | **4581.7 (+4.05 %)** |
| near misses | 52 | — | **16** |
| candidate volume, median | 1999 vox (0.73 cells) | — | **2911 vox (1.07 cells)** |

**The recall transfers from the dense crop almost exactly** (crop 0.9879,
movie 0.9870), and **collisions came in at half the predicted damage** — the
0.018 guess was linear extrapolation from the crop and the movie is kinder
than that. Pool growth likewise undershot the prediction, so the recall was
not bought by flooding the field: +178 objects/frame bought 511 recovered
markers. Median candidate volume moving 0.73 → 1.07 cells is the expected
direction; the 100 over-merged nodes are 1.0 % of 9823.

**Divisions are the biggest single gain in the campaign so far: +25 resolved,
0.462 → 0.736.** The breakdown says why, and it changes what limits divisions
from here (`logs/tric_seg_sweep/tricfull1_divisions.json`):

| | resolved | FUSED | 1 daughter missing | 2 missing |
|---|---|---|---|---|
| base | 42 | 14 | 18 | 17 |
| **cpm2** | **67** | **17** | **6** | **1** |

Coverage misses collapsed (35 of the 35 recovered divisions came from there)
while FUSED rose only 14 → 17. So **fusion is now the dominant division
failure mode — 17 of the 24 that remain** — where on base it was a minority of
49. Result 4's "missing fragment" diagnosis is largely spent; what is left is
daughter pairs sharing a fragment, which no ILP cost can split. That is the
case `over_merge_rate` is structurally blind to (two daughters together are
still ~1 cell), so **any further segmentation work on TRIC must be ranked on
`division_detectability.py`, not on recall or over-merge.**

**The 128 remaining misses are not filter-addressable**: the ungated merge
tree rescues **0** of them: they are absent from every union of fragments. They
are also concentrated late — frames 0–20 are completely clean, and the tail
peaks at t=31 (13), t=39 (9), t=32–34 (19 together). **Three of the four
flattened-marker frames (31, 34, 39) sit in that peak**, so some of this tail
is GT geometry, not segmentation. Check that before treating the late-movie
misses as a segmentation target.

### RESULT 8 — (PARTLY REFUTED by RESULT 10) `max_children` starves
### DIVISIONS, not ordinary links (2026-11-19)

**The "not ordinary links" half is WRONG — see RESULT 10.** The edge
classification this rests on only covers FN edges whose two endpoints both
matched, which under seed-pruning excludes exactly the broken links: the
break unmatches everything below it. k = 5 turned out to recover 84-132 FN
nodes per arm, 89 % of its AOGM gain, against a division contribution that
is net negative in AOGM. The division half of this result stands.

Prompted by Jennifer: is 3 right, and should 5 be tested? Read off the
existing `tricb1` diagnostics plus the code, no new runs.

**Ordinary links are NOT k-starved.** `fn_edges_report.txt` on all five pruned
arms splits the FN edges whose two endpoints both matched into "were
candidates but ILP rejected" and "never candidates (graph construction)".
Never-candidate is **0 or 1 out of 9700 GT edges** on every arm:

| arm | TP edges | FN (both matched) | ILP rejected | **never candidate** | FN (node unmatched) |
|---|---|---|---|---|---|
| base | 7670 | 4 | 4 | **0** | 2026 |
| dw100 | 7710 | 6 | 5 | **1** | 1984 |
| dw400 | 7256 | 0 | 0 | **0** | 2444 |
| dc750 | 7685 | 2 | 2 | **0** | 2013 |
| dc3000 | 7581 | 5 | 4 | **1** | 2114 |

So for a plain parent→child link between two detected cells, `max_children = 3`
costs at most one edge in the whole movie. **This was then used to predict no
TRA or AOGM gain from raising k, and that prediction was WRONG** (Result 10:
TRA +0.008 to +0.013, AOGM −946 to −1443). The caveat below turned out to be
the whole story, not a footnote: this classification only sees GT edges whose
*both* endpoints matched, and the sentence that followed it here —
"an edge whose endpoint was never detected is a detection problem, not a k
problem" — is the error. Under seed-pruning a missing link CAUSES the
downstream nodes to be undetected, so those are k problems wearing a detection
problem's clothes.

**Divisions ARE k-starved, and that is the whole case for raising it.**
Result 4's 5-of-6 finding is about parent→daughter edges specifically, and a
division needs **both** daughters inside k, so it is quadratically harder to
satisfy than a plain link. Worse, at a division the k slots are contested by
the merge hypothesis that *fuses the two daughters*, which sits at almost
exactly the parent's position and so is nearly always nearer than either
daughter. With k = 3 the realistic budget is {fused hypothesis, d1, d2} with
nothing to spare for any other neighbor.

**Raising k cannot produce multi-way splits.** `solve_with_motile.py:271`
applies `MaxChildren(1)` **hardcoded**, independent of the config key;
divisions happen through the division hyperedges, not through a relaxed
MaxChildren. `max_children` is purely the KDTree k in
`utils.add_cand_edges` (`utils.py:279`, `k=max_children`,
`distance_upper_bound=max_edge_distance`). So the only costs of raising it are
graph size and solve time.

**Expect the graph to grow faster than k.** Division hyperedges are built from
*pairs* of simple edges, so they scale ~k(k−1)/2 per node: 3 pairs at k = 3,
10 at k = 5, 28 at k = 8 — 3.3x and 9.3x. Simple edges scale linearly. `tricb1`
ran 19–20 min at ≤ 7.4 GB on 12 slots, so there is room, but size the k = 8 job
generously and watch memory.

**k is binding, distance is not.** Median GT displacement is 1.4 voxels against
`max_edge_distance = 15` and a pool of 4582 objects/frame, so the 15-voxel ball
holds far more than 3 candidates almost everywhere. Every extra k slot will be
filled. That is the reason to measure rather than guess.

**Before running: measure the rank the second daughter actually sits at.** One
graph build, no solve — for each of the 91 GT divisions, build the candidate
nodes at the parent frame and the next, KDTree-query the parent against all
next-frame candidates at large k within `max_edge_distance = 15`, and record
the rank of each daughter's candidate. `max(rank_d1, rank_d2)` over the 91 is
the exact k needed, and its distribution says whether 5 clears it or whether
the tail runs to 8+. Join GT to candidates by POSITION (centroid voxel, 3^3
fallback), as `division_detectability.py` does. This also settles the fused
hypothesis question directly: if the fused node outranks both daughters it
will show up as rank 1.

**Policy note for whoever runs it:** `max_children` is in
`PROTECTED_KEYS` (`launch_sweep.py:127`) and the watcher refuses
`allow_protected` (`policy.toml:74`), so it cannot be VARIED inside one sweep
request. It is checked only on override keys, not on `[base]`, so the clean
and policy-respecting design is **one sweep per k value** with `max_children`
fixed in `[base]` and an identical cost-point set in each — which is also what
"ablation bars must be tuned to the same depth" requires. Do not edit the
watcher policy.

### RESULT 9 — the division-edge rank is MEASURED: `max_children = 5`, not 3 and not 8 (2026-11-19)

Jennifer asked whether 3 is actually the right number. It is not. Measured on
the real `cpm2` candidate graph (`build_candidate_graph`, the same function a
run uses: 425 830 nodes over 65 frames, 742 614 simple edges, 454 391 division
hyperedges at k = 3), joining GT to candidates by position.

For every GT division whose parent and two daughters sit on three DIFFERENT
candidates — the only ones k can rescue — the next-frame candidates were ranked
by distance from the parent. `max(rank_d1, rank_d2)` is the smallest
`max_children` that builds that division's hyperedge.

| k | divisions needing exactly k | cumulative built | of 66 |
|---|---|---|---|
| 1 | 0 | 0 | 0.0 % |
| 2 | 38 | 38 | 57.6 % |
| **3** | 19 | **57** | **86.4 %** (current) |
| 4 | 4 | 61 | 92.4 % |
| **5** | 3 | **64** | **97.0 %** |
| 6 | 1 | 65 | 98.5 % |
| 7 | 1 | 66 | 100 % |

median 2, p90 4, max 7. 66 of the 91 divisions are scorable; the other 25 are
segmentation failures no k fixes (17 daughters FUSED, 6 with a daughter that is
not a candidate, 1 parent not a candidate, 1 daughter beyond
`max_edge_distance = 15`).

**CROSS-CHECKED and it agrees.** The dumped graph was built at k = 3, so the GT
divisions whose hyperedge it actually contains must be exactly those with
rank <= 3: **57 in the graph, 57 predicted**. The script prints this verdict
every run and the rank table should not be quoted without it.

**k = 5 is the choice. k = 8 looked unaffordable here and is not** — see the
COST CORRECTION under BATCH 2. 5 buys 7 of the 9 missing hyperedges; 8 buys
the last 2, and the 2.8x hyperedge estimate below (pairs per node 10 -> 28)
assumed every k slot gets filled, which measurement later refuted (k = 5 cost
+49 % hyperedges, not +230 %). Nothing above 7 does anything at all — the
distribution ends there.

**Why the median is 2 and not 1 — the fused hypothesis eats a slot.** Of the 45
slots ahead of a daughter in the ranking, **33 are the merge hypothesis that
fuses both daughters**: it sits at almost exactly the parent's position, so it
outranks both of them at nearly every division. Only 7 are unrelated fragments.
The typical ranking at a division is literally {fused node, d1, d2}, which
k = 3 only just covers — one extra neighbor and a daughter falls to rank 4.
This is a structural consequence of multi-hypothesis candidates, not a property
of TRIC, so **check it on any dataset where divisions matter** before assuming
a small k is safe. (It also explains why NC281-high-resT saw nothing from
raising k: no divisions in play there.)

**Correction to a number quoted earlier in this log.** The candidate pool is
**6551 nodes/frame**, not the 4582 `pool_size.py` reports — that script counts
*fragments*, while the candidate graph also carries the merge hypotheses. Use
the fragment count for comparing segmentation arms (that is what it is for) and
the graph count when reasoning about k or solve cost.

**What this is worth, honestly.** It is a candidate-graph count, not a result.
The ILP still has to select the hyperedges, and Result 4 measured it taking 35
of the 36 it is offered, so expect ~7 more divisions *available* and somewhat
fewer selected. AOGM will barely move — `ws_edges` was 37 points of 22 212 —
so **do not select k on TRA or AOGM**; the gain is in Division F1, which is a
reported headline metric here (0.1965 on `dw100`). Judge it on Division F1 and
on the division-stage decomposition, and confirm TRA does not regress.

Script `logs/tric_divisions/division_edge_rank.py`, output
`logs/tric_divisions/division_edge_rank_cpm2.{txt,json}`, probe config
`scratch_configs/tracking/tric_mcrank_cpm2.toml` (writes no run directory). The
positional GT->label join is cached in the seg run as
`gt_label_join_st20.npz`, so a re-run on `cpm2` skips the 14 GB fragments pass;
delete that file if the segmentation is ever regenerated under the same uid.

### BATCH 2 — the max_children pair, COMPLETE and SCORED (see RESULT 10); record of how it was run

Both halves went through the watcher and were accepted, 10 jobs each
(5 tracking + 5 evals gated on `ended()`):

| request id | sweep | track job ids | eval job ids |
|---|---|---|---|
| `tricb2k3_20261119-162105` | `tricb2k3` | 155602911/13/15/17/19 | 155602912/14/16/18/20 |
| `tricb2k5_20261119-162320` | `tricb2k5` | 155602923/25/27/29/31 | 155602924/26/28/30/32 |

in label order `base, dw100, dw50, dw25, dc3000`. All 10 tracking jobs were
RUN within two minutes of submission; the evals sat PEND behind them.

    python scripts/04_tracking/sweep_request.py list                 # states + heartbeat
    python scripts/05_evaluation/collect_sweep.py <manifest.toml>    # both manifests at once

Manifests are at `<D>/tracking/sweeps/tricb2k{3,5}/manifest.toml`. **Pass both
to `collect_sweep.py` in one call** or it warns spuriously about winners at the
edge of the range. Watch progress by the filesystem, not LSF: `bjobs` is
blocked in the sandbox, and a run is done when its `track_metrics.json` exists.

#### BATCH 2 STATE — DONE, pruned and SCORED; the submission notes below are the record, not a to-do

All 20 jobs ended clean (20 DONE, 0 EXIT). All 10 runs were pruned to the 123
frame-0 seeds at `sweeps/tricb2k{3,5}/runs/<label>_ctcseeded`, and the ten
pruned evaluations **ran on 2026-11-19 and are scored in RESULT 10**. The
command below is kept as the pattern for the next batch; it needs ~14.5 GB,
which a 1-slot session cannot hold:

    bash logs/tric_pruned_evals/submit_tricb2_pruned_evals.sh   # from a LOGIN NODE

Configs `scratch_configs/evaluation/Fluo-N3DL-TRIC/pruned_b2/<sweep>_<label>.toml`
(all ten verified to resolve to existing runs; `seg_track_result` is the
sibling name, `gt_drift` off). Then:

    python logs/tric_pruned_evals/collect_pruned.py --sweeps tricb2k3 tricb2k5

**`collect_pruned.py` was generalized** (2026-11-19) to take `--sweeps`, read
dw/dc/k from each run's own `config.toml` instead of a hardcoded table, and
print the arm-by-arm k5−k3 delta. It reproduces tricb1's published table
exactly; `--sweeps` defaults to `tricb1`.

**The sweeps' own evals are the unpruned artifact, as designed:** TRA and DET
are **0.0000** against ~281 000 FP nodes. Do not quote them. They are good for
SEG and the raw counts, where k = 5 is mildly ahead (`dw100`: fn_edges 374 vs
400, ns 56 vs 61). `collect_sweep.py` prints both sweeps as one unlabeled
10-row table with a meaningless convergence check (it treats the pair as one
sweep and reports `max_children` "at LOW edge"); read the two blocks in
manifest order, or use `collect_pruned.py`.

**Lineage survival after pruning — the cpm2 effect, before any tuning.**
Batch 1 on the old seg ran 84–98 of 123; batch 2 runs 113–115.

| label | k3 | k5 | tricb1 (old seg) |
|---|---|---|---|
| base | 113 | 113 | 98 |
| dw100 | **115** | 114 | 97 |
| dw50 | **115** | 114 | — |
| dw25 | **115** | 114 | — |
| dc3000 | 114 | 113 | 96 |

Survival is a tripwire, not a ranking (in batch 1 it put `base` first and
`base` came third on TRA), and k5 sitting one lower on four arms is inside
that noise. It does **not** pre-empt the Division F1 comparison.

**COST CORRECTION — k = 5 is much cheaper than Result 9 budgeted, and the
argument against k = 8 is weaker than stated there.** Measured:

| | k = 3 | k = 5 | change |
|---|---|---|---|
| simple edges | 742 614 | 836 721 | **+12.7 %** |
| division hyperedges | 2 105 787 | 3 143 838 | **+49 %** |
| mean tracking runtime | 1925 s | 2017 s | **+4.8 %** |

The predicted ~1.7x / ~3.3x assumed every extra k slot gets filled. It does
not: the k = 3 graph averages **1.74 simple edges per node**, far below 3, so
`max_edge_distance = 15` is the binding constraint at most nodes and k binds
only at the minority that are crowded — which is exactly the division
neighborhoods Result 9 measured. **If k = 5 pays off, re-price k = 8 from
these numbers rather than from the k(k-1)/2 estimate.**

**The pair IS the max_children experiment.** `tricb2k5` is GENERATED from
`tricb2k3` by `python logs/tric_divisions/make_k_twin.py`, which verifies the
two differ in exactly `sweep_id` and `max_children`; `--check` re-verifies
without writing. Confirmed at the config level too — all five generated
`track_configs/*.toml` pairs differ only in `max_children` and `exp_uid`.
**Edit the k3 spec and regenerate; never hand-edit the twin.** If one half is
trimmed to save time the comparison is dead (CLAUDE.md, same tuning depth).

The shared point set, on `seg_result = "sweeps/tricfull1/runs/cpm2"`:

| label | drift_weight | drift_constant | why |
|---|---|---|---|
| `base` | 200 | −1500 | `tricb1` base, re-run on cpm2 — the pool-change control |
| `dw100` | 100 | −1500 | `tricb1`'s winner (TRA 0.8030), re-run on cpm2 |
| `dw50` | 50 | −1500 | NEXT STEPS 4b — below batch 1's bottom edge |
| `dw25` | 25 | −1500 | NEXT STEPS 4b |
| `dc3000` | 200 | −3000 | `tricb1`'s Division-F1 arm (0.2118), re-run on cpm2 |

Three arms reproduce `tricb1` exactly except for the segmentation, so the
pool change is measurable on its own; two extend the drift axis down.

**How to read the result, decided in advance:**

- **drift axis** — compare the k3 sweep against `tricb1`'s pruned table.
  `dw100` beat `base` by 0.005 TRA on the old pool, which is inside the noise
  this re-run is meant to resolve.
- **k** — compare k5 against k3 arm by arm, **on Division F1**. Result 9
  predicts +7 hyperedges available; Result 4 says the ILP takes ~35 of 36
  offered, so expect fewer than 7 selected. **TRA is a regression check here,
  not the selection metric** — divisions are 37 of 22 212 AOGM points, and
  k = 5 roughly triples the division hyperedges, so more wrong links are the
  risk to watch.
- If k = 5 wins, the operating point for everything after is k = 5. If it is
  flat, keep 3 — and do not then try 8, which Result 9 prices at 2.8x the
  hyperedges for 2 more divisions.

**The sweep's own evals are UNPRUNED and their TRA/DET/LNK are artifacts** (the
GT annotates ~12 % of real nuclei). They run for SEG only, diagnostics off.
The real comparison needs each run pruned to the 123 frame-0 CTC seeds and
re-evaluated with `track_result` = the pruned run, `seg_track_result` = the
unpruned one, diagnostics on — and `launch_evals.py` re-evals do not go
through the watcher, so that step is a hand-written script.

Still open and untouched by this batch: appear/disappear and `division_weight`
(held at the reference until the drift axis is re-sited), and **gap-closing
skip edges** (NEXT STEPS 8), which remain the largest single lever at 62 % of
the pruned loss and are a `mhat_dicty` change, not a sweep.

### RESULT 10 — BATCH 2 SCORED: `max_children = 5` wins on every metric, and RESULT 8 WAS WRONG (2026-11-19)

Ten pruned evaluations, 123 frame-0 seeds, 65-frame GT, CTC matcher.
`python logs/tric_pruned_evals/collect_pruned.py --sweeps tricb2k3 tricb2k5`

| k | run | dw | dc | survive | **TRA** | SEG | **AOGM** | **DivF1** | DetF1 | TE | TF |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 3 | base | 200 | −1500 | 113 | 0.9231 | 0.7203 | 8675.5 | 0.4167 | 0.9485 | 0.8979 | 0.8621 |
| 3 | dw100 | 100 | −1500 | 115 | 0.9228 | 0.7203 | 8712.0 | 0.5052 | 0.9468 | 0.8929 | 0.8638 |
| 3 | dw50 | 50 | −1500 | 115 | 0.9217 | 0.7194 | 8832.0 | 0.4796 | 0.9471 | 0.8911 | 0.8591 |
| 3 | dw25 | 25 | −1500 | 115 | 0.9182 | 0.7194 | 9229.0 | 0.4747 | 0.9448 | 0.8871 | 0.8532 |
| 3 | dc3000 | 200 | −3000 | 114 | 0.9187 | 0.7208 | 9174.0 | 0.5052 | 0.9462 | 0.8914 | 0.8559 |
| 5 | base | 200 | −1500 | 113 | 0.9315 | 0.7208 | 7729.5 | 0.4335 | 0.9515 | 0.9000 | 0.8701 |
| 5 | **dw100** | 100 | −1500 | 114 | 0.9320 | 0.7208 | 7673.5 | **0.5411** | 0.9508 | 0.8951 | 0.8759 |
| 5 | **dw50** | 50 | −1500 | 114 | **0.9329** | 0.7194 | **7570.0** | 0.5023 | 0.9502 | 0.8924 | 0.8742 |
| 5 | dw25 | 25 | −1500 | 114 | 0.9310 | 0.7194 | 7786.0 | 0.4909 | 0.9485 | 0.8901 | 0.8705 |
| 5 | dc3000 | 200 | −3000 | 113 | 0.9287 | 0.7208 | 8045.5 | 0.5385 | 0.9495 | 0.8927 | 0.8685 |

**k = 5 beats k = 3 on EVERY metric on EVERY one of the five arms.** TRA
+0.0084 to +0.0128, AOGM −946 to −1443, Division F1 +0.016 to +0.036, SEG
unchanged. There is no arm where it costs anything. **Adopt
`max_children = 5`.**

**Against batch 1, the campaign has moved a long way.** `tricb1/dw100` (old
seg, k 3) was TRA 0.8030 / AOGM 22212.5 / DivF1 0.1965 / SEG 0.6779. The best
batch-2 arm is **TRA 0.9329 / AOGM 7570 / DivF1 0.5023 / SEG 0.7194** — AOGM
down **66 %**. Most of that is the `cpm2` segmentation (k 3 alone already
gives 0.9231), with k = 5 adding ~0.010.

#### RESULT 8 IS WRONG — ordinary links WERE k-starved, and the diagnostic could not see it

Result 8 concluded "`max_children` starves divisions, not ordinary links"
from `fn_edges_report.txt`: 0 or 1 "never candidates" out of 9700 GT edges on
every tricb1 arm. **That classification only covers FN edges whose two
endpoints BOTH matched**, and under seed-pruning a missing link is precisely
the case where they do not: the link's absence severs the lineage, so every
node below it goes unmatched and the edge lands in the unclassified
"FN edges (node unmatched)" bucket (1984 of them on `dw100`). The diagnostic
was structurally blind to the effect that mattered.

The AOGM decomposition says so unambiguously — and it reconstructs each
observed delta **exactly** (CTC weights FN 10 / FP 1 / NS 5 / FN-edge 1.5 /
FP-edge 1 / WS 1):

| arm | Δfn_nodes | Δfn_edges | Δfp_nodes | Δws_edges | ΔAOGM (reconstructed = observed) |
|---|---|---|---|---|---|
| base | **−84** | −90 | +35 | +5 | −946.0 |
| dw100 | **−89** | −105 | +22 | +7 | −1038.5 |
| dw50 | **−114** | −122 | +67 | +9 | −1262.0 |
| dw25 | **−132** | −132 | +72 | +8 | −1443.0 |
| dc3000 | **−101** | −109 | +48 | +7 | −1128.5 |

**89 % of the gain is FN NODES, not divisions.** Divisions are a net *cost* in
AOGM here (`ws_edges` rises +5 to +9). The mechanism is Result 6's
amplification: one repaired break restores ~17.8 GT nodes, so 84–132 recovered
nodes is **5–7 breaks repaired per arm** — the same order as the division
gain, because both come from the same extra candidate edges.

**The lesson is general: on a seed-pruned dataset, never conclude "the graph
is not the problem" from the both-endpoints-matched edge split.** Ask the
AOGM decomposition instead.

#### Result 9 predicted the division gain correctly

Result 9 measured +7 division hyperedges newly buildable at k = 5. Observed
**Division TP +7 on four of the five arms** (+4 on `base`). Division FP also
rose (+6 to +15), so Division F1 gains less than TP alone implies, but the
candidate-graph prediction transferred to the solved result almost exactly.

#### Selection — and an unresolved tension, again

- **TRA and AOGM pick `tricb2k5/dw50`** (0.9329 / 7570). TRA is TRIC's settled
  selection metric (2026-11-13).
- **Division F1 picks `tricb2k5/dw100`** (0.5411 vs 0.5023).
- The gap is **0.0009 TRA (103.5 AOGM points, 1.4 %) against 0.039 Division F1
  (7.7 % relative)**. This is batch 1's unresolved TRA-vs-DivF1 disagreement
  returning at the same place, and it should be decided deliberately rather
  than by whichever number is quoted first. **`dw100` is the better default if
  divisions are a headline**: it costs almost nothing on TRA and is the best
  arm on divisions.
- **The drift optimum MOVED with k.** At k = 3 the best is `base` (dw 200, the
  high edge of this range); at k = 5 it is `dw50`, **interior** between 25 and
  100. So extending downward (NEXT STEPS 4b) was justified and the axis is now
  bracketed at k = 5. The whole k = 5 spread is 0.0042 TRA — shallow, as
  expected; this axis is not where the remaining loss lives.
- **`survive` is again a bad ranking**: every k = 5 arm sits one lineage lower
  than its k = 3 twin while having 84–132 fewer FN nodes. Treat it only as a
  tripwire.

#### What this does NOT settle

`fn_nodes_report.txt` for these ten evals ran at the default
`proximity_threshold = 20.0` world units, which on TRIC is larger than one
cell (~17 px across) — the same trap as batch 1. **Do not quote the
segmentation-vs-solver split from them.** Every metric above and
`fn_edges_report.txt` are unaffected.

**k = 8 is now worth pricing again.** Result 9 dismissed it on a k(k-1)/2
estimate that measurement refuted (k = 5 cost +49 % hyperedges and +4.8 %
runtime, not +230 %). It would buy the last 2 of the 66 rescuable divisions —
but the real argument is that the *link* repair, not the division repair, is
what paid here, and that was never extrapolated past k = 5. One `dw50` run at
k = 8 would settle it cheaply.

### RESULT 12 — BATCH 3 SCORED: `dw100` + `division_weight 250` is the new best, and it RESOLVES the dw50/dw100 split (2026-11-19)

20 pruned evaluations. `python logs/tric_pruned_evals/collect_pruned.py --sweeps tricb3`

**All four controls reproduce EXACTLY**: `dw50_ad1000` and `dw50_dv0` both
return 0.9329 / 7570.0 / 0.5023 and `dw100_ad1000` / `dw100_dv0` both return
0.9320 / 7673.5 / 0.5411, matching batch 2 to the digit. `division_weight`
2.0 -> 0.0 changes **nothing at all**, confirming 2.0 was indistinguishable
from zero.

| arm | TRA | AOGM | DivF1 | TE | TF |
|---|---|---|---|---|---|
| `dw50_ad500` | 0.9311 | 7770.5 | 0.4865 | 0.8885 | 0.8693 |
| `dw50_ad1000` = `dv0` (batch-2 best) | 0.9329 | 7570.0 | 0.5023 | 0.8924 | 0.8742 |
| `dw50_ad2000` | 0.9322 | 7646.0 | 0.5243 | 0.8961 | 0.8789 |
| `dw50_ad3000` | 0.9319 | 7684.5 | 0.5000 | 0.8979 | 0.8794 |
| `dw50_ad4000` | 0.9302 | 7873.0 | 0.4974 | 0.8988 | 0.8783 |
| `dw50_dv250` | 0.9313 | 7743.0 | 0.5217 | 0.8971 | 0.8766 |
| `dw50_dv500` | 0.9309 | 7787.5 | 0.5226 | 0.8985 | 0.8732 |
| `dw50_dv1000` | 0.9030 | 10938.5 | 0.5818 | 0.8875 | 0.8403 |
| `dw50_dv2000` | 0.7749 | 25391.0 | 0.0000 | 0.7714 | 0.6570 |
| `dw100_ad500` | 0.9287 | 8045.5 | 0.5385 | 0.8927 | 0.8685 |
| `dw100_ad1000` = `dv0` | 0.9320 | 7673.5 | 0.5411 | 0.8951 | 0.8759 |
| `dw100_ad2000` | 0.9326 | 7602.0 | 0.5437 | 0.8972 | 0.8796 |
| `dw100_ad3000` | 0.9318 | 7689.5 | 0.5226 | 0.8984 | 0.8795 |
| `dw100_ad4000` | 0.9305 | 7839.0 | 0.5368 | 0.9012 | 0.8824 |
| **`dw100_dv250`** | **0.9334** | **7516.5** | **0.5490** | 0.9002 | 0.8809 |
| `dw100_dv500` | 0.9317 | 7704.0 | **0.5744** | 0.9045 | 0.8824 |
| `dw100_dv1000` | 0.9082 | 10353.0 | 0.5714 | 0.8921 | 0.8462 |
| `dw100_dv2000` | 0.7772 | 25122.5 | 0.0000 | 0.7738 | 0.6607 |

#### THE dw50/dw100 DECISION IS CLOSED — dw100

`dw100_dv250` beats **every** dw50 arm on TRA (0.9334 vs the best 0.9329) **and
on Division F1** (0.5490 vs 0.5023). The batch-2 tension — dw50 won TRA by
0.0009, dw100 won Division F1 by 0.039 — disappears once `division_weight`
is allowed to move: dw50 is simply worse at every division penalty.
**Operating point: `drift_weight` 100, `drift_constant` −1500,
`appear` = `disappear` 1000, `division_weight` 250, `max_children` 5.**

#### appear/disappear is NOT a lever — my Result 11 priority was WRONG

Result 11 called appear/disappear "the real untuned counterweight" and put it
second overall, reasoning from the fact that 100 % of candidate edges carry
negative cost so appear/disappear alone decides link-versus-start+end. The
logic holds; the magnitude does not. **The whole axis spans 0.0027 TRA at
dw50 and 0.0039 at dw100**, with an interior optimum at the value it was
already set to (1000 at dw50; 2000 at dw100, worth +0.0006). An argument that
a knob is *structurally* decisive says nothing about how much the objective
actually moves along it.

**TE and TF disagree with TRA on this axis and rise monotonically with
appear** (dw100: TE 0.8927 -> 0.9012, TF 0.8685 -> 0.8824 from ad500 to
ad4000) while TRA peaks at 2000. Longer tracks, more total error. TRA is the
settled metric, so this does not change the choice, but do not quote the axis
as flat on every metric.

#### division_weight: a narrow interior optimum with a cliff just past it

`dv250` is the best point and `dv500` buys the most divisions; beyond that it
collapses. The decomposition says exactly why:

| arm | fn_nodes | fp_nodes | fn_edges | DivTP | DivFP | AOGM |
|---|---|---|---|---|---|---|
| `dw100_dv0` | 587 | 310 | 793 | 56 | 60 | 7673.5 |
| **`dw100_dv250`** | **574** | 305 | **781** | 56 | 57 | **7516.5** |
| `dw100_dv500` | 594 | 281 | 796 | 56 | **48** | 7704.0 |
| `dw100_dv1000` | **835** | 182 | 1024 | 48 | 29 | 10353.0 |
| `dw50_dv2000` | **2158** | 67 | 2302 | **0** | 0 | 25391.0 |

**Division TP is pinned at 56 from dv0 through dv500** while FP falls
60 -> 57 -> 48, so up to dv500 the penalty removes *only* false divisions.
Past that it starts refusing true ones, and each refused division severs a
daughter lineage from its seed — which the 17.7x amplification turns into
hundreds of FN nodes (835 at dv1000, 2158 at dv2000). **`division_weight` is
not a soft precision dial: beyond ~500 it is a lineage-severing switch**, and
`dv2000` takes no divisions at all.

So **`dv500` is the arm to pick if Division F1 is the headline** (0.5744,
+0.072 over the batch-2 best, for −0.0017 TRA). `dv250` if TRA is. Unlike
batch 2's tension, both now sit on the same drift setting.

#### A 2D round is needed, and it is only two runs

Both axes moved off their reference at dw100 — appear to 2000, division_weight
to 250 — and the division axis was swept at `appear` = 1000, so the joint
point was never tested. Of the 2x3 grid {ad 1000, 2000} x {dv 0, 250, 500},
**four cells already exist** and only `(ad2000, dv250)` and `(ad2000, dv500)`
are missing. Run those two at dw100 before adopting anything; the expected
gain is ~0.001 TRA, so this closes the axis rather than opening one.

#### Perspective — the cost axes are now exhausted

Batch 3 moved TRA 0.9329 -> 0.9334 (+0.0005) and AOGM 7570 -> 7516.5. Division
F1 gained more (0.5023 -> 0.5490, or 0.5744 at dv500), which is the point of
the batch. But **every remaining cost knob is now swept and the total headroom
in them is ~0.001 TRA.** Result 11's estimate stands: **gap-closing skip edges
are ~50 % of the remaining AOGM** and are the only lever left with order-of-
magnitude headroom. Everything else is polish.

### BATCH 3 — how it was run (SCORED in RESULT 12; nothing here is outstanding)

Request `tricb3_20261119-182056`, 20 runs / 40 jobs, all tracking DONE, all
20 pruned evaluations submitted and scored the same day (RESULT 12).

**Each job PRUNED ITS OWN RUN and then evaluated it**, so unlike batches 1-2
there was no separate pruning pass — reuse this pattern:

    bash logs/tric_pruned_evals/submit_tricb3_pruned_evals.sh

Configs `scratch_configs/evaluation/Fluo-N3DL-TRIC/pruned_b3/<label>.toml`;
the prune/eval combination was dry-run validated on `dw50_ad2000`. Then:

    python logs/tric_pruned_evals/collect_pruned.py --sweeps tricb3

**Not re-runnable as is**: `prune_to_ctc_seeds` calls `Dataset.check_new_run`,
which refuses an existing run, so drop the prune from a job that is resubmitted
after failing post-prune.

#### PREDICTION FALSIFIED — raising appear/disappear REDUCES divisions

The batch-3 spec predicted that raising `appear`/`disappear` at fixed
`division_weight` would RAISE false divisions, reasoning that a division beats
"link one daughter + appear the other" by `appear - division_weight - Δdrift`.
**The opposite happened.** Unpruned Division FP over the appear axis at dw50:
2890 (ad500) -> 2843 (1000) -> 2275 (3000) -> 2194 (4000), with Division TP
falling 54 -> 48 alongside.

The local incentive is real but swamped by a global one: raising appear/
disappear makes every track expensive to start, so the whole solution gets
sparser (unpruned fp_nodes 283 761 -> 278 991), and fewer tracked objects means
fewer divisions of either kind. **When a knob changes how much is tracked at
all, reason about the solution size before reasoning about any per-edge
trade.**

#### Shape of the two axes (UNPRUNED — trends only, never quote these numbers)

- **`division_weight` is bracketed, and 2000 is past the end**: at dv2000 the
  solver takes **no divisions at all** (TP 0, FN 91) and starts mis-linking
  instead (fn_edges 377 -> 435, ws_edges 27 -> 69). The usable range is below
  that. Division FP falls monotonically 2843 -> 2617 -> 2413 -> 1758 (dv0 ->
  250 -> 500 -> 1000) while TP holds at 54 through dv500 and only drops at
  dv1000 (49). **dv250-dv500 is where precision is bought without paying TP**,
  which is what Result 11 said the Division F1 deficit needed.
- **`dv0` reproduces `ad1000`** to within 1-2 counts on every term, confirming
  `division_weight = 2.0` is indistinguishable from 0 as expected.
- **appear/disappear raises unpruned fn_nodes** (135 -> 157 at dw50) while
  cutting fp_nodes. **Expect the PRUNED numbers to disagree in sign**: the
  `dw50_ad2000` prune dry run retains **9568 GT nodes against `ad1000`'s
  9378**, i.e. better coverage, because what matters after seed-pruning is
  whether a lineage stays attached to its seed, not how many objects were
  tracked overall. This is exactly why the unpruned evals are not the
  selection numbers.


### RESULT 11 — WHERE THE REMAINING ERROR IS at the batch-2 operating point (2026-11-19)

Break analysis (Result 6's method) re-run on `tricb2k5/dw50` and `dw100`
against the `cpm2` fragments. Both arms give the same picture; `dw50` shown.

**AOGM 7570 decomposes as:**

| term | count | AOGM pts | share |
|---|---|---|---|
| **fn_nodes** | 575 | **5750** | **76.0 %** |
| fn_edges | 782 | 1173 | 15.5 % |
| fp_nodes | 337 | 337 | 4.5 % |
| ns_nodes | 52 | 260 | 3.4 % |
| ws_edges | 49 | 49 | 0.6 % |
| fp_edges | 1 | 1 | 0.0 % |

**The FN nodes trace to just 28 break events, amplified 17.7x:**

| break class | breaks | GT nodes lost | AOGM pts | share of 7570 |
|---|---|---|---|---|
| **1-frame detection gap** | 12 | 288 | 2880 | **38.0 %** |
| **2-frame detection gap** | 3 | 90 | 900 | **11.9 %** |
| fragment present (link failure) | 11 | 131 | 1310 | 17.3 % |
| ≥3-frame detection gap | 2 | 22 | 220 | 2.9 % |
| **total** | **28** | **496** | 4960 | 65.5 % |

(`dw100`: 27 breaks, 509 nodes, 18.9x — same structure, one fewer link
failure and 13 more nodes lost.) The positional join counts 496 uncovered
against the matcher's 575 `fn_nodes`; the 79-node difference is GT markers
landing on a predicted object the CTC matcher still refuses.

**Batch 1 had 91 breaks and 1618 lost nodes; this has 28 and 496.** `cpm2`
plus k = 5 removed two-thirds of the breaks.

#### The segmentation is nearly exhausted — and that is what makes gap-closing the lever

**Only 32 of 9823 GT nodes have no fragment at all** in `cpm2` (positional
join) — 0.33 %. Those 32 isolated dropouts cause 17 of the 28 breaks and,
through 17.7x amplification, **400 lost GT nodes**. The whole remaining loss
is a handful of one-frame flickers, multiplied.

**So gap-closing (skip) edges are worth ~50 % of the current AOGM** — the 1-
and 2-frame gaps, 15 breaks and 378 nodes. Bridging them recovers everything
below the break except the ~18 nodes actually inside the gap frames:
~360 nodes ≈ 3600 points. With AOGM_0 ≈ 112 800 (derived from
7570/(1−0.9329), and confirmed by batch 1's 22212.5/(1−0.8030) = 112 754),
that is **TRA 0.9329 → ≈ 0.965** as an upper bound. It is still NEXT STEPS 8,
still a `mhat_dicty` change, and still needs its own cost (drift over a
2-frame skip is ~2x a normal step). Cheap first measurement: allow 1-frame
skips only and count how many of the 12 the ILP takes.

#### TESTED AND REJECTED: the flattened markers do not explain these misses

Frames 21/31/34/39 have markers flattened onto the SEG annotation plane, and
frame 31 alone produces **6 of the 28 breaks**, so the obvious hypothesis was
that the marker sits at the wrong z and the cell is segmented elsewhere in the
column. **It is not.** Reading the full z column at each missed node's (y, x):
**29 of the 32 have an EMPTY column** — nothing is segmented anywhere along z
at that position (only 2 of 7 on flattened frames, 1 of 25 elsewhere, find a
fragment at another z). These are **genuine detection dropouts**, and the
error budget above is real, not a GT artifact. Do not write off the frame-31
cluster.

#### What is and is not worth tuning, measured on the current pool

**Only `drift` is active.** area, intensity, curvature, cohesion and adhesion
all have weight = constant = 0, so `add_costs` skips them.

On the 742 614 candidate edges of the cpm2 graph:

| attribute | mean | std | std/mean |
|---|---|---|---|
| drift_dist | 5.77 | 4.86 | 0.84 |
| area_diff | 0.47 | 0.50 | 1.06 |
| intensity_diff | 16.62 | 22.64 | 1.36 |

Both area and intensity clear the std/mean > 0.3 bar, so they are not
statistically inert — but Result 5's contest analysis is the better guide
(ceiling 162 links, measured gain ~17). One confirmatory arm at most.

**At `dw50`/`dc −1500` the drift cost has mean −1212, std 243, and 100 % of
candidate edges are negative.** No edge is discouraged at all: drift only
*ranks* edges, it never gates them. At dw200 the sign flips beyond ~7.5 units,
which is why the optimum moves with k and why the whole dw axis spans only
0.0042 TRA. **`appear`/`disappear` is therefore the real untuned counterweight**
— linking instead of start+end saves 2000 against a mean edge cost of −1212 —
and it has been held at 1000 since batch 1 and **never swept on `cpm2`**. It
trades directly against the 76 % of AOGM that is FN nodes.

**`division_weight` has also never been swept on `cpm2`** (2.0 throughout,
chosen when only 42 divisions were resolvable; 67 are now). The Division F1
deficit is mostly PRECISION: `dw50` has TP 54 / FP 70 / FN 37, `dw100`
TP 56 / FP 60 / FN 35. Reaching the TP ceiling of 67 at unchanged FP gives
F1 ≈ 0.62; halving FP at unchanged TP gives ≈ 0.63. **Cutting false divisions
is worth more than finding true ones.**

#### Priority order

1. **Gap-closing skip edges — ~50 % of AOGM.** Core change, measure before building.
2. **`appear`/`disappear` on cpm2** — untouched, and the direct counterweight to the dominant error term.
3. **`division_weight` on cpm2** — untouched; target the 60–70 false divisions, not the TP ceiling.
4. **Link failures (17.3 %)** — 11 breaks with a fragment present; partly cost, partly candidate graph. `max_children = 8` is cheap to re-price here (Result 10).
5. **Segmentation round 3** — only 0.33 % of GT nodes lack a fragment, but those 32 cost 400 nodes. Lower ceiling than it looks, and skip edges recover the same loss without it.
6. **area / intensity** — one confirmatory arm inside a batch that is running anyway.

### THE ULTRACK COMPARISON NUMBER FOR TRIC — read from the TEXT, not the figure (2026-11-19)

Ultrack = Bragantini et al., *Nat Methods* 22:2423-2436 (2025),
doi:10.1038/s41592-025-02778-0 (PMC12615266), found via PubMed.

**Extended Data Fig. 2d does not need to be read off the axis — the main text
states its values in prose.** On "the cartography dataset from the CTC"
(= Fluo-N3DL-TRIC, the Tribolium projection), tracking accuracy with and
without flow registration:

| Δt | unregistered | registered |
|---|---|---|
| 10 | 0.443 | 0.623 |
| 5 | 0.571 | 0.756 |
| **1 (native cadence)** | **0.927** | **0.929** |

The Δt = 1 pair is quoted as "similar results were obtained (0.927 versus
0.929)". Clauses (i) and (ii) both read *unregistered -> registered*, so by
parallel construction **registered = 0.929**. The ambiguity is 0.002 and
changes nothing.

**The metric is directly comparable to ours**: the paper's TRA is the standard
CTC `1 - AOGM/AOGM_0` with the same weights (NS 5, FN 10, FP 1, FP-edge 1,
FN-edge 1.5, WS 1), computed with the CTC binaries plus traccuracy.

**DO NOT CONFUSE THIS WITH 0.754.** Extended Data Table 1 gives Ultrack a
**0.754 _combined_ score** (the average of TRA and SEG) for the projection
dataset on the CTC **challenge test sequences**. That is a different quantity
on different data. Our combined on `tricb2k5/dw50` is (0.9329 + 0.7194)/2 =
**0.826**, but it is on the public training sequence 01, so it must not be
quoted against 0.754 either.

**WHICH SEQUENCE IS UNRESOLVED, and it matters.** Neither the main text nor
the Extended Data Fig. 2 caption ("Comparative analysis of tracking accuracy
for registered and unregistered data across different cell velocities (Δt)")
names 01 or 02.

**Circumstantial evidence says 02** — treat as inference, not fact. The
public GT holds **01 = 65 frames / 305 tracks / 123 frame-0 markers** and
**02 = 210 frames / 242 tracks / 196 frame-0 markers**. Subsampling at Δt = 10
leaves **7 frames of 01 but 21 frames of 02**; a 7-frame tracking benchmark is
too thin to produce the quoted spread, so the experiment was most likely run
on 02. Settling it needs the authors' reproducibility repo or an email.

**Where we stand.** `tricb2k5/dw50` is **TRA 0.9329** and `dw100` **0.9320**,
on 01, pruned to the 123 frame-0 seeds, against the 65-frame GT — versus
their **0.929**. So we are at parity, marginally ahead, with caveats that are
larger than the 0.004 gap:

- their 0.929 is one arm of a registration ablation, not necessarily their
  best-tuned TRIC result;
- the sequence may be 02, which is **held out** here;
- our TRA comes from our own geff conversion and our own `prune_to_ctc_seeds`,
  not the CTC binaries;
- 0.004 is inside the spread of our own drift axis (0.0042 across k = 5).

**Do not spend the 02 holdout to chase this.** We have `02_GT` but no 02 raw
zarr: it would need ingest, ~11 h of segmentation, tracking and eval, and it
burns the held-out set. The protocol already calls for exactly one 02 run
*after* the operating point is settled — fold the comparison into that run
rather than making it the reason for it.

**Independent corroboration of RESULT 2, worth citing.** At native cadence
registration buys Ultrack **+0.002** (0.927 -> 0.929). We measured the same
thing independently on TRIC and run `flow_result = ""` (Result 2: Farneback
correction made the residual *worse*, 0.818 -> 0.911). Two methods agreeing
that frame-to-frame registration is a wash at Δt = 1 on this dataset is a
stronger statement than either alone, and the Δt = 5 and 10 columns say what
we would gain if TRIC were ever subsampled.

### THE CELLPROB AXIS IS CLOSED — `cpm3` / `cpm4` ran 2026-11-18, and -2 is an interior optimum

Submitted 2026-11-18 ~13:56 (jobs 155548266/155548268 dense, 155548271/155548273
control); three seg jobs ran 5638-5794 s at ~16.5 GB, the control `cpm4` took
7775 s, all four `Successfully completed`.

**Dense window t 40-49 (1653 markers) — the full cellprob axis:**

| arm | cp | recall | misses | over_merge | collision | pool/frame | div resolved | FUSED |
|---|---|---|---|---|---|---|---|---|
| base | 0 | 0.9026 | 161 | 0.0000 | 0.0133 | 4831 | 13/25 = 0.520 | 1 |
| cpm1 | −1 | 0.9583 | 69 | 0.0000 | 0.0169 | 4965 | 19/25 = 0.760 | 1 |
| **cpm2** | **−2** | **0.9879** | **20** | **0.0080** | 0.0181 | 5051 | **24/25 = 0.960** | **1** |
| cpm3 | −3 | **1.0000** | **0** | **0.0405** | 0.0194 | 5127 | 23/25 = 0.920 | **2** |
| cpm4 | −4 | **1.0000** | **0** | **0.1639** | 0.0194 | 5224 | 23/25 = 0.920 | **2** |

Control-window over_merge for the same arms: 0.0000 / 0.0000 / 0.0008 /
**0.1016** / **0.4512**.

**Control window t 0-9 — COMPLETE, all four arms scored:** every arm holds
recall 1.0000 and collision 0.0000. over_merge is 0.0000 for all nine round-2
arms, 0.0008 for cpm2, **0.1016 for cpm3** and **0.4512 for cpm4** — 127x and
564x cpm2, on frames where there is nothing to gain. The control window did
exactly the job it was built for: it is blind to the recall gain that makes
cpm3/cpm4 look perfect on the dense crop, and it reports the damage instead.

**This retires the "not comparable" caveat on the pilot's -4 result.** The
pilot measured over-merge **0.42** at -4 on these same frames against
`cell_volume = 1263`, the GT hand outline; re-measured at the corrected 2731 it
is **0.4512**. The fusion at -4 is gross enough that the volume threshold
barely moves the number, so the pilot's call on -4 was right all along — only
its reading of -2 was wrong, and for the reason round 2 identified (it scored
*tightness* on frames where recall was already saturated).

#### Why -2 wins, and it is not a close call

**Recall saturates at -3, so the dense crop stops discriminating.** cpm3 and
cpm4 both reach 1.0000 — the same ceiling the pilot hit on frames 0-9, now
reached on the window that replaced it. Recall cannot rank these two at all.

**The pool is nearly flat while over_merge explodes.** cpm2 -> cpm3 is +76
objects/frame for 5x the over-merge; cpm3 -> cpm4 is +98 more for **zero**
additional markers and 4x again. A permissiveness step that fuses candidates
without adding many is growing existing masks, not finding new nuclei. Compare
cpm2, which bought 141 recovered markers at over_merge 0.0080 with `FUSED`
unchanged — the additions there were whole nuclei.

**`FUSED` moves off 1 for the first time in the campaign.** It was 1 for every
one of the nine round-2 arms, base included, and becomes **2** at -3 and -4. A
daughter pair that cpm2 keeps on separate fragments is fused below -2, and
division resolution falls 24/25 -> 23/25. This is the failure `over_merge_rate`
at `cell_volume = 2731` is structurally blind to, and it is the one that costs
divisions and drives the under-segmentation behind Result 4 and Result 6.

So the trade from -2 to -3 is **+20 markers, −1 division, FUSED 1 -> 2,
over_merge 5x dense and 127x control**, and -4 is worse for nothing.
**`cellprob_threshold` has an interior optimum at -2. The axis is CLOSED** —
and `tricfull1/runs/cpm2`, running on the full movie since 13:52, is at the
right value and does not need repeating.

Note how the three scorers divided the work: recall saturated and could not
rank, `over_merge_rate` + pool size caught the fusion, and
`division_detectability.py` named what it cost. Ranking on recall alone would
have picked cpm4.

### (superseded by the result above) The edge of the cellprob axis — `cpm3` / `cpm4`, READY TO SUBMIT

    bash logs/tric_seg_sweep/submit_tricseg2_cpm_edge.sh      # from a LOGIN NODE

`cpm2` won round 2 **at the edge of the swept range**, so -2 is not yet an
optimum. This adds `cpm3` (-3) and `cpm4` (-4) as two more labels in the
**existing** `tricseg2` (dense, t 40-49, ranks) and `tricseg2s` (control,
t 0-9, vetoes) sweeps, so each is scored against its own `base` with no re-run.
One script submits both windows; the pair is the experiment and neither window
is interpretable alone.

- dense spec: `scratch_configs/sweeps/tricseg2_tric_01f40_49.toml`, two
  `[[runs]]` blocks appended. The twin
  `scratch_configs/sweeps/tricseg2s_tric_01short.toml` is **generated** —
  `python logs/tric_seg_sweep/make_twin_spec.py` was re-run, and it verifies
  the two arm tables are byte-identical (11 arms now). Do not hand-edit it.
- `--only cpm3 cpm4`; the nine finished arms are left alone and their configs
  re-checked against what they ran with (`c71bc44`). Dry-run validated on both
  windows; each generated config differs from `cpm2.toml` in `cellprob_threshold`
  and `exp_uid` only.
- four 12-slot `gpu_a100` jobs, 4 h, plus four 4-slot CPU det jobs. cpm2 took
  6175 s / 16.6 GB on these crops, base 6386 s / 16.5 GB.
- the collect jobs will again likely be **rejected** (the nine 2026-11-17 det
  ids are purged); the script runs the second window regardless and prints the
  by-hand collect commands.

**Read it on the guardrails, not on recall.** Pool size explains almost the
entire round-2 ranking (Pearson 0.986 against recall), so more recall from a
lower cellprob is the expected, uninformative outcome. `cpm2` is the only arm
that has ever moved `over_merge_rate` (0.0000 → 0.0080 dense, 0.0000 → 0.0008
control) and `FUSED` has stayed at 1 for every arm, base included, so **FUSED,
`collision_rate` and `over_merge_rate` are the sensitive columns** — and the
control window carries the most weight, because it cannot improve on recall
1.0000 and damage is the only thing it can report. Run
`division_detectability.py` on the dense window too: daughter-pair fusion is
precisely what `over_merge_rate` at `cell_volume = 2731` is blind to, and it is
what a too-permissive cellprob costs.

**The pilot's "-4 fuses cells, over-merge 0.42" does not settle `cpm4`** — it
was scored against `cell_volume = 1263`, the GT hand outline, since corrected
to the measured one-cell volume of 2731.

**What the outcome means for the run on the GPU.** If -3 or -4 beats -2 on
recall *and* holds both windows' guardrails, `tricfull1/runs/cpm2` is not the
operating point and that ~11 h run has to be repeated at the better value
before tracking is tuned on it. If they fuse, -2 is confirmed as an interior
optimum and the cellprob axis is closed.

### (superseded by "What to run next" above) Then tracking — the `tricb1` recipe with one key changed

`seg_result = "sweeps/tricfull1/runs/cpm2"`, `flow_result = ""` (Result 2: flow
is a wash on TRIC), prune to the 123 frame-0 seeds, evaluate against the
65-frame GT at `01_cells/gt/ctc/`. Two things to fold into that batch, both
already decided:

- **the drift axis must extend DOWNWARD** — `dw100` won batch 1 at the bottom
  edge of the swept range, so `drift_weight` 50 and 25 at
  `drift_constant = -1500` (NEXT STEPS 4b);
- **`max_children = 3` is the cheap candidate-graph win** — 5 of the 6
  graph-lost divisions are missing one parent→daughter edge (Result 4, NEXT
  STEPS 6). It rebuilds the graph, so it needs its own run.

Batch 1's costs were tuned on base's pool and cpm2's is ~4.5 % larger, so do
not assume `dw100` transfers — re-check it on the new pool before treating it
as the operating point. That is a re-tuning point, **not** a reason to expect
the bigger pool to track worse; see the correction below.

## HANDOFF — 2026-11-16, for a fresh cluster agent

Everything launched on 2026-11-13 and 2026-11-16 has landed, **including the
first full-movie cost batch `tricb1`, which is now fully scored**: pruned to
the 123 frame-0 seeds and evaluated against the 65-frame GT. The winner is
`dw100` at **TRA 0.8030**, at the bottom edge of the swept range. The 10-frame
pilot crop is **saturated** and must not be tuned on again.

Two measurements this session closed the two questions that were open on the
ILP: **divisions are lost at detection, not in the solver** (Result 4, the ILP
takes 35 of the 36 it is offered) and **`area_diff`/`intensity_diff` do
discriminate correct links but the whole edge-cost axis has 1.75 % headroom**
(Result 5). Together they say the remaining loss is upstream of the ILP, so
the next move is segmentation, not another cost batch.

**Result 6 (2026-11-17) sizes that loss and finds a second lever.** 82 % of
AOGM is FN nodes and only 0.17 % is division semantics; the 1831 FN nodes trace
to **91 break events**, each costing ~18 GT nodes because CTC-seeded pruning
drops a severed lineage for the rest of the movie. 86 % of the breaks are a
frame with no candidate fragment — but **60 of the 91 are a gap of only one or
two frames, worth 62 % of the loss, and MHAT builds no skip edges**, so a
one-frame dropout is unrecoverable by construction. Segmentation recall at
t >= 30 and gap-closing edges are now the two things worth doing.

Start at "PRUNED RESULTS", then NEXT STEPS. Read "Closed — do not re-sweep"
and "Traps" before touching anything.

### STATE AT HANDOFF (2026-11-16, updated 17:15 — batch 1 is SCORED)

**`tricb1` LANDED AND IS SCORED** — the tracking batch (request
`tricb1_20261116-184707`) finished clean, all five runs were pruned, and the
five pruned evaluations completed at 17:12. **Winner `dw100`, TRA 0.8030.**
(The session that launched the batch crashed at ~14:48 after pruning only
`base`; the rest was done in the following session.) See "PRUNED RESULTS".

| | job | state |
|---|---|---|
| `tricfull1_seg_base` | 155394011 | **DONE**, 10 h 42 m (82 771 s CPU) on `gpu_a100`. det `155394012` (412 s) and collect `155394013` both clean. Results below. |
| `tricflow1` | 155394040 | **DONE in 13 min**, not the 4 h estimated. 2D and 3D both `completed = true` at `01_cells_short/opticalflow/{2d,3d}/tricflow1`. |
| `trictrk1_noflow` | 155394041 | **DONE**, evaluated 2026-11-16 — TRA 0.9994. |
| `trictrk2_flow` | — | run interactively 2026-11-16 on the session node (~7 min, Gurobi optimal in 6.4 s), evaluated. **Metrics bit-identical to `trictrk1_noflow`.** |
| `tricb1` (5 track + 5 eval) | 155408194–155408203 | **ALL DONE.** Tracking ~19–20 min each, ≤ 7.4 GB, Gurobi optimal. Unpruned evals done. |
| `tricb1` pruning | — | **ALL FIVE DONE 2026-11-16** on the session node. |
| `tricb1` pruned evals | 155411194–155411199 | **ALL FIVE SCORED 17:12** (metrics ~12 min; diagnostics run on afterwards). **`dw100` wins, TRA 0.8030, at the edge of the range.** See PRUNED RESULTS. |
| division / edge-attribute analysis | — | **DONE 2026-11-16**, Results 4 and 5. |

### BATCH 1 IS SCORED — the pruned evaluations (submitted 17:00, done 17:12)

Jobs **155411194 (base), 155411195 (dw400), 155411196 (dw100), 155411197
(dc3000), 155411199 (dc750)**, 4 slots / 4 h each on `local`. Metrics were
final ~12 min after submission; the jobs then spend most of their wall time in
the fn_nodes diagnostic (`base` 558 s, `dc3000` 511 s, `dw400` 1577 s). All
five exited clean — their stderr is only tqdm bars and four benign traccuracy
`UserWarning`s (regionprops fallback, and "already calculated" where
`f1_aogm` reuses the CTC annotations).
Logs at `01_cells/tracking/sweeps/tricb1/logs/pruneval_<label>.<id>.log`;
results in
`runs/<label>_ctcseeded/evaluation/tricb1_pruned_ctc+f1_aogm+track_overlap_<stamp>/`
with diagnostics beside them.

Re-read the table any time with (inside the sandbox — it only reads JSON, no
cluster access needed):

    python logs/tric_pruned_evals/collect_pruned.py

**Watching these jobs: use the filesystem, not LSF.** `bjobs` is blocked in
the agent sandbox and `bhist` hangs on this node. A job is finished when its
`track_metrics.json` exists; the LSF epilogue line `Successfully completed`
lags it by the time the diagnostics take to write.

#### PRUNED RESULTS — all five landed 2026-11-16 17:12

**This is the first real selection number TRIC has ever had on the full
movie.** Scored on the 65-frame GT, pruned to the 123 frame-0 seeds, CTC
matcher.

| run | dw | dc | **TRA** | DET | LNK | AOGM | fn_nodes | fn_edges | Div F1 | Det F1 | TE | TF | survive |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `dw100` | **100** | −1500 | **0.8030** | 0.8062 | 0.7818 | **22212** | **1831** | **2091** | 0.1965 | 0.8695 | 0.7687 | 0.6754 | 97 |
| `dc750` | 200 | **−750** | 0.8001 | 0.8037 | 0.7757 | 22546 | 1859 | 2154 | 0.1384 | **0.8717** | **0.7744** | 0.6750 | 95 |
| `base` | 200 | −1500 | 0.7982 | 0.8015 | 0.7754 | 22764 | 1876 | 2160 | 0.1566 | 0.8677 | 0.7698 | 0.6741 | 98 |
| `dc3000` | 200 | **−3000** | 0.7897 | 0.7927 | 0.7695 | 23720 | 1966 | 2217 | **0.2118** | 0.8620 | 0.7606 | 0.6624 | 96 |
| `dw400` | **400** | −1500 | 0.7566 | 0.7595 | 0.7377 | 27446 | 2317 | 2532 | 0.1333 | 0.8493 | 0.7371 | 0.6201 | 84 |

SEG is 0.6779 for all five (it is read off the unpruned runs, which share a
segmentation) — confirming the `seg_track_result` fix landed, and confirming
SEG cannot break a tie here.

**`dw100` wins on TRA, and it is AT THE EDGE of the swept range.**
`drift_weight = 100` is the lowest value tested, so batch 2 must extend
downward (50, 25) before this is called an optimum. The top four are within
0.013 TRA of each other, so the axis is shallow — only `dw400` is decisively
out, and doubling the weight is the one clearly harmful move.

**Division F1 picks a different arm: `dc3000` (0.2118), which is 4th on TRA.**
Encouraging edges harder recovers divisions (Div TP 18 vs 13) while costing
detections (fn_nodes 1966 vs 1876). TRA is the settled selection metric, so
`dw100` is the choice — but note the two metrics genuinely disagree here, and
if divisions become the headline number that tension has to be resolved
explicitly rather than by picking whichever is higher.

#### CAVEAT on the fn_nodes diagnostic in these five evals

They ran with **`proximity_threshold` at its default 20.0 world units**,
because the configs set no `[diagnostics] proximity_threshold` and the CTC
matcher contributes no threshold of its own (the fallback chain is
`fn_proximity_threshold` -> `point_threshold` -> 20).

**On TRIC 20.0 is larger than a cell.** One cell is 2731 voxels, about 17 px
across, and the GT markers are seeds, not outlines. So "a fragment within 20"
can be the *neighbouring* nucleus, which inflates "solver miss" at the expense
of "segmentation miss" in `fn_nodes_report.txt`. **Do not quote that split from
these runs**; `fn_edges_report.txt`, the histograms and every number in the
table above are unaffected. If the split is wanted, re-run one eval with
`[diagnostics] proximity_threshold` set to something under half the ~26 px
marker spacing — and note this is the same trap recorded for DRO, where a
20 µm default made the classification meaningless.

#### CORRECTION — lineage survival is NOT a ranking proxy

Earlier in this session the survival column was proposed as a free pre-eval
ranking. **The pruned TRA shows that was wrong.** `base` has the best survival
(98/123) and is only 3rd on TRA; `dw100` wins TRA with 97 and `dc750` is 2nd
with 95. Survival correctly identified `dw400` as the bad arm and nothing else.

Use it as a **tripwire for a broken arm**, not a ranking. The quantity that
does track TRA exactly here is **pruned `fn_edges`** (2091 < 2154 < 2160 <
2217 < 2532, the TRA order precisely), which is unsurprising since AOGM is
dominated by it — but that is only available after the eval, so it is a
sanity check, not a shortcut. **Unpruned `fn_edges` is not a proxy either**: it
ranks `dc3000` best and `dc750` 4th, both wrong.

**Lineage survival already ranks the arms**, before any metric is computed —
it is the ceiling on pruned TRA, and it is free (`ctc_prune_report.json`):

| run | dw | dc | lineages reaching the last frame |
|---|---|---|---|
| `base` | 200 | −1500 | **98 / 123** |
| `dw100` | 100 | −1500 | 97 / 123 |
| `dc3000` | 200 | −3000 | 96 / 123 |
| `dc750` | 200 | −750 | 95 / 123 |
| `dw400` | 400 | −1500 | **84 / 123** |

`base` is top on this column — **but the pruned TRA below shows that does not
make it the best arm** (`dw100` wins). See "CORRECTION — lineage survival is
NOT a ranking proxy". Keep this table only as a tripwire: an arm that loses
lineages wholesale, like `dw400`, is genuinely broken.

It does get one thing right that the unpruned table hid: `dw400` and `dc750`
looked interchangeable on unpruned fn_edges (1111 vs 1107) but lose 39 and 28
lineages, and the pruned TRA confirms they are far apart (0.7566 vs 0.8001).
Doubling the weight is much worse than halving the constant.

Select on **TRA** (settled 2026-11-13) and report the full set. Division F1
becomes readable for the first time on these pruned results — but read it with
Result 4 in hand, because even pruned, most predicted divisions sit on cells
the GT never annotated.

Still open after that, in the order NEXT STEPS gives them: seg round 2 scored
on the dense frames (items 3 and 7), and `max_children` (item 6). Batch 2 of
cost tuning is **not** the next thing — Results 4 and 5 both say the remaining
loss is upstream of the ILP.

### PRUNING — done 2026-11-16, all five runs

All five `tricb1` runs are now pruned to the 123 frame-0 CTC seeds, at
`sweeps/tricb1/runs/<label>_ctcseeded`. ~3.5 min each, ~1.2 GB, frame by frame
(`prune_to_ctc_seeds` never holds the 14 GB volume), so this is safe to run on
a session node. Driver: `logs/tric_divisions/` was for the analysis; the prunes
were four calls to

    python scripts/05_evaluation/prune_to_ctc_seeds.py \
        scratch_configs/evaluation/Fluo-N3DL-TRIC/01_cells_eval.toml \
        --track-result sweeps/tricb1/runs/<label>

**The pruned evaluations then had to be submitted** (done 2026-11-16, scored
in "BATCH 1 IS SCORED" above) — they need ~14.5 GB,
which a 1-slot interactive session cannot hold (the dense 65-frame uint32
volume alone is 14.04 GB). Ready to run outside the sandbox:

    bash logs/tric_pruned_evals/submit_tricb1_pruned_evals.sh

It submits five 4-slot / 4 h jobs on `local`, one per run, from the per-run
configs in `scratch_configs/evaluation/Fluo-N3DL-TRIC/pruned/<label>.toml`
(diagnostics on, `gt_drift` off because it raises on `flow_result = ""`).

**Trap found in the config the crashed session left behind.**
`01_cells_eval.toml` had `seg_track_result = "sweeps/tricb1/runs/base"`.
`evaluate_tracks.py` resolves that key as `<run dir>.parent / <value>`, i.e. a
**sibling run name**, so the correct value is just `"base"`. A wrong value does
not raise — it prints `Skipping SEG` and the evaluation silently reports no
SEG at all. Fixed in that config and in all five new ones.

### BATCH 1 RESULTS — unpruned, for SEG and FP counts only

Read **SEG** here and nothing else. TRA and DET are **0.0000 for every run**,
exactly as predicted: ~271 000 FP nodes against 9823 GT markers, because the
GT annotates ~12 % of real nuclei. `track_purity` (~0.031) is an artifact of
the same thing.

| run | dw | dc | SEG | AOGM | fp_nodes | fn_nodes | ns | fn_edges | LNK | TE | TF |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `base` | 200 | −1500 | 0.6779 | 279 656 | 271 227 | 655 | 56 | 1042 | 0.8901 | 0.8787 | 0.7954 |
| `dw400` | 400 | −1500 | 0.6779 | 276 764 | 267 497 | 729 | 56 | 1111 | 0.8834 | 0.8743 | 0.7830 |
| `dw100` | 100 | −1500 | 0.6779 | 280 488 | 272 145 | 653 | 48 | 1017 | 0.8919 | 0.8719 | 0.7963 |
| `dc3000` | 200 | −3000 | 0.6779 | 281 537 | 273 243 | 650 | 47 | 1015 | 0.8929 | 0.8767 | 0.7987 |
| `dc750` | 200 | −750 | 0.6779 | 275 482 | 266 218 | 726 | 60 | 1107 | 0.8829 | 0.8775 | 0.7877 |

**SEG is bit-identical (0.6778755214715657) across all five**, which is the
expected result and a useful consistency check: SEG is read off the unpruned
`pred_seg`, and the five reference slices (t = 21, 31, 33, 34, 39) are covered
by the same selected objects under every cost setting. **SEG therefore does
not discriminate in this batch and cannot be a tie-break.** It is also down
from the pilot — 0.6779 over the dense full movie.

What the spread does say, before any pruned number exists:

- The axis is **real but shallow and monotone in the obvious direction**.
  Encouraging edges more (`dc3000`, and `dw100` which lowers the drift
  penalty) buys fewer fn_edges (1015–1017 vs 1107–1111) and fewer ns_nodes,
  at the price of more FP nodes. `dc750` / `dw400` do the reverse.
- The two directions are **nearly symmetric**: `dw100` ≈ `dc3000` and
  `dw400` ≈ `dc750` on every column. That is the expected degeneracy — at
  fixed `drift_dist` statistics, raising the weight and raising |constant|
  move the summed edge cost the same way. **Batch 2 should not sweep both.**
- Nothing here brackets an interior optimum, because the metric that would
  show one (pruned TRA) has not been computed. **Do not conclude anything
  about the winner from this table.**

### RESULT 4 — division errors are NOT a solver problem (2026-11-16)

Measured on `tricb1/runs/base`, splitting every GT division by the first stage
that could have lost it. GT nodes are joined to candidates by **position**
(centroid voxel in `fragments`, 3³ fallback), and step 3 is asked of the
solution's own `pred_seg.zarr`, so selecting a merged hypothesis instead of the
fragment is not miscounted as a solver rejection.

| stage | divisions lost | |
|---|---|---|
| **1. detection** — no candidate covers the parent or a daughter, or both daughters sit in one fragment | **49** | **53.8 %** |
| **2. candidate graph** — all three are candidates but the division hyperedge was never built | **6** | 6.6 % |
| **3. solver** — the hyperedge was available and the ILP did not take it | **1** | **1.1 %** |
| **4. correct** | **35** | 38.5 % |

**The solver converts 35 of the 36 divisions it is actually offered (97 %).**
There is no solver-stage division problem to find: cost tuning cannot move this
number, because 55 of the 91 divisions never reach the ILP in a selectable
form.

**Cross-checked against traccuracy on the pruned result, and the two agree.**
The pruned `base` evaluation reports **Division TP 13 + Wrong Children 22 = 35**
— exactly the 35 this analysis calls correctly selected. So both measurements
identify the same 35 parents; traccuracy additionally requires the *daughters*
to match the GT one-to-one, and 22 fail that because the predicted object on a
daughter also covers another cell. **"35 correct" here is a topological count;
the metric credits 13.** The conclusion is unchanged — the ILP takes what it is
offered — and the 22-cell gap is one more symptom of the under-segmentation
that already dominates row 1.

Detection breaks down as **14 "both daughters fused into one fragment"** plus
35 missing fragments (12 lose both daughters, 11 lose d2, 7 lose d1, 5 lose the
parent and both). Note the fusion cases: `over_merge_rate` reads 0.0000 on this
segmentation because it is measured against `cell_volume = 2731`, and a
just-divided pair is still about one cell's worth of voxels. **A metric tuned
to catch two fused *interphase* nuclei is blind to the case that costs
divisions.** That is the one place a new seg score would pay.

The 6 graph misses are the actionable ones: **5 of the 6 have exactly one of
the two parent→daughter simple edges present**, so the second daughter was not
among the parent's `max_children = 3` nearest within `max_edge_distance = 15`.
Raising `max_children` recovers those 5 at no cost to anything else, and it is
a candidate-graph key, so it needs its own run rather than a watcher sweep.

**Density, again.** 78 of the 91 divisions happen at t ≥ 30. Detection loses 40
of those 78 but only 9 of the 13 earlier ones. This is Result 3's recall
collapse showing up in the division metric.

**The false-positive side is mostly unjudgeable on the unpruned run.** 1795
predicted divisions against 91 real ones, but of those: **1713 (95.4 %) sit on
a cell the GT never annotated**, 47 (2.6 %) on an annotated cell the GT does
not divide, and 35 on a true parent. So the unpruned Division FP count — and
Division F1 with it — measures the sparse GT, not over-division.

Pruning removes that flood: the pruned `base` predicts **75** divisions, of
which 62 are FP. Read Division F1 on the pruned result only. Across the batch
it ranges 0.133–0.212 and **picks a different winner than TRA** (see PRUNED
RESULTS), so it is a genuinely independent axis, not a restatement.

### RESULT 5 — area and intensity do carry signal, and it is nearly all redundant with drift

Both were off by inheritance, never by measurement. The attribute table (which
no job log ever printed — see CORRECTION) over all 463 311 simple candidate
edges:

| attribute | mean | std | std/mean | median | p90 |
|---|---|---|---|---|---|
| `drift_dist` | 4.2417 | 4.4736 | 1.055 | 1.7751 | 11.9891 |
| `area_diff` | 0.3281 | 0.4031 | **1.229** | 0.1103 | 0.8999 |
| `intensity_diff` | 18.8402 | 26.9782 | **1.432** | 10.6676 | 42.8439 |

So the spread is real on both — far above the ~0.3 std/mean floor. **And the
spread is associated with correctness.** Scored the way the ILP actually
decides: for each GT edge the GT names u's true successor, so among the
candidate edges leaving u exactly one is right and every other is wrong
whatever the sparse GT says about its target.

| attribute | correct mean | competing mean | AUC | top-1 alone |
|---|---|---|---|---|
| `drift_dist` | 1.92 | 9.92 | **0.046** | **0.9203** |
| `area_diff` | 0.169 | 0.776 | **0.086** | **0.9001** |
| `intensity_diff` | 16.07 | 34.92 | 0.308 | 0.6886 |

(AUC below 0.5 means the correct link has the lower value, which is what a
positive weight rewards; chance top-1 is 0.446.) **`area_diff` on its own
almost matches drift.** That answers the question as asked — the spread is not
noise.

**But the headroom is 1.75 %, and that is the finding that matters.** Of the
9279 GT edges whose correct link is a candidate edge, **7246 (78.1 %) are
uncontested** — the correct link is the only edge out of that node, so no edge
cost can change the outcome. Of the 2033 contested ones drift alone already
ranks 1871 correctly. **The ceiling for any edge attribute whatsoever is the
remaining 162 links, 1.75 % of the candidate GT edges** (137 of them at
t ≥ 30).

Adding the attribute to drift reaches a broad, flat plateau well short of it:

| | top-1 |
|---|---|
| drift alone | 0.9203 |
| drift + `area_diff` (plateau) | **0.9287** (+17 links) |
| drift + `intensity_diff` (plateau) | 0.9233 (+6 links) |

Used *alone* instead of drift, each loses more than it rescues
(`area_diff` rescues 66 of drift's 162 failures and breaks 107 that drift had
right; `intensity_diff` rescues 82 and breaks 553). They are largely redundant
with distance, which is what the near-equal AUCs already say.

**If they are switched on anyway**, the plateau converts to (at
`drift_weight = 200`):

| | weight | cost std |
|---|---|---|
| `area_weight` | 930–1870 | 377–753 |
| `intensity_weight` | 9–18 | 248–496 |

both inside the 400–2000 band the tuning notes ask for. Set **only the
weight** — the three edge constants are degenerate, so keep `drift_constant` as
the single constant and leave `area_constant` / `intensity_constant` at 0.

**Recommendation: do not spend a batch on them.** A perfect edge attribute buys
162 links; detection is losing 639 nodes and 49 divisions. The decision-set
test is also local where the ILP is global, so +17 is an optimistic estimate of
something already small. Worth one confirmatory arm inside a batch that is
running anyway, not a campaign.

### Where these two results came from

Scripts in `logs/tric_divisions/` (reusable on any dataset with a CTC GT):

| | |
|---|---|
| `dump_candidate_graph.py` | builds the candidate graph through `run_tracking.build_candidate_graph` — the real code path — and dumps node/edge attributes to one npz. ~22 min, ~2 GB on 2 cores for the 65-frame movie. |
| `map_gt_to_fragments.py` | joins GT nodes to a labelled store by position, one frame at a time. Run it twice: against the seg's `fragments` (what was *available*) and against a run's `pred_seg.zarr` (what was *selected*). |
| `analyze_divisions.py` | Result 4. |
| `analyze_edge_attrs.py` | Result 5, including the attribute table. |

Join quality: 9530 of 9823 GT nodes land on a candidate fragment and 9500 on a
solution object (9174 direct, 326 via the 3³ fallback). The seg sweep's own
recall of 0.9349 is a stricter matcher-based number; these two are not the same
measurement and should not be compared directly.

### RESULT 6 — the pruned loss is 91 break events, and 86 % of them are a missing fragment (2026-11-17)

**AOGM is almost entirely FN nodes.** The winning arm `dw100` scores
AOGM 22212.5, and it decomposes (CTC weights NS 5 / FN 10 / FP 1 / FP-edge 1 /
FN-edge 1.5 / WS 1) as:

| term | count | AOGM points | share |
|---|---|---|---|
| **fn_nodes** | 1831 | **18310** | **82.4 %** |
| fn_edges | 2091 | 3136.5 | 14.1 % |
| fp_nodes | 513 | 513 | 2.3 % |
| ns_nodes | 43 | 215 | 1.0 % |
| ws_edges | 37 | 37 | 0.17 % |
| fp_edges | 1 | 1 | 0.00 % |

**Divisions cost essentially nothing in AOGM** — `ws_edges` is 37 of 22212
points. They matter here only because Division F1 is a reported headline metric
on this dataset (0.1965 on `dw100`), not because they move TRA. The division
loss and the node loss are the *same* loss seen twice: both are detection
failures at t ≥ 30.

**Those 1831 FN nodes trace back to 91 break events.** Joining the 65-frame GT
positionally to the seg's `fragments` and to `base_ctcseeded/pred_seg.zarr`
(the pruned solution), 1618 of 9823 GT nodes have no pruned object. A *break*
is a GT edge whose parent is covered and whose child is not; because a break
requires a covered parent, the subtrees below the 91 breaks are disjoint and
partition those 1618 nodes exactly:

| break class | n | GT nodes lost | per break |
|---|---|---|---|
| fragment present — link/solver failure | 13 | 216 | 16.6 |
| **1-frame detection gap** | **39** | **622** | 15.9 |
| **2-frame detection gap** | **21** | **377** | 18.0 |
| ≥3-frame detection gap | 18 | 596 | 33.1 |
| **total** | **91** | **1618** | **17.8** |

**One missed detection costs ~18 GT nodes, not one.** Under CTC-seeded pruning
a lineage that loses its link back to its frame-0 seed is dropped for the rest
of the movie, so the 91 breaks are amplified 17.8x. 78 of the 91 (86 %) are a
frame where no candidate fragment covers the GT cell at all. Breaks by frame
decade: `{10: 3, 20: 11, 30: 23, 40: 25, 50: 24, 60: 5}` — the same t ≥ 18
onset as Result 3.

**60 of the 91 breaks are a gap of one or two frames, worth 999 nodes (62 % of
the loss).** `add_cand_edges` (`src/mhat/tracking/utils.py:244`) connects frame
*t* to frame *t+1* only — **MHAT builds no skip edges**, so a single-frame
dropout severs a lineage permanently and there is nothing the ILP can do about
it. This is the second large lever and it is independent of segmentation.

Stage decomposition of the 1618 (same joins):

| | n |
|---|---|
| A no candidate fragment anywhere | 288 |
| B fragment existed, not in the **unpruned** solution | 35 |
| C in the unpruned solution, severed by pruning | **1295** |

by frame band — `t 0-17`: A 0, B 0, C 0; `t 18-29`: A 44, B 6, C 23;
`t 30-64`: A 244, B 29, C 1272.

**Caveat on 288 vs 639.** This join is positional (centroid voxel, 3^3
fallback) and is more permissive than the seg sweep's matcher-based recall,
which counts 639 misses. So 288 is a lower bound on detection misses and the
~350 difference is GT markers that land *on* a fragment the matcher still
refuses — ambiguous or shared fragments. The decomposition's shape is unchanged
either way, but do not quote 288 as "the number of missed cells".

Script: `logs/tric_divisions/analyze_breaks.py`, over `gt_frag_map.npz` and the
new `gt_prunedpred_map_base.npz` (the same `map_gt_to_fragments.py` run against
`base_ctcseeded/pred_seg.zarr`, ~5 min).

### DIVISIONS — the GT has 91, not 182

The unpruned evals report `Total GT Divisions = 91`. Verified directly
against `ctc/Fluo-N3DL-TRIC/01_GT/TRA/man_track.txt`: **305 tracks, 182 with a
parent, 91 distinct parents.** So the "182 divisions / 305 tracks" in this log
and in `CLAUDE.md`'s matcher table is a miscount — 182 is the number of
**daughter tracks**, i.e. 91 divisions × 2. Division F1 is still meaningful
here (91 ≫ the crop's 0), but the figure to quote is 91. **`CLAUDE.md`'s TRIC
row should be corrected.**

Every run predicts ~1600–1950 divisions against those 91, so Division F1 is
0.013–0.019 unpruned. That number is an artifact of the unannotated 88 % and
says nothing yet; read it again after pruning.

### A WARNING ABOUT `base_ctcseeded` — the full movie truncates

`ctc_prune_report.json` for `base`:

| | pilot crop (frames 0–9) | **full movie (65 frames)** |
|---|---|---|
| seeds detected | 123 / 123 | 123 / 123 |
| merged seed objects | 0 | 0 |
| lineages reaching the final frame | **123 / 123** | **98 / 123** |
| last frame: min / median / mean | — | 19 / 64.0 / 58.7 |
| nodes after prune | 1236 | 8377 (from 280 339) |
| edges after prune | — | 8254 (from 274 630) |

**25 of the 123 seeded lineages die before the end**, some very early (one at
t = 19, several in the 20s–30s). The other four runs lose between 26 and 39;
see the table in RESUME HERE. That is the first direct evidence of the
truncation regime on TRIC, and it will dominate pruned TRA — the pilot had
none of it. It is also consistent with Result 3: the seg misses start at
t = 18 and plateau at 11–25 per frame from t ≈ 30, which is exactly where
these lineages stop. **Expect pruned TRA well below the crop's 0.9994, and
expect the loss to be fn_nodes/fn_edges from detection, not solver choices.**

### CORRECTION — the job logs do NOT print the attribute table

The previous handoff said "Each job's log prints the attribute statistics
table before solving". **It does not.** `report_graph_statistics` is called
only under `--stats-only` (`scripts/04_tracking/run_tracking.py:582`), so a
real tracking job never prints it. The crop's table came from a separate
`--stats-only` pass. **The full movie's attribute table still does not
exist** — if it is wanted (and it is worth having, because the batch above
cannot say whether the swept range brackets the useful cost band), it needs
its own `--stats-only` run on the full-movie candidate graph.

What the logs *do* confirm for `base`: 463 311 candidate edges before
hyperedges, 1 037 499 after; area, intensity, curvature, cohesion and
adhesion all skipped as intended; Gurobi full license, optimal in 57 s of a
~20 min job (the graph build dominates). `gitpython` is not installed in
`mhat-cluster`, so **`[resolved]` records no git hash for these runs** —
worth fixing before anything from this dataset goes in a figure.

### BATCH 1 — `tricb1`, full movie, launched 2026-11-16 18:47

Spec `scratch_configs/sweeps/tricb1_tric_01cells.toml`, runs at
`01_cells/tracking/sweeps/tricb1/runs/<label>`. Seg
`sweeps/tricfull1/runs/base`, **no flow** (Result 2), 12 slots / 16 h tracking,
4 slots / 4 h eval, `graph_cache = false`.

Only drift carries signal on this segmentation — cohesion std/mean is 0.04,
and area/intensity/curvature are off — so the batch is the canonical 2x / 0.5x
perturbation of its two parameters, from the one point with a measured result:

| run | drift_weight | drift_constant | |
|---|---|---|---|
| `base` | 200 | −1500 |  — the reference, = `trictrk1_noflow` |
| `dw400` | **400** | −1500 | |
| `dw100` | **100** | −1500 | |
| `dc3000` | 200 | **−3000** | |
| `dc750` | 200 | **−750** | |

appear/disappear (1000) and `division_weight` (2.0) are held and get batch 2,
around whatever wins here. `max_edge_distance`, `size_threshold`,
`max_children` and `divisions` are candidate-graph keys and are not sweepable
through the watcher anyway.

**Resource note for batch 2:** 16 h / 12 slots was a large overestimate.
Actual: **19–20 min wall, ≤ 7.4 GB, ~1100–1330 s CPU** per tracking job. Size
batch 2 at 2 h and it will still be generous.

**The eval each run gets is the UNPRUNED one and its TRA/DET/LNK are
artifacts** — the GT annotates ~12 % of real nuclei, so ~870 genuine cells per
frame are charged as FPs. It is submitted only because **SEG must be computed
on the unpruned run**, and the full movie does contain the five CTC SEG
reference slices (t = 21, 31, 33, 34, 39). Read SEG from it and nothing else.
Diagnostics are off there for the same reason. The real numbers come from
pruning each run to the 123 frame-0 seeds and re-evaluating with diagnostics
on; `collect_sweep.py` on the manifest will therefore report the artifact
numbers, not the selection metric.

### RESULT 1 — the pilot crop is saturated; stop tuning on it

`01_cells_short/tracking/trictrk1_noflow_ctcseeded`, pruned to the 123 frame-0
CTC seeds (123/123 lineages survive to frame 9, so the pruning costs nothing):

| | |
|---|---|
| **TRA** | **0.9994** |
| DET / LNK | 0.9995 / 0.9988 |
| **AOGM** | **8.0** — 6 FP nodes + 2 wrong-semantics edges, nothing else |
| fn_nodes / fn_edges / fp_edges / ns_nodes | **0 / 0 / 0 / 0** |
| Detection F1 | 0.9976 (TP 1230, FP 6, FN 0) |
| TE = TF / purity | 0.9955 / 0.9946 |

The pruned graph has 1236 nodes against 1230 GT nodes, so the entire error is
those 6 extra nodes, two of which make the solver call a division. **Division
F1 reads 0.0 but is meaningless**: `Total GT Divisions = 0` on frames 0–9 (all
123 tracks run the full crop with no split), so the 2 predicted divisions are
pure FP against an empty GT. Division F1 only becomes the informative metric
the matcher table promises on the **full** movie (**91** divisions over 305
tracks — 182 is the daughter count; see "DIVISIONS").

So the guessed `drift_weight = 200` / `drift_constant = -1500` is already at
the crop's ceiling, and **no cost sweep on `01_cells_short` can measure
anything** — there are 8 AOGM points of headroom and 0 of them are
solver-addressable FN. Move to the full movie.

### RESULT 2 — flow is a wash on this dataset; do not sweep it

`trictrk2_flow` is `trictrk1_noflow` with `flow_result = "tricflow1"` and every
cost identical. `gt_drift_report.txt` (1107 GT edges, scale 1.0 on every axis):

| flow | mean | std | median | flow magnitude |
|---|---|---|---|---|
| none | **0.818** | 0.698 | 1.000 | — |
| farneback | **0.911** | 0.577 | 0.813 | 0.487 |

Flow moves each point by 0.487 px while the true displacement is only
0.818 px, so it is **noise of the same size as the signal**: the mean residual
gets *worse* (0.818 → 0.911) and only the median improves slightly. The
tracking metrics are bit-identical to the no-flow run (AOGM 8.0 either way).
This is the measurement the 2026-11-13 handoff said would price flow, and the
answer is that **it buys nothing on TRIC**. Keep `flow_result = ""`. Revisit
only if the full movie turns out to have coherent bulk motion the crop lacks —
frames 0–9 are the sparse, slow part.

### RESULT 3 — the full movie is where the segmentation breaks

`01_cells/segmentation/sweeps/tricfull1/runs/base`, same `base` arm as the
pilot, scored over all 65 frames and 9823 GT markers:

| | pilot (frames 0–9) | **full movie (65 frames)** |
|---|---|---|
| recall | 1.0000 | **0.9349** (9184 / 9823, 639 misses) |
| over_merge_rate @2731 | 0.0000 | **0.0000** |
| collision_rate | 0.0000 | **0.0092** (90 markers in 45 blobs) |
| tight_volume median | 2764 | 1999 |
| centroid offset median | — | 2.80 (mean 3.00, p90 4.79) |

`fragRec == gatedRec == ungated` again, so the merge tree still rescues
nothing and merge parameters stay inert. **Of the 639 misses, 0 would be
rescued by the ungated merge tree** — they are genuinely absent from every
union of fragments.

The misses are **entirely a density effect and they start at t = 18**: zero
before it, then 2, 4, 6, 9 … rising to a plateau of 11–25 per frame from t≈30
on (peaks 31 at t=39, 25 at t=49). That matches the spec's own prediction —
marker spacing falls 28.6 → 20.2 px while a fragment is 26.4 px across, so by
the second half the nuclei are closer together than one candidate is wide.
**52 of the 639 are flagged "near misses"**, the ones a small segmentation
change could flip.

Note the over-merge rate stays 0.0000 even at full density, and the tight
volume *falls* (2764 → 1999): cellpose is not fusing neighbours, it is
**dropping** them. That is a recall failure, not a merge failure, so it points
at the detector's threshold, not at waterz.

### SEG ROUND 2 RESULTS — BOTH SWEEPS COMPLETE (18/18), 2026-11-17

Scored with `collect_pair.py`, `division_detectability.py`, `pool_size.py`.
All 18 arms landed. **Every control-window arm scores recall 1.0000, 0 misses,
collision 0.0000 and over_merge 0.0000 (`cpm2` 0.0008) — no arm regresses the
easy frames.** `tricseg2s/norm90` ran ~70 min behind the other eight purely
through node contention (cellpose only; agglomeration was normal) and finished
clean; nothing about its numbers differs.

| dense t40–49 | recall | Δ base | misses | over_merge | collision | div resolved | div Δ | pool/frame |
|---|---|---|---|---|---|---|---|---|
| **cpm2** | **0.9879** | **+0.0853** | **20** | 0.0080 | 0.0181 | **24/25 = 0.960** | **+0.440** | 5051 |
| cpm1 | 0.9583 | +0.0557 | 69 | 0.0000 | 0.0169 | 19/25 = 0.760 | +0.240 | 4965 |
| tilenorm128 | 0.9516 | +0.0490 | 80 | 0.0000 | 0.0169 | 18/25 = 0.720 | +0.200 | 4982 |
| norm90 | 0.9274 | +0.0248 | 120 | 0.0000 | 0.0169 | 16/25 = 0.640 | +0.120 | 4881 |
| norm93 | 0.9244 | +0.0218 | 125 | 0.0000 | 0.0169 | 16/25 | +0.120 | 4874 |
| norm95 | 0.9220 | +0.0194 | 129 | 0.0000 | 0.0169 | 16/25 | +0.120 | 4863 |
| norm97 | 0.9135 | +0.0109 | 143 | 0.0000 | 0.0145 | 16/25 | +0.120 | 4853 |
| base | 0.9026 | — | 161 | 0.0000 | 0.0133 | 13/25 = 0.520 | — | 4831 |

**Every control-window arm holds recall 1.0000**, over_merge 0.0000 (cpm2
0.0008) and collision 0.0000. **No arm regresses on the easy frames** — which
is the one thing that sweep existed to find out.

#### The dense sweep complete (9/9) — and `norm999` brackets the normalize axis

| p_hi | 99.9 | **99 = `base`** | 97 | 95 | 93 | 90 |
|---|---|---|---|---|---|---|
| recall | 0.8820 | 0.9026 | 0.9135 | 0.9220 | 0.9244 | 0.9274 |
| Δ base | **−0.0206** | — | +0.0109 | +0.0194 | +0.0218 | +0.0248 |
| divisions | 11/25 | 13/25 | 16/25 | 16/25 | 16/25 | 16/25 |

Raising the upper percentile **hurts** on both metrics, so the axis is bracketed
on the high side and monotone across the whole swept range. The low side is
still open: gains decelerate (+0.0109, +0.0085, +0.0024, +0.0030) toward an
apparent plateau near 0.93, but **`norm90` is at the edge**. The
window-position argument predicted an interior optimum and there is none within
range — it predicted the deceleration correctly and the plateau prematurely.

#### POOL SIZE EXPLAINS ALMOST THE WHOLE RANKING — read this before adopting anything

Across all nine arms:

| | Pearson | Spearman |
|---|---|---|
| pool size vs recall | **0.986** | 0.983 |
| pool size vs division rate | **0.952** | 0.940 |

| arm | pool/frame | recall | extra objects per recovered GT marker |
|---|---|---|---|
| norm999 | 4791 | 0.8820 | (−399 for −34 markers) 11.7 |
| base | 4831 | 0.9026 | — |
| norm97 | 4853 | 0.9135 | 11.8 |
| norm95 | 4863 | 0.9220 | 9.9 |
| norm93 | 4874 | 0.9244 | 11.8 |
| norm90 | 4881 | 0.9274 | 12.1 |
| cpm1 | 4965 | 0.9583 | 14.5 |
| tilenorm128 | 4982 | 0.9516 | **18.6** |
| cpm2 | 5051 | 0.9879 | **15.6** |

**Every arm in this sweep is a dial on one quantity: how many objects cellpose
emits.** The mechanism — cellprob, normalization percentile, tiled
normalization — is second order; given the pool size, the arm's identity adds
almost nothing. Only `tilenorm128` sits off the line (more objects than `cpm1`,
less recall).

So **round 2 did not find a smarter segmentation, it found a more permissive
one.** That has three consequences:

1. **Nothing here is free.** The guardrails stayed clean, but "clean guardrails"
   means the extra objects are not *fusing* — not that they are real. On a GT
   that annotates ~12 % of nuclei, if every new object were a real cell from the
   same population you would expect roughly 1/0.12 ≈ 8 new objects per newly
   detected annotated cell. The gentle arms sit at 10–12, close to that;
   `cpm2` at 15.6 and `tilenorm128` at 18.6 are about twice it. That is a hint
   that the aggressive arms add some genuine junk, **not a measurement** — the
   reference number assumes the newly found cells are a random sample when they
   are the hardest ones, and TRIC has no supplementary annotation to settle it
   the way Huh7's did.
2. **A bigger pool is a harder ILP.** `cpm2` adds 220 candidates per frame,
   which is 220 more chances per frame for a wrong link. TRIC's pruned TRA is
   dominated by **break events**, not by pool recall (Result 6: 91 breaks, 17.8x
   amplification), and nothing in this table prices that.
#### CORRECTION (Jennifer, 2026-11-18) — "a bigger pool tracks worse" is overstated

Points 2 and 3 below, and the "Caution" block further down, carry the
NC281-high-resT result as if pool growth were bad in itself. **It is not a law
about pool size; it is a mechanism, and it is dataset-specific.** On
NC281-high-resT the larger pool came from **over-segmenting objects that were
already detected** — interior fragments competing with their own merge-tree
roots — so it made the ILP harder *without recovering any missed detection*.
That is why the pool winner was the tracking loser there.

TRIC is the opposite case. The loss here is genuinely **missing** detections:
639 of 9823 markers are absent from every union of fragments, `fragRec ==
gatedRec == ungated` so the merge tree rescues none of them, and `FUSED` stays
at 1 for every arm. cpm2's extra objects are whole nuclei that were not in the
pool before, not splits of ones that were. **On a detection-limited dataset a
bigger pool is a plausible route to a BETTER tracking result**, and cpm2 should
not carry a negative prior into the tracking pass.

What survives from the original caution is the narrower, still-correct claim:
**a pool score is not a tracking result, so confirm on tracking rather than
adopt on the pool table alone.** Read the points below in that light — the
question is never the pool's size, it is whether the additions are new objects
(a win), pieces of objects already found, or fused pairs (both losses), which
is what `FUSED`, `collision_rate`, `over_merge_rate` and
`division_detectability.py` are there to separate.

3. **No pool scorer is a tracking proxy** — on NC281-high-resT the pool winner
   was the tracking loser. With pool size this dominant, that warning applies
   with full force here.

**Therefore: do not adopt `cpm2` as the operating point on this table alone.**
It is the clear candidate — recall 0.9879, divisions 0.960, `FUSED` unchanged
at 1, control window untouched — but the decision needs the full-movie run and
a tracking pass. The measurement that would actually settle it is whether the
extra candidates reduce break events or merely add FP links.

#### `cellprob_threshold` is the lever, and the pilot's closure was wrong for this regime

`cpm2` removes **141 of base's 161 misses** and takes division resolution from
0.520 to **0.960**. The pilot closed this axis as harmful, but it was measuring
*tightness* on frames 0–9 where recall was already 1.0000; in the dense regime
the loss is recall and the sign flips. Reopening it (NEXT STEPS item 3) was
right, and it is worth more than the entire normalize axis.

**The recall gain is not bought by fusing.** Three independent checks:

- **`FUSED` stays at 1** across every arm, base included. cpm2's gain comes
  entirely from eliminating missing daughters (one-missing 8 → 0, both-missing
  3 → 0), not from splitting better. So its over_merge rise is ordinary
  interphase over-merge, **not** the daughter-pair failure that costs divisions.
- **The pool grows only 4.5 %** (4831 → 5051 objects/frame) while recall rises
  8.5 points. 220 extra objects per frame for 141 recovered GT markers and 11
  recovered divisions — the additions are overwhelmingly real cells, which is
  what the ~12 % annotation rate already predicts.
- over_merge 0.0000 → 0.0080 and collision 0.0133 → 0.0181 are real but small,
  and cpm2 is the **only** arm that moved over_merge at all.

**`cpm2` is at the EDGE of the swept range.** −3 and −4 must be tested before
−2 is called an optimum. The pilot's "−4 fuses cells, over-merge 0.42" is not a
reason to skip it: that was frames 0–9 at `cell_volume = 1263`, the hand-outline
value since corrected to 2731, so the number is not comparable. Watch `FUSED`
and collision, which are now the sensitive columns.

#### The normalize axis is real, weak, and its prediction half held

Monotone in the expected direction, 0.9135 → 0.9274 as p_hi falls 97 → 90, and
decelerating (+0.0085, +0.0024, +0.0030 per step) roughly as the window-position
argument predicted. But **norm90 is at the edge of the range**, so the p87/p80
points dropped on that argument were not as redundant as claimed — the
deceleration is visible but the plateau is not yet reached. Worth one more point
only if cellprob stalls: at +0.025 best against cellprob's +0.085, this is not
where the win is. Division resolution is flat at 16/25 for all four normalize
points, which says the axis moves ordinary detections and not the division cases.

#### `tilenorm128` is the surprise — third at +0.049

Tiled normalization was measured **negative** on Huh7 and carried here as a
one-off probe. On TRIC it is the third-best arm and lifts division resolution to
0.720, with over_merge 0.0000. Huh7 is uniformly dense; TRIC's loss is
specifically density-dependent, which is the reason the probe was included, and
it paid. **It deserves its own axis in round 3** (blocksize 64 / 128 / 256), and
`tile_norm_smooth3D` is untouched.

#### Caution before this becomes an operating point

**No pool scorer is a tracking proxy** — on NC281-high-resT the detectability
winner was the tracking loser. This table ranks the *candidate pool*, and the
pool ceiling is not the solved result. `cpm2` also makes the ILP's job harder in
a way this cannot see: 220 more candidates per frame is 220 more chances for a
wrong link, and TRIC's pruned TRA is dominated by break events, not by pool
recall. So the next step is **not** to adopt cpm2 — it is to extend the
cellprob axis, then run the winner on the full 65 frames and take it through
tracking exactly as `tricfull1` -> `tricb1`.

### SEG ROUND 2 — two windows, `tricseg2` + `tricseg2s`, set up and LAUNCHED 2026-11-17

**New dataset `01_cells_f40_49`** = full-movie frames 40–49, rebased to 0–9.
Raw `data/Fluo-N3DL-TRIC/01_cells_f40_49.zarr` (10, 1, 13, 2454, 1693) float64,
axes copied verbatim; `raw.toml` bound; GT at
`experiments/Fluo-N3DL-TRIC/01_cells_f40_49/gt/ctc/` (1653 nodes, 1500 edges,
**25 divisions**), built with `convert_ctc_gt.py` from a rebased TRA folder at
`ctc/Fluo-N3DL-TRIC/01_GT_f40_49/TRA` (203 of the 305 tracks, 50 with a
parent). Verified: the crop's per-frame node counts equal the full movie's
t 40–49 exactly, and its 25 divisions equal the full movie's t 40–48 count.

Tools: `logs/tric_crop/make_crop.py` (cuts the raw window and rebases
`man_track.txt`; the frame index comes from the tif **file name**, so the tifs
are renumbered, and a daughter whose birth predates the window becomes a root
of the crop).

**Why t 40–49 and not t 30–39.** Frames 21, 31, 34 and 39 have flattened
markers (80–94 % on the SEG annotation plane against ~43 % on a normal frame),
and a t 30–39 crop contains three of the four. Measured per-frame modal-z
fractions confirm the list is 21/31/34/39 — **33 is not flattened**, correcting
the "21, 31, 33, 34, 39" in the 2026-11-16 note. t 40–49 contains none of them,
is denser, and holds more divisions (25 vs 21).

**The crop is where the loss is.** `tricfull1/base` misses **161 of the 1653**
GT markers here — recall **0.9026** against 0.9349 over the whole movie, a
quarter of the movie's entire detection loss in a tenth of the frames, at a
tenth of the cost (94 min vs 10 h 42 m). The pilot on frames 0–9 was saturated
at 1.0000 and could not discriminate at all.

#### Why the normalize points are what they are — measured on ALL 65 FRAMES

**Redone 2026-11-17 after a first pass that used only the crop.** Choosing
cellpose settings from one 10-frame window is the pilot's mistake in the other
direction, so this measurement is movie-wide and the point set changed because
of it.

cellpose segments **frame by frame** (`for tp in range(T)` in
`create_seg_hypotheses.py`) and renormalizes each frame against that frame's
own percentiles. So the quantity that has to make sense movie-wide is not an
absolute intensity — it is **where a nucleus sits inside its own frame's
window**. `logs/tric_norm/norm_window.py` measures it over all 65 frames
(output `logs/tric_norm/norm_window_full.json`): position of the median GT
nucleus in `[p1, p_hi]`, split by whether `tricfull1/base` detected it.

| p_hi | | t0 | t20 | t40 | t64 |
|---|---|---|---|---|---|
| 90 | found | 1.000 | 1.000 | 1.000 | 1.000 |
| | missed | — | 0.963 | 1.000 | 0.948 |
| 93 | found | 1.000 | 1.000 | 1.000 | 1.000 |
| | missed | — | 0.831 | 1.000 | 0.834 |
| 95 | found | 1.000 | 1.000 | 1.000 | 1.000 |
| | missed | — | 0.736 | 0.913 | 0.754 |
| 97 | found | 1.000 | 1.000 | 1.000 | 0.952 |
| | missed | — | 0.634 | 0.790 | 0.662 |
| **99 (default)** | found | 0.930 | 0.878 | 0.832 | 0.777 |
| | missed | — | 0.506 | 0.630 | 0.541 |
| 99.9 | found | 0.708 | 0.655 | 0.617 | 0.587 |
| | missed | — | 0.377 | 0.467 | 0.409 |

**(a) The default is not neutral anywhere.** At `[1, 99]` the median detected
nucleus already sits at 0.78–0.93 of the window and the median missed one at
0.51–0.63. That gap is the whole problem, and it is the same gap at t20 as at
t64.

**(b) At p_hi ≤ 95 the typical nucleus is saturated at every frame, t0
included** — the "found" row reads 1.000 straight across. So a low upper
percentile is **not** a dense-window trick that would quietly wreck the early
frames; it does the same thing everywhere. What it costs is cell-to-cell
*contrast*, since found and missed both pin at 1.000, and that is a plausible
route to fusing neighbours. Hence the guardrails and the control window.

**(c) p87 dropped, p95 added.** At p90 the missed nucleus is already at
0.95–1.00 and the found one at 1.000, so p87 is the same saturated regime one
step further in and buys nothing. The resolution belongs in **p93–p99**, where
the missed nucleus actually moves (0.83 → 0.51). p80 was rejected earlier for
the same reason. Final axis: **99.9 / 99 (= `base`) / 97 / 95 / 93 / 90**.

**Drift is mild and does not argue for a per-regime setting.** p93 falls
714 → 663 over the movie (7 %) while the detected nuclei dim 926 → 737 (20 %),
so nuclei sink slowly through a nearly fixed window. The late frames have more
headroom, not a different optimum — which is the measurement that says one
setting can serve the whole movie.

A superseded crop-only version of this block justified p87 and p80 from frames
40–49 alone (found median 763, missed 659, "live region p90–p97"). Those
numbers are correct for that window but are not a basis for choosing points.

#### The sweep

Two sweeps, same 9 arms (see "The control window" below). Specs
`scratch_configs/sweeps/tricseg2_tric_01f40_49.toml` and
`…/tricseg2s_tric_01short.toml`; submit
`logs/tric_seg_sweep/submit_tricseg2.sh` and `…/submit_tricseg2s.sh`
(**from a login node**). Each arm is a 12-slot `gpu_a100` job plus a 4-slot CPU
scoring job, 4 h walltime, so the pair is 18 GPU jobs:

| arm | change |
|---|---|
| `base` | cellpose defaults = `normalize.percentile [1, 99]`; the sixth point on the normalize axis, re-measured inside this sweep |
| `norm999` / `norm97` / `norm95` / `norm93` / `norm90` | `normalize.percentile` upper bound |
| `cpm1` / `cpm2` | `cellprob_threshold` −1 / −2 |
| `tilenorm128` | `normalize.tile_norm_blocksize = 128` |

Validated by dry-running a throwaway `sweep_id` (trap 1 — never `rm -rf` a
sweep directory). That left
`01_cells_f40_49/segmentation/sweeps/tricseg2_dryrun_throwaway/` holding only
generated configs; it is safe to delete but was left in place rather than
removed by the agent.

**`norm3D = false` is NOT in the sweep.** Under `do_3D` cellpose overrides it —
`normalize_params["norm3D"] = True if do_3D else ...` in
`CellposeModel.eval` — so a per-slice arm would be a byte-identical duplicate
of `base`. Checked against the installed cellpose 4.2.1.1. `flow_threshold` is
refused by `launch_seg_sweep.py` for the same reason.

**`cellprob_threshold` is reopened on purpose.** The pilot swept it down on
frames 0–9 and measured it harmful, but that was a *tightness* loss on easy
frames; the dense regime's loss is *recall*, so it is two-sided again and the
"gradient points up" conclusion does not carry. −4 is not repeated — it was
decisively bad (over-merge 0.42).

#### The control window — `tricseg2s` on frames 0–9

Settings are chosen once for the whole movie, so the dense window alone cannot
say whether an arm is a win or an overfit: it could recover dim crowded nuclei
by inflating or fusing the well-separated ones. **`tricseg2s` is the arm-for-arm
twin on `01_cells_short` (t 0–9)**, where `base` already scores recall 1.0000.

| sweep | window | base recall | role |
|---|---|---|---|
| `tricseg2` | t 40–49 | 0.9026 | **ranks** the arms |
| `tricseg2s` | t 0–9 | 1.0000 | **vetoes** — it can only report damage |

`launch_seg_sweep.py` protects `raw_path` / `output_dir` and takes one
sweep-level `[eval]`, so one spec cannot cover two datasets. The twin is
therefore **generated, not hand-copied**:
`logs/tric_seg_sweep/make_twin_spec.py` rewrites only the header, `sweep_id`,
`[eval]` and `[base]`'s two paths, and asserts the `[[runs]]` table is
byte-identical. The two windows must be searched to the same depth, or a
regression cannot be told from a shallower search. Submit **both**
(`submit_tricseg2.sh`, `submit_tricseg2s.sh`) and read them together with
`logs/tric_seg_sweep/collect_pair.py`.

`cell_volume` stays 2731 on both. It was measured on the **frame-0** fragments
(123 of them, one per frame-0 marker, median volume 2731), so if it favours
either window it is the early one. `tricseg1` already ran a `base` arm on
`01_cells_short`, but it scored over-merge against the since-corrected
`cell_volume = 1263`, and a sweep must carry its own baseline, so `base` is
re-run here.

#### Daughter-pair resolution — the division-specific score (added 2026-11-17)

`over_merge_rate` **cannot see the failure that costs divisions.** It flags a
candidate bigger than `over_merge_ratio` whole cells, and two daughters
immediately after a division are together still about ONE cell's worth of
voxels — so on `tricfull1/base` it reads 0.0000 over the whole movie while 14
of the 49 detection-lost divisions are exactly two daughters in one fragment
(Result 4). A metric tuned to catch two fused *interphase* nuclei is blind to
this, so it gets its own score.

`logs/tric_seg_sweep/division_detectability.py <sweep dir>` asks three things
of each GT division, against the run's `fragments`:

- is the **parent** on a candidate fragment at its frame
- is each **daughter** on a candidate fragment
- are the two daughters on **different** fragments

and calls the division **resolved** only when all three hold. A division whose
daughters share one fragment can never be tracked whatever the ILP does, since
no candidate separates them.

**`fragments`, not the gated pool, is the right store** — the merge tree only
makes candidates bigger, so if two daughters already share a fragment nothing
above it can split them. It is also the most generous store, so a division
this calls unresolved is unresolvable. A fragment under the sweep's
`size_threshold` is **not** a candidate and counts as absent; the threshold is
read from the sweep manifest.

**Validated against Result 4 on `tricfull1/base`, and it reproduces it
exactly:**

| | this scorer | Result 4 |
|---|---|---|
| resolved | **42** | 42 (91 − 49 lost at detection) |
| daughters fused | **14** | 14 |
| one daughter missing | 18 | 18 (11 d2 + 7 d1) |
| both daughters missing | 17 | 17 (12 both + 5 parent-and-both) |

Two independently written analyses, agreeing division for division — the
0.462 resolved rate is the number seg round 2 has to move. (An earlier draft
without the `size_threshold` gate reported 43/14/17/17; the gate is what makes
it match, and it is the same gate `seg_detectability.py` applies.)

The `shared` column counts daughters sharing a fragment with a cell that is
**not** their sibling — ordinary collision, kept separate so it is not read as
fusion. It is 0 on `base`.

**This is only measurable on the dense window.** `01_cells_short` (t 0–9) has
**zero** divisions — all 123 tracks run the window without splitting — so the
scorer prints a notice and exits there. The crop has **25**. So the pair of
sweeps divides as: `tricseg2` ranks on recall and breaks ties on daughter-pair
resolution; `tricseg2s` vetoes on recall, over-merge and collisions.

#### How to read the results

Rank on **recall**, break ties on **daughter-pair resolution** (see above;
`base` is 0.462 on the crop's 25 divisions). A recall win is only a win if the
guardrails hold:
`over_merge_rate` (base 0.0000) and `collision_rate` (base 0.0092, in
`detectability.json`, not in `results.csv`). dro7 found pruned TRA
**anti-correlated** with over-merge, so buying recall by fusing is a loss
disguised as a gain. `logs/tric_seg_sweep/pool_size.py <sweep dir>` adds the
candidate-pool size per arm — **read it as pool size, not as a false-positive
count**: TRIC's GT annotates ~12 % of real nuclei, so most extra objects are
real cells. Its value is the difference between arms.

**Adopt an arm only if it gains on `tricseg2` AND holds `tricseg2s` at base's
recall, over-merge and collision levels.** An arm that gains on one and loses
on the other is a window-specific overfit, not a setting for this movie.

**A crop winner is still not a result.** Neither window can be scored with
pruned TRA — `prune_to_ctc_seeds.py` seeds from frame 0 and the CTC's 123
lineages are defined there, so a crop has no seeds of its own. Confirm the
winner with one full 65-frame seg run plus tracking, exactly as `tricfull1` ->
`tricb1` was done. The two windows are a cheap proxy for the movie, not a
substitute for it.

### NEXT STEPS, in order

1. **Flow on the full movie is not needed** (Result 2). Skip it. — done, skipped.
2. **Full-movie tracking** — `tricb1` **has landed; it is scored only in the
   unpruned (artifact) sense.** See "RESUME HERE" and "BATCH 1 RESULTS".
   Prune the remaining four runs to the 123 frame-0 seeds and re-evaluate all
   five against the **65-frame** GT at `01_cells/gt/ctc/` with diagnostics on.
   Only then compare. The sweep's own evals are unpruned and are for SEG only
   — and SEG came out identical for all five, so it cannot break a tie. There
   is **no** attribute-statistics table in the job logs (see CORRECTION); get
   one from a `--stats-only` pass if it is wanted.
3. **Seg round 2 is now justified, and the loss has changed.** The pilot's
   "sweep `cellprob_threshold` upward" came from a *tightness* loss on easy
   frames; the full movie's loss is **recall**, 639 dropped nuclei, and
   raising the threshold drops more. Lowering it recovers cells but inflates
   and eventually fuses them (the pilot measured over-merge 0.42 at −4). So
   `cellprob_threshold` is now a genuine two-sided trade-off and should be
   re-swept in both directions — but **scored on the dense frames**, which is
   the regime neither the pilot nor the "gradient points up" conclusion ever
   saw. The still-untested **`normalize` upper percentile** (the strongest
   lever on Huh7 and MSC) belongs in the same round. Rank on recall at
   t ≥ 30 with `cell_volume = 2731`, not on the whole-movie average, which
   the easy first third flatters, and watch `collision_rate` and
   `over_merge_rate` as the guardrails against buying recall by fusing.
4. If a cost sweep is wanted at all, it has to run on the full movie. On the
   crop every axis is flat at AOGM 8.
4b. **Batch 2 on the drift axis must extend DOWNWARD.** `dw100` won batch 1 at
   the bottom edge of the swept range, so the next points are
   `drift_weight` 50 and 25 at `drift_constant = -1500`. Keep the batch small:
   the top four arms span 0.013 TRA, so this axis is shallow and is not where
   the remaining 0.20 of TRA lives. Resources: 2 h / 4 slots is ample
   (batch 1 tracking ran 19-20 min, the pruned evals 8-9 min).
5. **Edge costs are close to exhausted; do not open `area`/`intensity` as a
   campaign** (Result 5). They do carry signal, but 78 % of correct links are
   uncontested and drift already wins 92 % of the rest, so the ceiling for any
   edge attribute is 162 links (1.75 %) and the measured gain is ~17. One
   confirmatory arm inside a batch that is running anyway, at
   `area_weight` 930–1870, is the most they are worth.
6. **`max_children = 3` is the one cheap candidate-graph win** (Result 4): 5 of
   the 6 graph-lost divisions have only one of the two parent→daughter edges,
   because the second daughter is not among the 3 nearest. It is a
   candidate-graph key, so it needs its own run, not a watcher sweep, and it
   rebuilds the graph (~20 min).
7. **Divisions are a segmentation problem, not a solver one** (Result 4): the
   ILP takes 35 of the 36 it is offered. The seg round 2 in item 3 should add a
   score for **daughter-pair fusion** — 14 divisions are lost to both daughters
   sitting in one fragment, and `over_merge_rate` at `cell_volume = 2731` is
   blind to it because a just-divided pair is still one cell's worth of voxels.
8. **Gap-closing (skip) edges — the second big lever, and it is not a sweep**
   (Result 6). `add_cand_edges` (`src/mhat/tracking/utils.py:244`) connects
   frame *t* to *t+1* only, so a one-frame detection dropout severs a lineage
   from its frame-0 seed permanently. 39 breaks are a 1-frame gap (622 GT
   nodes) and 21 are a 2-frame gap (377 more) — **62 % of the whole pruned
   loss sits behind an edge type the candidate graph cannot express.** This is
   a core-pipeline change, so it belongs on `mhat_dicty`, and it needs its own
   cost treatment: `drift_dist` over a 2-frame skip is ~2x a normal step, so a
   skip edge needs a penalty of its own rather than inheriting `drift_*`
   unchanged. Measure before building: the cheap version is to allow skips of
   1 frame only and see how many of the 39 the ILP actually takes.
9. **A later crop is the right test bed for seg round 2** — **DONE, and the
   sweep is built and waiting to be launched.** See "SEG ROUND 2" above. The
   crop is `01_cells_f40_49` (frames 40-49, not 30-39: three of the four
   flattened-marker frames are in 30-39) and `base` misses 161 of 1653 markers
   there. **Launch BOTH sweeps** -- `submit_tricseg2.sh` (dense, ranks) and
   `submit_tricseg2s.sh` (t 0-9, vetoes) -- from a LOGIN NODE, and read them
   with `logs/tric_seg_sweep/collect_pair.py`. The normalize points were chosen
   from all 65 frames, not from the crop. The **daughter-pair score is done**
   (`logs/tric_seg_sweep/division_detectability.py`, validated against Result 4
   to the division) — run it on `tricseg2` to break ties; `tricseg2s` has no
   divisions to measure.
   Still open from item 7: **a daughter-fusion score**. `over_merge_rate` at
   `cell_volume = 2731` cannot see two just-divided daughters in one fragment,
   which is 14 of the 49 detection-lost divisions, and the crop holds 25
   divisions to measure it on. The sweep does not have it yet, so round 2 ranks
   on recall + the existing guardrails and the division-specific question needs
   its own pass over the same runs.

### What was done 2026-11-16

- Built the missing **10-frame GT** for `01_cells_short` at
  `01_cells_short/gt/ctc/` (1230 nodes, 1107 edges), with
  `convert_ctc_gt.py` from a TRA folder trimmed to `man_track000-009.tif` and
  a `man_track.txt` clipped to the 123 tracks beginning at or before frame 9.
  The CTC matcher requires equal segmentation shapes, and the `01_cells` GT is
  65 frames — the 2026-11-13 eval config pointed at it and would have raised.
- Dropped `ctc_seg_dir` from the short eval config: **all five CTC SEG
  reference slices are at t = 21, 31, 33, 34, 39**, every one outside the
  crop, so SEG is not measurable on `01_cells_short` at all. (Those are also
  four of the five flattened-marker frames — see Traps.)
- Pruned and evaluated both tracking runs; wrote
  `scratch_configs/tracking/Fluo-N3DL-TRIC/01_cells_short_flow.toml` and
  `scratch_configs/evaluation/Fluo-N3DL-TRIC/01_cells_short_flow_eval.toml`.
- Launched `tricb1` (18:47 UTC) and it finished at 19:22 UTC, all 10 jobs
  DONE. The unpruned evals ran with it.
- Wrote `scratch_configs/evaluation/Fluo-N3DL-TRIC/01_cells_eval.toml` (14:44)
  and pruned `base` to `sweeps/tricb1/runs/base_ctcseeded` (14:48). **The
  session crashed there** — `logs/tric_b1_pruned_evals.sh`, which that config's
  header names, was never written, the other four runs were never pruned, and
  no pruned evaluation was ever run.
- This block was reconstructed from disk on 2026-11-16 at ~15:00: watcher
  status file, run and eval directories, `ctc_prune_report.json`, the LSF job
  logs and `man_track.txt`.
- Pruned the remaining four runs (15:00–15:20), wrote the five per-run pruned
  eval configs and `logs/tric_pruned_evals/{submit_tricb1_pruned_evals.sh,
  collect_pruned.py}`, and fixed the `seg_track_result` trap.
- Answered the two open questions with `logs/tric_divisions/`: **Result 4**
  (divisions are lost at detection, not in the solver) and **Result 5**
  (`area_diff`/`intensity_diff` do discriminate, but the whole edge-cost axis
  has 1.75 % headroom). Both are measurements on `base`, not on a sweep.

### A rough edge worth knowing

The `gt_drift` diagnostic **raises on `flow_result = ""`** —
`Dataset.flow_dirs("")` rejects the empty uid, although the schema defines it
as "no flow on purpose". The metrics survive (diagnostics fail per analysis),
but a no-flow run can never produce the report that prices flow, which is why
`trictrk2_flow` had to exist. If this gets fixed, the right behavior is to
report the `none` row alone.

### Configs in place (all validated, all gitignored)

| purpose | path |
|---|---|
| full-movie seg | `scratch_configs/sweeps/tricfull1_tric_01cells.toml` |
| flow | `scratch_configs/opticalflow/Fluo-N3DL-TRIC/01_cells_short_flow.toml` |
| tracking (no flow) | `scratch_configs/tracking/Fluo-N3DL-TRIC/01_cells_short_noflow.toml` |
| tracking (flow twin) | `scratch_configs/tracking/Fluo-N3DL-TRIC/01_cells_short_flow.toml` |
| evaluation + pruning | `scratch_configs/evaluation/Fluo-N3DL-TRIC/01_cells_short_eval.toml` |
| evaluation (flow twin) | `scratch_configs/evaluation/Fluo-N3DL-TRIC/01_cells_short_flow_eval.toml` |
| submit scripts | `logs/tric_seg_sweep/submit_tricfull1.sh`, `…/submit_tric_flow_and_tracking.sh` |

Each config's header explains why its values differ from the examples —
chiefly `max_edge_distance = 15` voxels (not 60) and flow windows `15` /
`[5, 15, 15]` (not DRO's `51` / `[11, 31, 31]`), both sized from TRIC's own GT
displacement rather than copied.

### Settled decisions — do not relitigate

- **Matcher `ctc`, no threshold key.** Jennifer, 2026-11-13.
- **Metrics `["ctc", "f1_aogm", "track_overlap"]`, selecting on TRA**, scored on
  a result **pruned to the frame-0 GT seeds**. This is the CTC's own protocol,
  not a workaround — see "The GT annotates ~12 % of the cells" below for the
  verbatim note. Use `scripts/05_evaluation/prune_to_ctc_seeds.py` (it names
  TRIC in its docstring); `--dry-run` first, then `track_result` = pruned and
  `seg_track_result` = unpruned. **Never compute SEG on a pruned result.**
- **`cell_volume = 2731` voxels** for any detectability run. The pilot used
  1263 and it was too small; see the corrections section.
- **Axes scale: leave `raw.toml` at 1.0.** TRIC has no voxel size; see "There is
  no voxel size for TRIC".
- **Seg round 2 is now OPEN** (2026-11-16). The full-movie numbers are in and
  recall is 0.9349, not the pilot's ceiling of 1.0000 — see "NEXT STEPS".
- **`01_cells_short` has its own 10-frame GT** at `01_cells_short/gt/ctc/`
  (built 2026-11-16; 1230 nodes, 1107 edges). The CTC matcher requires equal
  segmentation shapes, so the 65-frame `01_cells` GT cannot score a 10-frame
  run. Score the full movie against `01_cells/gt/ctc/`.
- **SEG is not measurable on `01_cells_short`.** All five CTC SEG reference
  slices are at t = 21, 31, 33, 34, 39, outside the crop, so no `ctc_seg_dir`
  belongs in a short-crop eval config.

### Closed — do not re-sweep

Measured negative on the pilot (`tricseg1`, 9 arms, 1230 GT nodes, frames 0–9):

| axis | result |
|---|---|
| `anisotropy` | **harmful and monotone** — recall 1.0000 → 0.9911 → 0.9341 → 0.8927 for none → 2 → 3.8 → 5, candidates got *larger*. TRIC is a cartographic projection, so there is no anisotropic PSF for cellpose's z-resampling to correct; interpolating z only smears neighbours together. |
| `cellprob_threshold` | **SETTLED 2026-11-18: interior optimum at −2.** The pilot's downward sweep was reopened (its loss was *tightness* on saturated frames; the full movie's is recall) and round 2 made −2 the winner of nine arms. −3 and −4 then bracketed it: recall saturates at 1.0000 so the crop stops ranking, while over_merge goes 0.0080 → 0.0405 → 0.1639 dense and 0.0008 → 0.1016 on the control window, `FUSED` moves 1 → 2 for the first time in the campaign, and division resolution falls 24/25 → 23/25. The pool grows only +76 then +98 objects/frame, so below −2 the permissiveness fuses masks rather than finding nuclei. **Do not re-sweep this axis.** |
| `diameter = 22` | worse on both axes, as on Huh7 and MSC |
| `flow3D_smooth` | only rescued recall that anisotropy had broken; pointless with anisotropy off |
| merge parameters | **inert** — `fragRec == gatedRec == ungated` for every arm, because the detecting object is always a single cellpose fragment and the merge tree never rescues a miss |

Round 2 ran the `normalize` upper percentile (99.9 / 99 / 97 / 95 / 93 / 90)
and it is real but weak: monotone, +0.025 recall at best against cellprob's
+0.085, division resolution flat at 16/25 across all four interior points, and
`norm90` still at the edge. Worth one more point only if cellprob ever stalls —
and cellprob has now settled at −2, so it has not.

### Traps that have already bitten

1. **Never `rm -rf` a sweep directory.** Claude destroyed `tricseg1`'s first
   submission this way on 2026-11-13 while clearing it for a `--dry-run`.
   Snapshots are daily at 23:55 UTC, so same-day loss is unrecoverable. To
   validate a spec, change `sweep_id` to a throwaway and dry-run that.
2. **Frames 21, 31, 34, 39 have flattened markers** — 80–94 % sit on the z-plane
   that frame's SEG annotation was drawn on, instead of at the nucleus centre
   (normal frames: ~43 % on the modal plane). The pilot used frames 0–9 and
   avoided them; **the full-movie run does not**, so expect a small artifact
   there.
3. **"The GT is dense" is false** and the evidence for it was circular — SEG cell
   count equals TRA marker count only on the frames whose markers were derived
   from the SEG slice. The GT annotates ~12 % of real nuclei.
4. **`exit 120`**: the first `tricseg1` submission had all 9 seg jobs exit 120
   within ~1 frame of cellpose; the resubmission was clean. Cause unknown — the
   logs were lost to trap 1. If it recurs, keep the logs.

### Code changed this session (`experiments`, UNCOMMITTED)

Over-merge was counted in GT-mask volumes with a hardcoded `OVER_MERGE_RATIO =
20`, which only means "~2 cells" on DRO. Now counted in **whole cells**, with
`cell_volume` and `over_merge_ratio` threaded through like `size_threshold`.
Details in "Code change (2026-11-13…)" below.

```
git add tric_optimization_log.md tests/test_seg_detectability_over_merge.py
git add src/mhat/evaluation/seg_detectability.py scripts/05_evaluation/seg_detectability.py \
        scripts/05_evaluation/collect_seg_sweep.py scripts/02_segmentation/launch_seg_sweep.py
```

`scratch_configs/` and `logs/` are gitignored, so the specs and submit scripts
need no `git add`. Note `scripts/02_segmentation/launch_seg_sweep.py` also
gained a relaunch guard in `c71bc44` (committed by Jennifer mid-session); the
new `[detectability]` keys mean **existing seg sweeps will be refused on
relaunch** — correct, since the scoring rule changed.

### Pilot result in one line

`base` (isotropic, cellpose defaults) won outright: recall 1.0000 and the
tightest candidates (`tight_volume_median` 2764 vox, one cell = 2731). That is
the arm now running on the full movie.

### Arm table (1230 GT nodes, frames 0–9)

`fragRec` == `gatedRec` == `ungated` for **every** arm: the merge tree changes
detectability not at all, because the detecting object is always a single
cellpose fragment. Merge parameters are therefore inert on this dataset.

| arm | recall | tight_vol_med | over_merge @2731 | note |
|---|---|---|---|---|
| **base** | **1.0000** | **2764** | 0.0000 | isotropic, defaults |
| aniso2 | 0.9911 | 2771 | 0.0000 | |
| aniso5 | 0.8927 | 2908 | 0.0000 | |
| aniso38 | 0.9341 | 3057 | 0.0000 | |
| aniso38_fs1 | 1.0000 | 3074 | 0.0000 | flow3D_smooth rescues what anisotropy broke |
| aniso38_d22 | 0.9146 | 3105 | 0.0000 | |
| cpm2 | 1.0000 | 3806 | 0.0008 | |
| aniso38_cpm2 | 0.9228 | 3974 | 0.0053 | |
| aniso38_cpm4 | 0.9211 | 5179 | **0.4184** | genuinely fuses cells |

`collision_rate` is 0.0000 for every arm.

**Anisotropy is closed, and the mechanism makes sense**: recall falls
monotonically 1.0000 → 0.9911 → 0.9341 → 0.8927 for anisotropy none → 2 → 3.8 →
5, and candidates get *larger*, not tighter. TRIC is a cartographic projection,
not a physical volume — there is no anisotropic PSF for cellpose's z-resampling
to correct, so interpolating z by 3.8–5x only smears neighboring nuclei
together. The empirical 3.8 aspect ratio is a property of the projection's
sampling, not of an imaging axis, and cellpose must not be told about it.

**`cellprob_threshold` was swept the wrong way.** −2 and −4 inflate candidates
(2764 → 3806 → 5179 vox) and −4 genuinely fuses cells. The gradient points
*up*; if a round 2 ever happens, sweep +1/+2/+3, plus the still-untested
`normalize` upper percentile.

### `cell_volume = 1263` was too small — corrected

The sweep ran with `cell_volume = 1263` (GT SEG outline: 379 px median area, 22
px equivalent diameter, 5-slice z FWHM). That made `over_merge_rate` read
0.65–0.99 for every arm. It is an artifact: a fragment containing a GT marker
has median volume **2731 vox** (26.4 px equivalent diameter) against a GT
nearest-neighbor spacing of 28.6 px, and **exactly 123 fragments contain the
123 frame-0 GT markers — one each, none shared**. So candidates are one cell
that is ~20 % wider than the hand-drawn outline, not two cells; because volume
goes as diameter cubed, a 20 % diameter overshoot reads as a 2.2x volume ratio.

Re-thresholded post hoc against 2731 (no re-scoring needed — `tight_volume` is
stored per node), over-merge is **0.0000 everywhere except the cellprob-lowered
arms**. Use 2731, not 1263, for any future TRIC detectability run. The ranking
was never affected, since the constant is shared.

### The GT annotates ~12 % of the cells — THIS is the finding

`base` finds **993 objects inside the GT box** (y 586–1907, x 292–1027) where
the GT annotates **123**, and 3660 over the whole field — **29.8x the GT node
count**. The unannotated ones are real nuclei, not noise:

| in-box fragments | n | median mean-intensity |
|---|---|---|
| holding a GT marker | 123 | 685 |
| holding none | 870 | **723** |

(background median 420; 90 % of the unannotated ones are above the annotated
ones' 10th percentile, and their centroid-z distribution follows the same
nuclei layer, peak z=5 against the GT's z=4). There is no small-junk
population: the 10th percentile fragment is already 1523 vox.

**The earlier "GT is dense within its box" claim in this log was wrong.** It
rested on SEG cell count equalling TRA marker count on the annotated slices
(119/119, 117/117, …) — which is circular, because on exactly those frames the
TRA markers were derived from the SEG slice annotation (the same frames,
21/31/34/39, whose markers are flattened onto the SEG plane).

**Consequence: this is the CTC's own protocol, not a defect.** The Cell
Tracking Challenge's "Important note" for TRIC (confirmed verbatim from
celltrackingchallenge.net/3d-datasets, 2026-11-13) reads:

> "Only the lineages of cells in the blastoderm of the beetle, which are at the
> border of the embryonic and extra embryonic tissues will be used for the
> evaluation of the detection, segmentation, and tracking accuracy. **Those
> cells can be identified in the first frame of the provided gold reference
> tracking annotation.** Be aware that any other cells segmented and tracked
> will be considered as errors by the evaluation software used for the Cell
> Tracking Benchmark. By contrast, all extra cells detected and segmented will
> automatically be filtered out by the evaluation software used for the Cell
> Segmentation Benchmark, and thus will not be penalized at all."

So extra cells *are* charged against TRA — because entrants are expected to
submit **only** the seeded lineages. The GT's 123 frame-0 markers are exactly
its 123 lineage roots (305 tracks − 182 with a parent), so the seeding is clean.

**Evaluation protocol (settled, Jennifer 2026-11-13).** TRA stays the selection
metric; it is applied to a *pruned* result. `prune_to_ctc_seeds.py` already
implements this and names TRIC in its docstring:

1. `python scripts/05_evaluation/prune_to_ctc_seeds.py <eval_config> --dry-run`
   — read the lineage-survival count first; it is the ceiling on pruned TRA.
2. Then run the eval with `track_result` = the pruned run and
   `seg_track_result` = the unpruned one, which mirrors the CTC's own split
   (CTB penalizes extras, CSB filters them). Never compute SEG on a pruned
   result.

An earlier draft of this log proposed abandoning TRA for sparse-GT metrics
(TE / track_fractions). That was wrong and is withdrawn — the sanctioned remedy
is pruning, and it keeps the numbers comparable to the published leaderboard.

### Segmentation is probably not the bottleneck — ANSWERED 2026-11-16: it is

The full-movie run settled this. Over-merge and collisions did stay near 0
(0.0000 and 0.0092), but **recall fell to 0.9349** — cellpose drops nuclei
rather than fusing them, and the misses begin exactly where the density rises
(t = 18). So segmentation is the bottleneck after all, just not through the
failure mode this section anticipated. The paragraph below is kept as the
2026-11-13 reasoning.


Recall is saturated (1.0), over-merge is 0 at the corrected cell volume, and
collisions are 0. `base` detects every annotated nucleus in a candidate that is
one cell. A second seg round would be optimizing a number that is already at
ceiling — *on frames 0–9*. The full-movie run (`tricfull1`) re-asks it where
the nuclei pack to 20.2 px, which is below the fragment size; if over-merge and
collisions are still ~0 there, segmentation is settled and the next move is
tracking. The evaluation protocol is no longer open: prune to CTC seeds and
select on TRA (see the handoff). The 870 unannotated cells per frame are real
nuclei and the CTC charges them as errors, which is exactly what pruning
removes.

### Evaluation decisions (Jennifer, 2026-11-13)

- **Matcher: `ctc`, no threshold key.** CTCMatcher takes none and the config
  raises if one is set.
- **Metrics: `["ctc", "f1_aogm", "track_overlap"]`, selecting on TRA.** The full
  set is reported so results stay comparable to the published TRIC leaderboard,
  and TRA is the ranking metric. This dataset therefore *overrides* the general
  AOGM / track_fractions default — but unlike MDA231 01 and MSC, **Division F1
  is meaningful here** (**91** divisions over 305 tracks; 182 counts daughter
  tracks, not divisions — see "DIVISIONS"), so report it.
- **Axes scale: leave `raw.toml` at 1.0.** Resolved by the pilot — anisotropy
  was measured harmful and is closed, so there is no value to copy into the z
  scale, and TRIC has no physical voxel size to fall back on. See below.
- **Pruning: `prune_to_ctc_seeds.py`, `track_result` = pruned,
  `seg_track_result` = unpruned** (added 2026-11-13 once the CTC's own note was
  confirmed verbatim). This is what makes TRA meaningful here.

### There is no voxel size for TRIC, and none can be borrowed

The CTC lists TRIC's voxel size as **"NA due to cartographic projections"** —
this movie is the embryo surface unrolled into a 13-plane slab, not a volume.

**Do not borrow a number from a sibling dataset.** Fluo-N3DL-**TRIF** (same
microscope and objective, full volume) is **isotropic 0.38 µm**; the
0.406 × 0.406 × 2.03 anisotropy belongs to **DRO**. An earlier draft of this
setup asserted "CTC publishes 0.38 × 0.38 × 2.0 for TRIC", which is those two
facts conflated, and it is wrong. `raw.toml`'s scale 1.0 on every axis is
correct by default; only its `unit = "micrometer"` string is misleading.

So anisotropy had to be measured, on the 119 cells of the `t=21, z=4` SEG slice:

| | |
|---|---|
| y/z FWHM | **3.80** (19 px / 5.0 slices) |
| x/z FWHM | 3.40 (17 px / 5.0 slices) |
| per-cell y/z | p10 2.5 · p25 3.2 · **p50 4.0** · p75 4.9 · p90 5.5 |
| across the field | **4.40 vs 3.80** between half-planes, n = 57 each |
| in-plane y/x | 1.12 — not square either |

The field-to-field variation is what a cartographic projection's non-uniform
scale predicts, and is presumably why the CTC declines to state a voxel size.
**No single `anisotropy` value is "correct"** — the sweep picks the best
compromise. Once it does, that value is also the natural candidate for the z
axis scale if we decide to make tracking distances roughly isotropic; until
then `max_edge_distance` and drift must be calibrated from GT displacements
here and never transferred from another dataset.

### Dataset facts measured 2026-11-13 (on `01_cells`)

- **Volume** 13 × 2454 × 1693 per frame, **float64**, 65 frames. `01_cells_short`
  is byte-identical to frames 0–9 (verified).
- **Contrast is bad**: nucleus median 721, background median 479, and background
  p95 (867) sits *above* the nucleus median. Dim nuclei are the expected failure
  mode, which is why `cellprob_threshold` is the second axis of the pilot.
- **Packing**: nearest-neighbor centroid spacing 27 px against a 22 px
  area-equivalent diameter — neighbors touch, so over-merge is the main risk and
  `MaxParents(1)` cannot undo a fusion later.
- **GT is SPARSE — it annotates ~12 % of real nuclei** (corrected 2026-11-13;
  an earlier draft of this line claimed the opposite). Nodes span y 586–1907,
  x 292–1027 of the 2454 × 1693 field, and `base` finds 993 cell-like objects
  inside that box against 123 annotations, at a similar density outside it
  (1023 vs 838 frags/Mpx). The unannotated ones are real nuclei: median mean
  intensity 723 against the annotated ones' 685, background 420. The
  "SEG cell count == TRA marker count" equality that suggested density is
  circular — it holds only on the frames whose markers were derived from the
  SEG slice. Recall and pool counts are therefore both inflated; this is what
  seed-pruning exists to undo.

### How to rank the arms (and a fix that was needed first)

**`over_merge_rate` was recalibrated on 2026-11-13 and is now the PRIMARY fusion
guard here.** It used to be a flat `OVER_MERGE_RATIO = 20` applied to
*candidate volume / GT mask volume*, which only means "bigger than ~2 cells"
when the GT mask happens to be ~1/10 of a cell — true for DRO (75-voxel marker
in a ~710-voxel nucleus) and nowhere else. On TRIC the marker is 9 voxels in a
~1263-voxel nucleus, so a **correct** candidate scored ~140 and every node was
counted as over-merged. The threshold is now stated in whole cells and takes
`cell_volume` as a parameter; see "Code change" below.

`cell_volume = 1263` voxels for TRIC, from the GT SEG annotation: median
in-plane area 379 px over a 5-slice z FWHM, as an ellipsoid
(2/3 × area × z extent). `over_merge_ratio = 2.0`.

**Collisions are nearly blind on this dataset** — the opposite of what the
dense-GT reasoning suggests. Measured on the old 2026-02 segmentation, frame 0:
`over_merge_rate` **0.959** (median candidate 3522 voxels = 2.8 cells) against
**zero** collisions. A collision needs two *annotated* nodes in one blob, and
the GT box is a crop of a field with tissue all around it, so almost every
fusion pairs an annotated nucleus with an unannotated one. Read
`collision_rate` as a lower bound, never as the ranking term.

So: **rank on `recall`, break ties on `over_merge_rate`**, and read
`tight_volume_median` as the plain-language version (~1263 = one cell, ~2500 =
two). `detectability.json` stores absolute volumes, so if the `cell_volume`
estimate is wrong the whole sweep can be re-thresholded without re-scoring.
The raw `size_ratio_*` columns are still candidate-over-marker and run ~140×
larger (391 on that old run); quote the cell-relative numbers.

That old-segmentation measurement is also the clearest evidence that starting
fresh is right: median candidate 2.8 cells means it was fusing neighbors
wholesale.

### The other trap: flattened markers

**Frames 21, 31, 34 and 39 have flattened markers**: 80–94 % of their TRA
markers sit on exactly the z-plane that frame's SEG annotation was drawn on,
instead of at the nucleus center (normal frames put ~43 % on the modal plane).
The pilot uses frames 0–9 and avoids them entirely. **Account for them before
scoring the full 65-frame movie.**

### Code change (2026-11-13, `experiments`, uncommitted)

`OVER_MERGE_RATIO = 20.0` (marker volumes) → `DEFAULT_OVER_MERGE_RATIO = 2.0`
(whole cells), with `cell_volume` and `over_merge_ratio` threaded through like
`size_threshold` / `min_cost` / `max_cost`:

- `src/mhat/evaluation/seg_detectability.py` — cell-relative threshold; both
  values in `make_criterion`, so runs scored against different cell volumes are
  refused a shared table; per-node `tight_volume` and summary
  `tight_volume_median`/`p90`, `gt_mask_volume_median`; `summarize` restructured.
- `scripts/05_evaluation/seg_detectability.py` — `--cell-volume`,
  `--over-merge-ratio`.
- `scripts/02_segmentation/launch_seg_sweep.py` — `[detectability] cell_volume`,
  `over_merge_ratio`, passed through only when set.
- `scripts/05_evaluation/collect_seg_sweep.py` — column docs.
- `tests/test_seg_detectability_over_merge.py` — new regression test.

**No default for `cell_volume`, by design.** Nothing in the ground truth can
supply it: on every CTC-converted GT the mask is a seed marker, not a cell
outline. Without it the over-merge counts report "not measured" rather than a
number scaled to the wrong object, the column blanks, and `collect_seg_sweep`
then ranks on recall alone. The report prints `gt_mask_volume_median` so a
hand-drawn GT whose masks *do* outline cells can be read straight off.

**Side effect: over-merge now works under the `point` matcher too**, which
previously got `None` for want of a GT volume. That is exactly where it is most
needed — sparse point GT is the case where collisions see almost nothing.

Old `detectability.json` files are not comparable to new ones and
`collect_seg_sweep.py` will refuse to rank them together, which is correct: the
rule changed.

### Pilot sweep `tricseg1` — 9 arms

Reference `base` is isotropic at cellpose defaults. Axis 1 is anisotropy
(2.0 / 3.8 / 5.0, bracketing the measured 3.4–4.0); axis 2 is
`cellprob_threshold` (−2 and −4 at anisotropy 3.8, plus −2 isotropic so the main
effect reads without the confound); then single probes of `flow3D_smooth = 1`
(part of DRO's winning combination) and `diameter = 22` (the measured in-plane
value — DRO found this non-monotonic with the optimum at the true diameter,
while Huh7 and MSC measured it negative).

Deliberately not swept, with reasons, in the spec's header comment:
`flow_threshold` (cellpose ignores it under `do_3D`; the launcher refuses it),
the `threshold_labeling` keys, `normalize.percentile` (held at the default
[1, 99], which measures out sanely here — a round-2 axis), `min_size` (inert on
DRO) and `sharpen_radius` (empty segmentation on DRO).

Pool gates are wide open (`size_threshold` 20, cost 0.0–1.0) because **TRIC has
no tracking config yet**, so the recall is a true ceiling. Re-score with the
real values once one exists.

Cost estimate: DRO's 5-frame anisotropy-5 seg ran 50 min on frames 1.7× larger
than these after z-resampling, so expect ~1 h per arm for 10 frames; isotropic
arms much less. Walltime is 4:00 for headroom.

## GT geff provenance — positions are in VOXELS (migrated from agent memory, 2026-11-18)

Both GT geffs were written with `convert_ctc_gt.py` taking their axes from the raw zarr:
`experiments/Fluo-N3DL-TRIC/01_cells/gt/ctc/` (9823 nodes, 9700 edges, 305 tracks, 182
divisions over 65 frames) and `01_cells_short/gt/ctc/` (1230 nodes, 1107 edges).

**`raw.toml` declares scale 1.0 on every axis — correct by default, because TRIC has no
physical voxel size — so those GT positions are in VOXELS, not micrometers.** Everything
downstream is consistent with that today, which is why `max_edge_distance = 15` is 15
*voxels* and not a micrometer figure transferred from another dataset.

**If the raw scale is ever changed, both GT geffs must be regenerated**, and every
distance-valued tracking parameter recalibrated with them. Only the `unit = "micrometer"`
string in `raw.toml` is misleading; the numbers are right.
