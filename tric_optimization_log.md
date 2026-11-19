# Fluo-N3DL-TRIC — tracking optimization log

## RESUME HERE — 2026-11-19: the full-movie `cpm2` segmentation has LANDED. Tracking is next.

Both things that were in flight on 2026-11-18 are now done, and they agree:
the cellprob axis closed at -2 (ten-frame windows, section 2 below), and the
full 65-frame run at -2 confirms the crop's prediction on the movie tracking
will actually run on. **`seg_result = "sweeps/tricfull1/runs/cpm2"` is the
operating point.** Nothing has been submitted for tracking yet.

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

### RESULT 8 — `max_children` starves DIVISIONS, not ordinary links (2026-11-19)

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
costs at most one edge in the whole movie. **Do not expect a TRA or AOGM gain
from raising it** — the ~2000 FN edges are all node-detection failures, which
is Result 6 again. Caveat: this classification only sees GT edges whose *both*
endpoints matched, so it is silent about the rest; but an edge whose endpoint
was never detected is a detection problem, not a k problem.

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

### What to run next — tracking, the `tricb1` recipe with one key changed

Nothing is queued. `01_cells/tracking/` still holds only `sweeps/tricb1` from
2026-11-16 and there is no optical flow run at all (Result 2: flow is a wash
here, `flow_result = ""`).

`seg_result = "sweeps/tricfull1/runs/cpm2"`, prune to the 123 frame-0 seeds,
evaluate against the 65-frame GT at `01_cells/gt/ctc/`, select on TRA. Three
things to fold into that batch, all already decided:

- **the drift axis must extend DOWNWARD** — `dw100` won batch 1 at the bottom
  edge of the swept range, so `drift_weight` 50 and 25 at
  `drift_constant = -1500` (NEXT STEPS 4b);
- **RAISE `max_children` above its current 3** — the earlier wording
  "`max_children = 3` is the cheap candidate-graph win" (NEXT STEPS 6) names
  the *current* value, not the target, and reads backwards. 3 is what
  `tricb1` ran; the win is going UP. 5 of the 6 graph-lost divisions were
  missing one parent→daughter edge because the second daughter was not among
  the 3 nearest (Result 4). It rebuilds the graph, so it needs its own run.
  **Test 5, and measure the rank distribution before assuming 5 is enough** —
  see RESULT 8.
- **re-check `dw100` on the new pool before treating it as the operating
  point.** Batch 1's costs were tuned on base's pool and cpm2's is 4.05 %
  larger with 511 more detectable markers. That is a re-tuning point, **not**
  a reason to expect the bigger pool to track worse; see the correction below.

Also worth one cheap look now that divisions are fusion-limited: `max_children`
aside, 17 fused pairs is the ceiling on Division F1 no matter what the solver
does — 67/91 = 0.736 is the best division recall any tracking run on this
segmentation can reach.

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

**The pruned evaluations still have to be submitted** — they need ~14.5 GB,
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
