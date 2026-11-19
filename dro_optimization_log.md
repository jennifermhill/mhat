# Fluo-N3DL-DRO Tracking Optimization Log

## Setup

**Dataset**: Fluo-N3DL-DRO / 01_nuclei. Seg `2026-08-21_12-03-48`, flow `2026-08-21_12-04-20`
(2D Farneback + 3D Lucas-Kanade), 50 timepoints, shape `(50, 125, 603, 1272)`.

**Eval**: `matcher = "ctc"`, `metrics = ["ctc", "track_overlap"]`, no threshold kwarg.
Diagnostics are **disabled for sweep runs** (the baseline eval spent >45 min in the
`fn_nodes` diagnostic) and re-enabled only on a batch winner.

**Metric semantics — read before interpreting any row.** GT is **sparse**: 189
annotated nuclei per frame against ~4,600 predicted objects, all 189 GT tracks
spanning frames 0-49 unbroken, with **zero divisions**.

| metric | use it? |
|---|---|
| `target_effectiveness` (TE) | **YES — primary target** |
| `track_fractions` (TF) | **YES — primary target** |
| CTC `SEG` | **YES** — from 20 pixel-accurate `man_seg` slices, sparsity-independent |
| `fn_nodes`, `fn_edges` | YES — diagnostics |
| `LNK` | partially — edge-only, less sparsity-sensitive |
| `TRA`, `DET`, `track_purity` | **NO — artifacts.** 222,512 "FP" nodes are correct but unannotated; AOGM clamps |

**Pipeline**: cluster-only, `mhat-cluster` env, `module load gurobi` in every tracking job.
Submitted with `scripts/04_tracking/launch_sweep.py`, collected with
`scripts/05_evaluation/collect_sweep.py --metric-set dro`. Division counts come from
`scripts/05_evaluation/count_divisions.py` (GT has none, so no metric reports them).

**Baseline (`full_50tp`, 2026-08-27)**: TE=0.6351, TF=0.6351, fn_nodes=156/9450,
fn_edges=912/9261, LNK=0.8797, SEG=0.7283, ~3,955 divisions produced.

---

## Phase 0 — tooling (2026-08-27)

Not an optimization batch. Four changes, so that cost-only runs stop paying the
~11.9 h candidate-graph build that dominates a 12 h 41 m run:

- `scripts/04_tracking/run_tracking.py` — candidate-graph pickle cache behind a
  `graph_cache_dir` config key, plus `--save-graph` / `--no-graph-cache`. Keyed on
  the graph-affecting config subset only; every weight/constant is excluded so one
  cache serves every cost sweep. Key and path are logged on every run, hit or miss.
- `scripts/05_evaluation/count_divisions.py` — new; division events, nodes, edges,
  tracks, starts, ends for a tracking output dir.
- `scripts/05_evaluation/collect_sweep.py` — new `dro` metric set; `division_weight`
  added to `TUNABLE_KEYS`.
- `scripts/04_tracking/launch_sweep.py` — `graph_cache_dir` / `division_weight` added
  to `OPTIONAL_KEYS`, and `relative_to(REPO)` replaced by a fallback: sweep artifacts
  live under the *data* tree (`.../jennifer/mhat`), which is a sibling of the worktree
  (`.../jennifer/mhat-cluster`), so the old code raised `ValueError` before submitting
  anything. Not in the plan; required to run it at all.

**Validation gate** (§0.2 of the plan): a 3-timepoint run uncached vs cache-loaded,
compared on node ids, edge list and node positions. Result recorded below.

---

### Phase 0 gate result — PASSED (2026-08-27)

3 timepoints, `dro_cachegate_{uncached,build,hit}.toml`, jobs 153758061-64.

| run | mode | wall time |
|---|---|---|
| `cachegate_uncached` | `--no-graph-cache` | 3129 s |
| `cachegate_build` | cache MISS -> build + save | 3134 s |
| `cachegate_hit` | cache HIT -> load | **127 s** |

`verify_graph_cache.py` compared uncached vs cache-loaded: **13,735 nodes and 9,155
edges in both, identical node ids, identical edge list, identical positions.**

**~25x speedup** on the solve-only path, and the 3-timepoint cache is only 0.03 GB
(213,309 edges after hyperedges), so a 50-timepoint mc=3 cache should land near 0.8 GB
rather than the 3-8 GB the plan budgeted.

`count_divisions.py` was cross-checked against the baseline and reproduces the handoff
numbers exactly: **3,955 divisions, 231,752 nodes, 222,949 edges, 8,803 starts,
12,758 ends** (job 153758068).

---

## Batch 1 (2026-08-27) — graph structure

Sweep `dro1`, spec `scratch_configs/sweeps/dro_01nuclei_batch1.toml`, submitted with
`--allow-protected` (`max_children` and `divisions` are both on `PROTECTED_KEYS`).
Each run builds and caches its own graph, then solves at baseline costs, so every run
is both a data point and a reusable cache for the Phase 2 cost sweeps.

| run | max_children | divisions | track job | eval job |
|---|---|---|---|---|
| `g_mc3_div` | 3 | true | 153758191 | 153758192 |
| `g_mc3_nodiv` | 3 | false | 153758193 | 153758194 |
| `g_mc5_nodiv` | 5 | false | 153758195 | 153758196 |
| `g_mc8_nodiv` | 8 | false | 153758197 | 153758198 |
| `g_mc5_div` | 5 | true | 153758199 | 153758200 |

Hypothesis: "`fn_edges` falls sharply from max_children 3 -> 5 -> 8, because 332 of the
537 both-endpoints-matched FN edges were never candidates and `add_cand_edges` ranks
by raw distance (FN median 6.18 um vs TP 1.00 um)."

`g_mc3_div` doubles as a reproduction check: same parameters as `full_50tp`, so it
should return TE=0.6351.

#### Graph sizes (all five built, 2026-08-28)

| run | mc | div | simple edges | after hyperedges | cache |
|---|---|---|---|---|---|
| `g_mc3_nodiv` | 3 | false | 1,283,064 | 1,283,064 | 0.44 GB |
| `g_mc5_nodiv` | 5 | false | 2,136,127 | 2,136,127 | 0.54 GB |
| `g_mc8_nodiv` | 8 | false | 3,411,620 | 3,411,620 | — |
| `g_mc3_div` | 3 | true | 1,283,064 | **5,129,229** | 0.59 GB |
| `g_mc5_div` | 5 | true | 2,136,127 | **14,938,858** | 1.03 GB |

All five built the identical node set (437,264 nodes, 23,984 = 5.5% z-flow-unreliable),
confirming `max_children` / `divisions` touch only edge construction.

**Simple edges scale exactly linearly in `max_children`** (1,283,064 x 5/3 = 2,138,440
vs 2,136,127 actual; x 8/3 = 3,421,504 vs 3,411,620 actual — the ~0.3% shortfall is
boundary nodes with fewer than `max_children` neighbours inside `max_edge_distance`).

**With `divisions = false` no hyperedges are added at all** (`merges = false` too), so
every nodiv run is *smaller* than the mc=3 baseline: even `g_mc8_nodiv` at 3.41M sits
below the baseline's 5.13M. The plan's concern about mc=8 exhausting memory does not
materialise once divisions are off — which is exactly why it prescribed probing
`max_children` in the division-free regime.

`g_mc5_div` is the only genuinely heavy model at 14.94M edges (2.9x baseline); the
12.8M-edge gap against `g_mc5_nodiv` is entirely division hyperedges, making each
div/nodiv pair a controlled comparison over identical linking candidates.

Peak memory across all five stayed at 11.5 GB against the 240 GB that 16 slots give,
so memory was never the binding constraint. Gurobi (not SCIP) confirmed solving.

#### Results

### B1R2: divisions = false at max_children = 3
exp_uid: dro1_g_mc3_nodiv (track job 153758193, 9h13m, exit DONE)
Hypothesis: "Divisions are free (`division_weight = 0`) and unwanted (GT has none), so
disabling them removes the 3,955 spurious splits and raises TE."

| | baseline `full_50tp` | `g_mc3_nodiv` | delta |
|---|---|---|---|
| **TE** | 0.6351 | **0.7044** | **+0.0692** |
| TF | 0.6351 | 0.7044 | +0.0692 |
| SEG | 0.7283 | 0.7178 | -0.0105 |
| LNK | 0.8797 | 0.8893 | +0.0096 |
| fn_nodes | 156 | 190 | +34 |
| fn_edges | 912 | 1021 | +109 |
| ws_edges | 290 | **0** | -290 |

Verdict: **supported, strongly** — this run differs from the baseline in `divisions`
alone, so the isolation is clean. +0.0692 TE is larger than anything the plan projected
from cost tuning. Mechanism is visible in `ws_edges` 290 -> 0: `target_effectiveness`
scores each GT track by its single best-matching predicted track, so every spurious
division truncates that match. 3,955 divisions against a GT containing zero were
cutting predicted tracks apart wholesale.

**This does NOT mean ship `divisions = false`.** The data does contain divisions even
though this GT does not, and the plan fixes the target at ~30 so real divisions survive
for future GT. What this run establishes is the **prize for division tuning**: ~+0.069 TE
is what `division_weight` is playing for, and this is the division-free reference point
to measure the eventual tuned value against.

Cost of the change is modest and worth watching: +34 FN nodes, +109 FN edges, -0.0105 SEG.


### B1R1: max_children = 3, divisions = true (baseline reproduction)
exp_uid: dro1_g_mc3_div (track 153758191, 9h26m)
Hypothesis: "Same parameters as `full_50tp`, so the refactored builder + cache must
return TE = 0.6351 exactly."
TE: 0.6351, TF: 0.6351, fn_nodes: 156, fn_edges: 912, ws: 290, SEG: 0.7283, LNK: 0.8797,
divisions: 3955, nodes: 231752, edges: 222949, starts: 8803, ends: 12758
Verdict: **supported, exactly** — every metric and every count is bit-identical to
`full_50tp`. The Phase 0 refactor is validated at full 50-frame scale, not just on the
3-frame gate. All other batch-1 comparisons rest on this.

### B1R3: max_children = 5, divisions = false
exp_uid: dro1_g_mc5_nodiv (track 153758195, 9h25m)
TE: 0.7164, fn_nodes: 183, fn_edges: 995, SEG: 0.7178, LNK: 0.8922, divisions: 0
Verdict: supported but weak — +0.0120 TE and only 26 FN edges recovered vs mc=3, for
853k extra candidate edges.

### B1R4: max_children = 8, divisions = false
exp_uid: dro1_g_mc8_nodiv (track 153758197, 9h36m)
TE: 0.7211, fn_nodes: 179, fn_edges: 982, SEG: 0.7178, LNK: 0.8936, divisions: 0
Verdict: **premise #1 falsified in its strong form** — 3->8 recovers only 39 of the 332
never-candidate edges (12%) for 2.66x the candidate edges, and each step returns less
than half the previous one (+0.0120 then +0.0047). `max_children` is not "the single
biggest lever"; divisions are worth 4x more. Since mc=8 would have caught the true
successor if it were merely rank 4-8 by raw distance, those edges are not
ranked-but-excluded -- the raw-distance KNN does not surface them at any practical `k`.

### B1R5: max_children = 5, divisions = true
exp_uid: dro1_g_mc5_div (track 153758199, 10h31m; 14.94M edges, the batch's heavy model)
TE: 0.6358, fn_nodes: 131, fn_edges: 849, SEG: 0.7283, LNK: 0.8800, divisions: 5316
Verdict: **falsified, and the most informative run of the batch** — mc5_div has the
**best recall of all five runs** (fn_nodes 131 and fn_edges 849, better than any nodiv
run) yet the **second-worst TE**. Against mc3_div it recovers 63 FN edges for +0.0007 TE,
while producing 1,361 *more* divisions (3,955 -> 5,316). Extra candidates under
`divisions = true` are spent on more spurious branching, not better linking.

#### Batch 1 summary

| run | mc | div | TE | fn_n | fn_e | SEG | LNK | divisions | tracks |
|---|---|---|---|---|---|---|---|---|---|
| `g_mc8_nodiv` | 8 | false | **0.7211** | 179 | 982 | 0.7178 | 0.8936 | 0 | 10302 |
| `g_mc5_nodiv` | 5 | false | 0.7164 | 183 | 995 | 0.7178 | 0.8922 | 0 | 10547 |
| `g_mc3_nodiv` | 3 | false | 0.7044 | 190 | 1021 | 0.7178 | 0.8893 | 0 | 11281 |
| `g_mc5_div` | 5 | true | 0.6358 | **131** | **849** | 0.7283 | 0.8800 | 5316 | 7231 |
| `g_mc3_div` | 3 | true | 0.6351 | 156 | 912 | 0.7283 | 0.8797 | 3955 | 8803 |

**The headline finding is a dissociation: TE on this dataset is fragmentation-limited,
not recall-limited.** The run with the best node *and* edge recall (`g_mc5_div`) scores
0.085 TE below the run with the worst (`g_mc8_nodiv`). `target_effectiveness` credits
each GT track to its single best-matching predicted track, so a spurious division
truncates that match no matter how complete the underlying linking is.

**Consequence for method: `fn_edges` is a poor proxy for TE here** and must not be used
to steer division-related decisions. The plan lists it as the secondary signal; on the
`divisions` axis it points the wrong way. It stays valid *within* a fixed division
regime (it tracks TE correctly across the three nodiv runs).

Ordering of effects measured so far: **divisions (+0.069) >> max_children 3->8 (+0.017)
> max_children under divisions (+0.0007, i.e. nil)**.

SEG is invariant within each division regime (0.7178 nodiv, 0.7283 div) and independent
of `max_children`, confirming these runs changed only which edges were available, never
which nodes were selected.

---

## Batch 2 (2026-08-28) — cost sweeps on the cached mc=8 graph

Sweep `dro2`, spec `scratch_configs/sweeps/dro_01nuclei_batch2.toml`. `max_children = 8` and
`divisions = false` sit in `[base]`, so all 7 runs hit the one cached graph
(`5bcbe28db3b19a19.pkl`) and no run varies a protected key. Tracking walltime dropped
24:00 -> 4:00 since the ~9.5 h build is skipped.

| run | override | drift break-even |
|---|---|---|
| `ref` | *(none)* — must reproduce TE 0.7211 off the cache | 5.71 um |
| `dc2500` | `drift_constant = -2500` | 7.14 um |
| `dc3000` | `drift_constant = -3000` | 8.57 um |
| `dc3500` | `drift_constant = -3500` | 10.00 um |
| `ad500` | `appear/disappear = 500` | — |
| `ad1000` | `appear/disappear = 1000` | — |
| `ad2000` | `appear/disappear = 2000` | — |

Track jobs 153762723/25/27/29/31/33/35, evals 153762724/26/28/30/32/34/36.

Hypothesis (drift): "ILP-rejected FN edges have median drift 6.00 um but cost turns
positive at 5.71 um, so pushing break-even past the FN population recovers them."
Hypothesis (appear/disappear): "At 50 against edge costs near -1000 ending a track is
nearly free; 145 of 205 ILP-rejected FN edges simply end the predecessor's track."

Note this batch tunes costs in the **division-free** regime. That is deliberate: the
eventual shipped config targets ~30 divisions, which behaves much closer to nodiv than
to the 3,955-division baseline, so nodiv is the better proxy to tune against. Division
tuning gets its own batch on a `divisions = true` cache.

#### Results

| run | override | TE | fn_n | fn_e | SEG | LNK |
|---|---|---|---|---|---|---|
| `ad500` | appear/disappear 500 | **0.7226** | 204 | 983 | 0.7133 | 0.8931 |
| `ad1000` | appear/disappear 1000 | 0.7217 | 239 | 1017 | 0.7173 | 0.8889 |
| `ref` | *(none)* | 0.7211 | 179 | 982 | 0.7178 | 0.8936 |
| `dc2500` | drift_constant -2500 | 0.7131 | 154 | 987 | 0.7178 | 0.8924 |
| `ad2000` | appear/disappear 2000 | 0.7065 | 296 | 1100 | 0.7173 | 0.8792 |
| `dc3000` | drift_constant -3000 | 0.7015 | 140 | 989 | 0.7218 | 0.8921 |
| `dc3500` | drift_constant -3500 | 0.6945 | 137 | 1006 | 0.7218 | 0.8897 |

**`ref` reproduced `g_mc8_nodiv` exactly** (0.7211 / 179 / 982 / 0.7178 / 0.8936) — a
third confirmation of the cache, and the first proving a cache *hit* equals the original
*build* at 50 frames.

Verdict (drift): **falsified, monotonically.** Every more-negative `drift_constant` lost
TE: -2000 -> -3500 costs 0.027. It fails informatively — `fn_nodes` *improves*
monotonically (179 -> 137) as TE drops, i.e. cheaper edges recover more nodes and then
wire them into tracks that match GT worse. Same recall-vs-fragmentation dissociation as
batch 1, now on a cost axis. Plan cost-priority #1 is dead.

Verdict (appear/disappear): **shallow, near-null optimum.** Best point in the batch beats
the untouched reference by **+0.0015** — noise. 2000 is clearly harmful (-0.015), and
`fn_nodes` degrades monotonically with the constant (179 -> 296) as expensive endpoints
suppress track starts. Plan cost-priority #2 is effectively exhausted.

**Net ranking of every lever measured so far: divisions +0.069 >> max_children 3->8
+0.017 >> appear/disappear +0.0015 > drift_constant (negative).** Cost tuning in the
division-free regime is essentially done; the remaining prize is divisions.

#### Side probe: does `max_edge_distance` recover the never-candidate edges? (No.)

Jobs 153765339/40, 3 timepoints, mc=8, `divisions=false`, `--stats-only`:

| max_edge_distance | simple edges |
|---|---|
| 15 | 142,126 |
| 25 | 142,234 |

**+108 edges (+0.076%) for a 67% larger radius.** `add_cand_edges` issues a single
`query(..., k=max_children, distance_upper_bound=max_edge_distance)`, so the radius only
adds an edge where a node has *fewer than* `max_children` neighbours already inside it;
where the k-limit binds, a wider radius changes nothing and never re-ranks. Batch 1's
near-perfect linear scaling in `max_children` (99.5% of slots filled at mc=8) already
implied the radius is slack nearly everywhere, and this measures it directly.

It also cannot help *these* edges in particular: FN edges sit at `Pred node dist`
6.479 +/- 2.912 (median 6.176), so ~99% are already inside 15 um. They are excluded by
**rank, not radius** — with true successors typically ~1.0 um away, a 6.2 um sphere holds
far more than 8 competitors.

---

## Batch 3 (2026-09-08) — division_weight bracket

Sweep `dro3`, on the cached mc=3 `divisions = true` graph (`ec45212f86f9879f.pkl`).
mc=3 rather than 5 because B1R5 showed mc=5-with-divisions costs 3x the model for
+0.0007 TE; mc=8-with-divisions was never built (~37M edges).
`appear/disappear` stay at 50 so this isolates `division_weight` — the batch-2 `ad500`
winner was +0.0015, i.e. noise, so folding it in would only blur the comparison.

`DivisionCost` is weight-only on a 0/1 `is_division` attribute, so `division_weight` acts
as a flat per-division penalty; its natural scale is `appear_constant + disappear_constant`
= 100. Bracketing widely first, per the plan, then narrowing to land at 20-40 divisions.

Runs: `dw0` (anchor, = `g_mc3_div`, 3955 divisions), `dw100`, `dw250`, `dw1000`,
`dw4000`, `dw16000`.

Hypothesis: "TE rises toward the division-free reference (0.7044 at mc=3) as
`division_weight` suppresses spurious divisions, and the ~30-division target sits at a
weight where most of the +0.069 is recovered."

#### Results (collected 2026-09-09)

Division counts from job 154186312 (`logs/dro_opt/count_div3.154186312.log`).

| run | `division_weight` | divisions | TE | fn_n | fn_e | SEG | LNK |
|---|---|---|---|---|---|---|---|
| `dw0` | 0 | 3955 | 0.6351 | 156 | 912 | 0.7283 | 0.8797 |
| `dw100` | 100 | 3554 | 0.6389 | 160 | 914 | 0.7283 | 0.8814 |
| `dw250` | 250 | 2963 | 0.6462 | 163 | 930 | 0.7246 | 0.8829 |
| `dw1000` | 1000 | 561 | 0.6903 | 185 | 1003 | 0.7178 | 0.8877 |
| `dw4000` | 4000 | **0** | **0.7043516** | 190 | 1021 | 0.7178 | 0.8893 |
| `dw16000` | 16000 | **0** | **0.7043516** | 190 | 1021 | 0.7178 | 0.8893 |

Verdict: **first half supported, second half falsified — and the second half is the
one the plan depends on.**

TE does rise monotonically as divisions are suppressed, exactly as predicted, and it
lands on the division-free reference *precisely*: `dw4000` and `dw16000` both give
TE = 0.7043515819026023, identical to full float precision to `dro1_g_mc3_nodiv`
(their graphs differ from it by a single isolated node, 230581 vs 230580, which does
not touch TE). The ceiling was predicted and hit exactly — a clean confirmation that
`division_weight -> inf` on a `divisions = true` graph is equivalent to `divisions =
false` at the same `max_children`.

But **the curve is monotonic all the way to zero — there is no interior optimum.**
Every division the solver keeps costs TE. So there is no `division_weight` at which
"most of the +0.069 is recovered" *and* divisions survive; recovery is complete only
when the division count is zero.

**The ~30-division target band was never sampled.** The curve jumps 561 -> 0 between
`dw1000` and `dw4000`, so ~30 divisions sits somewhere in that gap. Narrowing it is
not worth a batch on its own: monotonicity brackets the answer at **TE between 0.6903
and 0.7044**, i.e. the ~30-division requirement costs **0.017 to 0.031 TE** against
the mc=3 division-free reference, and ~0.017 to ~0.031 *plus* the mc=3 -> mc=8 gap
against the current best.

Note this batch ran at mc=3, so its ceiling (0.7044) is structurally below the
current best (0.7211 at mc=8). That was known at launch and does not affect the
verdict — the mechanism result is `max_children`-independent — but it does mean
**batch 3 could not have produced a new best**, and the shippable-config question
now points at an mc=8 `divisions = true` graph that has never been built.

## Batch 4 (2026-09-08) — drift_constant, less-negative direction

Sweep `dro4`, on the cached mc=8 nodiv graph. `collect_sweep` flagged
`drift_constant = -2000` as a HIGH-edge winner: every more-negative value was tested and
lost, so the optimum may lie *less* negative — a direction the plan never proposed.

Runs: `dc1500` (break-even 4.29 um), `dc1000` (2.86 um), `dc500` (1.43 um).

Hypothesis: "TE improves as the break-even drops toward the TP drift median (0.574 um),
because pricing out marginal edges reduces fragmentation."

#### Results (collected 2026-09-09)

| run | `drift_constant` | break-even | TE | fn_n | fn_e | SEG | LNK |
|---|---|---|---|---|---|---|---|
| *(ref, dro2)* | -2000 | 5.71 um | **0.7211** | 179 | 982 | 0.7178 | 0.8936 |
| `dc1500` | -1500 | 4.29 um | 0.7091 | 227 | 1044 | 0.7178 | 0.8868 |
| `dc1000` | -1000 | 2.86 um | 0.6628 | 405 | 1252 | 0.7060 | 0.8647 |
| `dc500` | -500 | 1.43 um | 0.5140 | 1141 | 2100 | 0.6661 | 0.7732 |

Verdict: **falsified, steeply and monotonically.** Every less-negative value lost TE,
and the loss accelerates: -0.012, -0.058, -0.207. Pricing out marginal edges does not
reduce fragmentation — it starves the solve of links outright, and `fn_nodes` blows up
7x (179 -> 1141) as whole tracks fail to form.

**The decisive result: combined with batch 2, `drift_constant = -2000` is now a
bracketed interior optimum.** Batch 2 tested -2500/-3000/-3500 (monotonically worse);
batch 4 tests -1500/-1000/-500 (monotonically worse). The axis is closed in both
directions and the untouched baseline value is the winner.

This also retires the flag that motivated the batch. `collect_sweep`'s "HIGH edge"
warning on batch 2 was an artifact of batch 2 sampling only one side of the optimum;
the check is per-sweep and cannot see across sweeps. Note that `dro4/results.csv` now
carries the mirror-image artifact — `dc1500` flagged at a LOW edge, "extend downward"
— which is likewise spurious, because the value it would extend toward is -2000, which
is already tested and already the winner. **Do not extend this axis.**

---

## Batch 5 (2026-09-08) — node/edge cost rebalance

Sweep `dro5_costbal`, spec `scratch_configs/sweeps/dro_01nuclei_batch5_costbal.toml`, on the
cached mc=8 nodiv graph (`5bcbe28db3b19a19.pkl`). Launched from a separate session
while the agent session owned batches 3-4; hence the distinct `sweep_id` and spec
name. Track jobs 154088595-154088617 (odd), evals 154088596-154088618 (even).

**Motivation.** Every batch through 4 tunes only edge constants and appear/disappear.
The attribute-statistics table from `dro2_ref` says that is the wrong half of the
model:

| attribute | attr mean | attr std | std/mean | cost std |
|---|---|---|---|---|
| cohesion | 0.993 | 0.009 | 0.009 | 15349.6 |
| adhesion | 0.090 | 0.262 | 2.91 | 20268.4 |
| drift_dist | 5.817 | 2.840 | 0.49 | 993.9 |

Node costs run **15-20x above** the edge costs, so the solve is almost entirely "which
nodes" and linking is a free rider. Two further readings: cohesion's *attribute* has
essentially no spread (std/mean 0.009, far under CLAUDE.md's 0.3 line), so with
`num_leaves` scaling it is a flat per-leaf size prior rather than a discriminator,
while adhesion (std/mean 2.91) carries the real per-node signal. And the two node
terms nearly cancel per leaf: cohesion `-500*0.993 + 450 = -46.5`, adhesion
`-100*0.090 + 50 = +41.0`, **net -5.5** — a difference of two ~45s, so net selection
pressure looked like a very sharp untested lever.

Three conditions, 12 runs, all cache hits (cost params are not in the cache key).
Where an axis would move both the cost mean and the cost spread, the constant is
co-adjusted to hold the mean fixed, so each condition isolates one effect:

| condition | runs | isolates |
|---|---|---|
| `cohesion_bias` | cc430/440/450/460/470 | net per-leaf pressure (`= cohesion_constant - 455.5`), swept -25.5 -> +14.5 **through zero**; weight fixed |
| `adhesion_gain` | aw100/200/300/500, `adhesion_constant` 50/59/68/86 | adhesion *discrimination* at fixed cost mean (+41.0/leaf) |
| `drift_gain` | dw350/700/1000, `drift_constant` -2000/-4036/-5781 | drift *discrimination* at fixed cost mean (+36.0/edge); cost std 994 -> 1988 -> 2840 |

`cc450` / `aw100` / `dw350` are deliberate duplicates of `dro2_ref` — per-condition
anchors so each axis brackets, and a triple cache-reproducibility check.

Hypotheses: (1) TE is sharply non-monotonic in `cohesion_constant` with an interior
optimum near the sign flip; (2) TE improves with adhesion spread at fixed mean;
(3) `drift_gain` moves little, and a null there confirms the node terms are binding.

#### Results (collected 2026-09-09)

| condition | run | TE | fn_n | fn_e | SEG | LNK |
|---|---|---|---|---|---|---|
| `cohesion_bias` | `cc470` | **0.7215204** | 182 | 984 | 0.7178 | 0.8934 |
| `adhesion_gain` | `aw300` | **0.7215204** | 182 | 984 | 0.7178 | 0.8934 |
| `adhesion_gain` | `aw500` | 0.7215 | 184 | 985 | 0.7178 | 0.8933 |
| `cohesion_bias` | `cc460` | 0.7213 | 180 | 982 | 0.7178 | 0.8936 |
| `adhesion_gain` | `aw200` | 0.7213 | 180 | 982 | 0.7178 | 0.8936 |
| `cohesion_bias` | `cc450` *(anchor)* | 0.7210884 | 179 | 982 | 0.7178 | 0.8936 |
| `adhesion_gain` | `aw100` *(anchor)* | 0.7210884 | 179 | 982 | 0.7178 | 0.8936 |
| `drift_gain` | `dw350` *(anchor)* | 0.7210884 | 179 | 982 | 0.7178 | 0.8936 |
| `cohesion_bias` | `cc430` | 0.7207 | 178 | 982 | 0.7178 | 0.8936 |
| `cohesion_bias` | `cc440` | 0.7207 | 178 | 982 | 0.7178 | 0.8936 |
| `drift_gain` | `dw700` | 0.7207 | 177 | 983 | 0.7178 | 0.8935 |
| `drift_gain` | `dw1000` | 0.7196 | 176 | 984 | 0.7178 | 0.8934 |

All three anchors reproduced 0.7210884353741497 exactly — the **fourth** cache
validation. Total spread across all 12 runs and all three axes: **0.0019**.

Verdict (cohesion_bias): **falsified.** Nearly flat and monotonic, +0.0008 across a
40-unit swing that carries net per-leaf pressure from -25.5 to +14.5, i.e. *through
the sign flip*. The near-cancellation arithmetic is correct; the ILP optimum is
simply insensitive to it over this range.

Verdict (adhesion_gain): **effectively falsified.** +0.0004 at 3x the adhesion
spread with the cost mean held fixed. The node term's per-node signal is not a lever.

Verdict (drift_gain): **supported, and it is the informative one.** Raising drift
discrimination at fixed mean makes TE slightly *worse* (0.7211 -> 0.7196 at 2.9x
spread). Edge-cost tuning is confirmed exhausted.

**The solution sits on a wide plateau.** `cc470` and `aw300` produced the
*bit-identical* integer solution (TE equal to 16 digits, fn_n 182, fn_e 984, same SEG
and LNK) from genuinely different configs — verified by diffing the generated
`track_configs/`. Two unrelated perturbations landing on one optimum is direct
evidence that the solve is locked against node-cost tuning, not merely insensitive.

**On calling small deltas "noise" (correcting the batch-2 framing).** The solver is
deterministic, and anchors reproduce bit-identically across four sweeps, so there is
no run-to-run noise floor on this dataset. `cc470`'s +0.0004 and batch 2's `ad500`
+0.0015 are *real* effects. They are simply negligible: TE averages over 189 GT tracks
of 50 frames each, so +0.0004 corresponds to roughly **4 frame-assignments across the
entire dataset**. The right verdict is "real but far too small to act on", not "noise".


---

## Cross-batch: FN edges as an error rate per GT edge (2026-09-09)

Denominator is **9,261 GT edges**, read from the baseline diagnostics
(`diagnostics_summary.json` -> `fn_edges.n_gt_edges`), not assumed. It matches the
189 GT tracks x 49 links implied by the sparse-GT structure.

| config | divs | TE | FN edges | err / GT edge | 1 err per |
|---|---:|---:|---:|---:|---:|
| B1R5 — mc=5, div=**true** | 5316 | 0.6358 | 849 | **9.17%** | 10.9 |
| Baseline / B1R1 — mc=3, div=true | 3955 | 0.6351 | 912 | 9.85% | 10.2 |
| B3 `dw1000` — division_weight 1000 | 561 | 0.6903 | 1003 | 10.83% | 9.2 |
| B1R2 — mc=3, div=false | 0 | 0.7044 | 1021 | 11.02% | 9.1 |
| **B1R4 / B2 `ref` — mc=8, div=false** *(incumbent)* | 0 | 0.7211 | 982 | 10.60% | 9.4 |
| **B5 `cc470` — mc=8, div=false** *(best TE)* | 0 | 0.7215 | 984 | 10.63% | 9.4 |

Every config lands in a narrow **9.2-11.0%** band — roughly **one missed link per 9 to
11 GT edges** — across a TE span of 0.635 to 0.722.

**The rate runs backwards against TE.** Sorted by error rate the ordering is close to
inverted: the lowest rate of the whole campaign is B1R5 at 9.17%, which has the
*second-worst* TE; the best-TE config sits at 10.63%, about 1.5 points worse per edge
than the baseline it beats by +0.086 TE. A per-GT-edge error rate is a **recall**
measure, and TE is not recall-limited but fragmentation-limited — division-heavy runs
recover more individual links and then spend them on spurious branches that truncate
each GT track's best match. **Do not steer on this rate.** It is a diagnostic of
linking completeness only, and it is the same trap as `fn_edges`/`fn_nodes`, now in
normalized form.

#### How much of the error was ever reachable by cost tuning

Splitting the baseline's misses by cause (this partition sums exactly to 9,261):

| cause | edges | % of GT edges | reachable by cost tuning? |
|---|---:|---:|---|
| Never candidates — graph construction | 332 | **3.58%** | no — absent from the graph |
| Endpoint node unmatched — segmentation | 270 | **2.92%** | no — upstream of tracking |
| Candidates the ILP rejected | 205 | **2.21%** | yes |

**Only 2.21 percentage points of a ~10% error rate were ever addressable by tuning ILP
costs.** The remaining 6.50 points are decided before the solver sees the graph. This
is the quantitative reason batches 2-5 came back flat, and the strongest argument for
the segmentation / merge-hypothesis direction.

**Accounting caveat.** The two sources disagree slightly on the baseline: CTC reports
`fn_edges = 912` (9.85%) while the diagnostics partition gives 537 + 270 = 807
(8.71%), a 105-edge gap. The diagnostic classifies purely on "both endpoints matched
*and* edge present", whereas CTC also carries `ws_edges = 290` and `ns_nodes = 54` for
this run, so many-to-one matching is penalized differently. The exact 105 edges have
**not** been traced — treat that as an unverified explanation. **Use the CTC
`fn_edges` column** for the rates above: it is the number in every results table and
is consistent across all sweeps. The structural split is available only for the
baseline, since diagnostics are disabled in the sweep eval configs
(`[eval.diagnostics] enabled = false`).

---

## Campaign status (2026-09-09) — cost tuning closed

Batches 2-5 ran 34 runs across every tunable cost axis. **None beat batch 1's
`dro1_g_mc8_nodiv` (TE 0.7211) by more than +0.0004.**

| axis | batch | verdict |
|---|---|---|
| `divisions` on/off | 1 | **+0.069 — the only real win of the campaign** |
| `max_children` | 1 | weak, saturating (+0.017 over 3->8) |
| `drift_constant` | 2 + 4 | **bracketed interior optimum at -2000**; worse in both directions |
| `appear` / `disappear` | 2 | +0.0015 best; 2000 costs -0.015 |
| `division_weight` | 3 | monotonic to the nodiv ceiling; no interior optimum |
| `cohesion_constant` (node bias) | 5 | +0.0008 through the sign flip |
| `adhesion_weight` (node spread) | 5 | +0.0004 at fixed mean |
| `drift_weight` (edge spread) | 5 | *worse* at fixed mean |

**Recommendation: stop tuning ILP costs on this dataset.** The config sits on a wide
plateau at a bracketed local optimum, and batch 5 established that even the dominant
node term — 15-20x the edge costs — cannot move it. This is consistent with what
batch 1 diagnosed structurally: the 332 never-candidate FN edges are a segmentation /
merge-hypothesis failure that no cost can reach.

Two live directions, both requiring a graph rebuild (new cache key):

1. **mc=8 with `divisions = true`, sweeping `division_weight` in the 1000-4000 gap.**
   The top experiment *if the ~30-division requirement stands* — batch 3 only ever ran
   at mc=3, whose ceiling (0.7044) is structurally below the current best, so no batch
   so far has tested a shippable division-preserving config at the winning
   `max_children`. ~37M edges.
2. **Upstream segmentation / merge hypotheses** — `min_merge_cost`, `max_merge_cost`,
   `size_threshold`, or a new `seg_result`. This is where the 332 never-candidate FN
   edges actually live.

Batch 5 was run from a separate session while LSF job 153758047 (the agent session
that owned batches 0-4) was idle; that job was killed 2026-09-09 after its results
were collected and merged here. Its raw terminal log is retained at
`logs/dro_opt/agent_153758047.out`.

---

## 03_nuclei_div — segmentation series under the linajea metric (2026-09-11 to 2026-09-16)

### Setup

**Dataset**: Fluo-N3DL-DRO / `03_nuclei_div`, the t 261-310 crop of the Amat 120828
movie (rebased to frames 0-49, full volume, no spatial crop), chosen because the CTC
`01`/`02` windows contain zero divisions while this crop has 120. Data
`data/Fluo-N3DL-DRO/03_nuclei_div.zarr`; flow `2026-09-10_16-36-58` (shared by every
run below).

**GT**: linajea figshare GT converted by `scripts/05_evaluation/linajea_to_geff.py`,
split into `gt_side_1` (64 divisions, tuning side) and `gt_side_2` (56 divisions,
held out) at `experiments/Fluo-N3DL-DRO/03_nuclei_div/gt/side_{1,2}/`. **Tune on side 1
only.** The runs below did not tune on either side.

**Eval**: `metrics = ["linajea"]`, `linajea_gt = ["gt_side_1", "gt_side_2"]`,
`linajea_match_threshold = 6.09` (um; = 15 linajea world units), `linajea_sparse =
true`, diagnostics disabled. No traccuracy matcher is involved.

**Metric semantics.** `src/mhat/evaluation/linajea_metrics.py`, validated to 0.5%
against Malin-Mayor et al. 2023. Edge-level Hungarian matching; every count is
divided by `gt_edges` (5751 side 1, 5488 side 2); **`sum = FN + IS + FP-D + FN-D`,
lower is better**; FP edges are excluded, which is what makes the metric usable on
sparse GT. A predicted division is judged only when anchored to annotated GT, so
`rec_divisions` (total predicted divisions) is a diagnostic, not a penalty. Division
recall = `tp_divisions / gt_divisions`.

**Baselines on this crop** (`linajea_baselines_t261-310.json`, sum / division recall):

| method | side 1 | side 2 |
|---|---|---|
| linajea | 0.0570, 16/64 | 0.0833, 10/56 |
| TGMM | 0.2420, 6/64 | 0.3198, 2/56 |

The crop is harder than the full movie (linajea 0.046 / 0.054 there).

**Tracking config for every run** = `dro1_g_mc5_div` from 01_nuclei, unchanged:
`drift 350/-2000`, `cohesion -500/450`, `adhesion -100/50`, `appear = disappear =
50`, `division_weight = 0`, `max_children = 5`, `divisions = true`, `merges = false`,
`max_edge_distance = 15`, `size_threshold = 20`, all other costs 0. So the series is a
**one-variable comparison on the segmentation**; nothing about the ILP has been
tuned for divisions yet.

Not submitted through `launch_sweep.py` — hand-written configs in
`scripts/_scratch/dro_03div_full/` (cp3/cp4) and equivalent per-run configs for the
first two; logs under `logs/dro_03div/`, `logs/dro_03div_aniso5fs1/`,
`logs/dro_03div_full/`. `logs/dro_03div_aniso5fs1/` also holds a set of diagnostic
jobs on the `aniso5_fs1` result (candidate recall, detectability, nucleus size,
off-axis; 2026-09-14) whose conclusions are **not** written up here.

### Runs

All cellpose 3D, `merge_thresholds = [1.0]`, `smoothing = [1,1,1]`, 3D affinities.
Seg jobs on `gpu_a100`, 12 slots, one GPU, ~8.3-8.5 h and ~113 GB each.

| exp_uid | seg (`seg_result`) | cellpose deltas | seg job | trk job (eval job) | graph cache | build+solve | peak mem |
|---|---|---|---|---|---|---|---|
| `dro03div_mc5_div` | `2026-09-10_16-35-38` | isotropic, `cellprob 0` | not traced (`2026-09-10_16-10-39` sibling dir is an earlier attempt) | 154271867 | `4443c39e549434e4` (1.11 GB) | 4.0 h / 16 slots | 57 GB |
| `dro03div_aniso5fs1_mc5_div` | `aniso5_fs1` | `anisotropy 5`, `flow3D_smooth 1`, `cellprob 0` | 154271931 | 154273254 (154273255) | `1980a812b9cc15dd` (0.97 GB) | 3.0 h / 8 slots | 45 GB |
| `dro03div_cp3_mc5_div` | `aniso5fs1_cp3` | + `cellprob -3` | 154286573 | 154286574 (154286575) | `c5e96237cd6fdf75` (1.84 GB) | 21.3 h / 12 slots | 94 GB |
| `dro03div_cp4_mc5_div` | `aniso5fs1_cp4` | + `cellprob -4` | 154286576 | 154286577 (154286578) | `de2afc7416e3f85e` (2.20 GB) | 28.4 h / 12 slots | 116 GB |

The Gurobi solve itself is 15-55 min in every case (925 / 1014 / 3204 / 2597 s, one
node, root LP); the rest is the candidate-graph build, which grows with object count.
`seg_result` is in the cache key, so every run was a cache MISS.

#### Results (linajea, both sides; `sum` is the number to compare)

| run | side | sum | FN edges | IS | FP-D | FN-D | div recall | matched / GT edges | pred divisions |
|---|---|---|---|---|---|---|---|---|---|
| `dro03div_mc5_div` | 1 | 0.7460 | 0.7181 (4130) | 39 | 57 | 64 | 0/64 | 1621 / 5751 | 14240 |
| | 2 | 0.8161 | 0.7815 (4289) | 66 | 69 | 55 | 1/56 | 1199 / 5488 | |
| `dro03div_aniso5fs1_mc5_div` | 1 | 0.6743 | 0.6575 (3781) | 21 | 13 | 63 | 1/64 | 1970 / 5751 | 8039 |
| | 2 | 0.7001 | 0.6835 (3751) | 13 | 24 | 54 | 2/56 | 1737 / 5488 | |
| `dro03div_cp3_mc5_div` | 1 | 0.3669 | 0.3398 (1954) | 51 | 53 | 52 | 12/64 | 3797 / 5751 | 11545 |
| | 2 | 0.3427 | 0.3087 (1694) | 63 | 72 | 52 | 4/56 | 3794 / 5488 | |
| **`dro03div_cp4_mc5_div`** | 1 | **0.2841** | 0.2500 (1438) | 70 | 78 | 48 | **16/64** | 4313 / 5751 | 13069 |
| | 2 | **0.2684** | 0.2278 (1250) | 84 | 91 | 48 | 8/56 | 4238 / 5488 | |
| *linajea* | 1 | *0.0570* | *0.0261 (150)* | *117* | *13* | *48* | *16/64* | *5601 / 5751* | *1028* |
| | 2 | *0.0833* | *0.0547 (300)* | *101* | *10* | *46* | *10/56* | *5188 / 5488* | *777* |
| *TGMM* | 1 | *0.2420* | *0.2198 (1264)* | *40* | *30* | *58* | *6/64* | *4487 / 5751* | *3096* |
| | 2 | *0.3198* | *0.3016 (1655)* | *25* | *21* | *54* | *2/56* | *3833 / 5488* | |

FN-D breakdown (side 1 / side 2) as `no_connection + one_unconnected_child`:
`mc5_div` 56+7 / 53+2; `aniso5fs1` 58+5 / 49+5; `cp3` 33+19 / 28+24; `cp4` 25+23 / 19+29.
`unconnected_parent` is 0-1 everywhere.

### S1: isotropic cellpose, cellprob 0 (`dro03div_mc5_div`, 2026-09-11)
exp_uid: `dro03div_mc5_div`
Hypothesis: "The 01_nuclei best config transfers; the crop's error is dominated by
division handling, since `division_weight = 0` was never tested against real divisions."
sum: 0.7460 / 0.8161, FN edges 71.8% / 78.2%, IS 39 / 66, div recall 0/64 / 1/56
Verdict: **falsified — the error is upstream of tracking.** Seven of ten GT edges are
missed outright and only 28% / 22% of GT edges are matched at all; division handling
is invisible behind that. 14,240 predicted divisions against 120 in GT, none of them
on annotated lineages. Worse than TGMM by 3x on the sum.

### S2: anisotropy 5, flow3D_smooth 1 (`dro03div_aniso5fs1_mc5_div`, 2026-09-11)
exp_uid: `dro03div_aniso5fs1_mc5_div`
Hypothesis: "Telling cellpose the true z anisotropy (5x) and smoothing the 3D flows
recovers objects the isotropic model splits or drops, and FN edges fall with them."
sum: 0.6743 / 0.7001, FN edges 65.7% / 68.3%, IS 21 / 13, div recall 1/64 / 2/56
Verdict: **supported but small.** -0.07 / -0.12 on the sum, all of it FN edges; IS and
FP-D both roughly halve (cleaner objects, fewer spurious branches: predicted divisions
14,240 -> 8,039). Still two thirds of GT edges missed, so detection, not linking, is
the bottleneck. The diagnostic jobs on this result (2026-09-14,
`logs/dro_03div_aniso5fs1/`) motivated the cellprob step below.

### S3: cellprob_threshold -3 (`dro03div_cp3_mc5_div`, 2026-09-15)
exp_uid: `dro03div_cp3_mc5_div`
Hypothesis: "The missed GT nuclei are dim and fall below cellpose's default mask
threshold; lowering `cellprob_threshold` recovers them and FN edges drop sharply."
sum: 0.3669 / 0.3427, FN edges 34.0% / 30.9%, IS 51 / 63, div recall 12/64 / 4/56
Verdict: **supported — the largest single step in the DRO campaign.** Sum halves on
both sides; matched GT edges go 1970 -> 3797 (side 1). Division recall appears for the
first time (12/64) *without any division cost*, and the FN-D failure mode shifts: at
cp 0 nearly every missed division had no connected child at all, now 19 of 52 have one
child linked and the other not. Cost: IS and FP-D climb back (more objects, more
branching), but both stay ~0.01 normalized.

### S4: cellprob_threshold -4 (`dro03div_cp4_mc5_div`, 2026-09-16) — **current best**
exp_uid: `dro03div_cp4_mc5_div`
Hypothesis: "Still monotonic: one more unit recovers more dim nuclei than it adds
false objects."
sum: 0.2841 / 0.2684, FN edges 25.0% / 22.8%, IS 70 / 84, div recall 16/64 / 8/56
Verdict: **supported, and the optimum is not bracketed.** -0.08 / -0.07 on the sum;
FN edges are still 88% of the remaining error. Side-1 division recall (16/64) now
equals linajea's on this crop, side 2 (8/56) is two short, all with
`division_weight = 0`. Now at TGMM level on side 1 and better than TGMM on side 2,
still 4-5x linajea. IS (70/84) is under linajea's own (117/101), so identity switches
are not yet the cost of going lower; FP-D (78/91) is where MHAT is worst relative to
linajea (13/10) and is the first thing to watch as the threshold drops further.

### Series summary

- **`cellprob_threshold` is the lever.** 0 -> -3 -> -4 gives sum 0.674 -> 0.367 ->
  0.284 (side 1) and 0.700 -> 0.343 -> 0.268 (side 2), monotonic, driven by FN edges.
  The last step was still the size of the TGMM-linajea gap, so **-5 and -6 must be run
  before anything else**; MDA231's best sits at -6 for the same reason.
- **Anisotropy / flow smoothing alone was worth 0.07-0.12**; the threshold did the rest.
- **The failure mode has moved from detection toward linking.** At cp 0, ~90% of
  missed divisions had no child connected; at cp -4 it is about half, and IS / FP-D
  are rising. Once the threshold is bracketed, `division_weight` (never tuned against
  real divisions — see the 01_nuclei caveat) and the drift / appear terms become live
  again on this dataset, on side 1 only.
- **Both sides move together** (side 2 is now slightly *better* than side 1), so the
  series is not overfitting the tuning side.
- Nothing here changes the 01_nuclei conclusions: this crop has divisions, the CTC
  window does not, and TE was never computed for these runs.

### Next: sweep `dro03div`, cellprob -5 / -6 (written 2026-09-18, not yet submitted)

Spec `scratch_configs/sweeps/dro_03div_cp56.toml`; seg configs and the submit script in
`scratch_configs/experiments/dro_03div_cp56/` (`submit.sh` submits the two GPU seg jobs, then
`launch_sweep.py --dep "ended(seg5) && ended(seg6)"`). Runs `cp5_mc5_div` /
`cp6_mc5_div` -> exp_uids `dro03div_cp5_mc5_div` / `dro03div_cp6_mc5_div`, segs
`aniso5fs1_cp5` / `aniso5fs1_cp6`, tracking and eval identical to S4. Tracking sized
at 16 slots / 48 h (cp4 took 28 h and 116 GB on 12).

Hypothesis: "sum keeps falling to at least -5; the curve flattens or turns by -6 as
FP-D and IS overtake the FN-edge gain, bracketing the optimum at -4 / -5 / -6."

`launch_sweep.py` was changed for this sweep: a linajea-only `[eval]` no longer
requires `matcher`, and `--dep` gates every tracking job on an LSF dependency.

---

## 01_nuclei — segmentation campaign (2026-09-10 to 2026-09-15)

> **Migrated into this log on 2026-11-18 from the agent memory store**, where it had
> been recorded instead of here. It belongs chronologically between "Campaign status
> (2026-09-09)" and the `03_nuclei_div` section, and is appended rather than inserted so
> nothing above moves. Everything below is the primary record — it was not written down
> anywhere else in the repo.

Cost tuning closed on 2026-09-09 with TE 0.7211 and the verdict that **the only remaining
levers were upstream**. This is that upstream campaign.

### The reframing that started it — DRO is 5x anisotropic and cellpose never knew

`01_nuclei.zarr` has z scale 2.03 µm against y/x 0.406 µm — ratio **5.0**. The production
segmentation `2026-08-21_12-03-48` and both `01_nuclei_short` runs set **no `anisotropy`**,
and cellpose defaults it to `None` = isotropic. With z mis-scaled, mask centroids are
displaced along z, and **one z-plane of error is 2.03 µm — larger than the ~1.04 µm of
real per-frame drift.** That reframes "the successor object is not in the segmentation"
as "the object is there but its centre is in the wrong place". Setting `anisotropy = 5.0`
makes cellpose resample z 5× before dynamics, so those runs cost roughly 5× the isotropic
ones.

Scale facts for this dataset: GT TRA markers are uniform **75-voxel seeds**, not nucleus
outlines; GT SEG is per-2D-slice with median 282 px², so a nucleus is ~19 px across in xy
(~7.7 µm) and ~3.8 z-planes, i.e. ~710 voxels.

### droseg1 — wave 1, 12 conditions (complete 2026-09-10)

Sweep over `anisotropy` (unset / 2.5 / 5.0), `cellprob_threshold` (−3, −1, 0, +2),
`flow3D_smooth` (0 / 1 / [2,1,1]) and `min_size`, on `01_nuclei_short` (frames 0-4,
verified byte-identical to frames 0-4 of `01_nuclei`). Spec
`scripts/02_segmentation/dro_seg_sweep.toml`.

Baseline (= production, 945 markers): gated detection recall 0.9915 (8 undetectable);
8 markers in 4 blobs sharing a candidate (0.85%); candidate-centroid offset median
1.40 µm / p90 3.69 µm, 300/937 over 2 µm; candidate volume / marker volume median 14.1.

| run | collided | off_med (µm) | off>2µm | recall |
|---|---|---|---|---|
| **aniso5_cp0_fs1** | **2** | 1.383 | 270 | **0.9947** |
| aniso5_cp0 | 2 | 1.448 | 259 | 0.9735 |
| aniso25_cp0 | 4 | 1.318 | 233 | 0.9841 |
| base_iso_cp0 (production) | 32 | 1.387 | 323 | 0.9947 |
| iso_cp0_fsz2 | 68 | 2.614 | 561 | 1.0000 |
| aniso5_cpm1_fsz2 | 76 | 2.847 | 581 | 0.9989 |

- **`anisotropy = 5.0` cuts collisions 32 → 2** (16×). The single biggest lever found, and
  a correctness fix rather than a tuning choice.
- Bare `aniso5` costs recall (0.9947 → 0.9735); **`flow3D_smooth = 1` buys it back at no
  cost in collisions** — mild smoothing helps *because* anisotropy upsamples z 5× and
  makes the z flow noisier.
- **`flow3D_smooth = [2,1,1]` is strongly harmful either way** (collisions 68-76, offset
  2.6-2.8 µm). Use 1, not a z-weighted list.
- `cellprob_threshold` barely moves anything once anisotropy is right; it only changes
  candidate volume.
- `iso_cp0_fsz2` scores **recall 1.0000 with 68 collisions** — the cleanest demonstration
  that recall must not be the ranking metric while it is saturated.

**Rule written here, later re-scoped twice:** do not rank DRO segmentations on detection
recall (the 75-voxel seeds mean any blob swallowing the seed counts as a detection); rank
on collisions with offset as tiebreaker. **Superseded for any knob that moves recall —
see dro7 below — and inverted on `03_nuclei_div`, where recall is the binding constraint.**

### droseg2 — wave 2, oversegmentation knobs (complete 2026-09-10)

Built on the argument that the merge tree can reassemble fragments but nothing downstream
can split a fused blob. Spec `scripts/02_segmentation/dro_seg_sweep2.toml`.

| run | rescale | collided | off_med / p90 µm | recall | vol med / p90 |
|---|---|---|---|---|---|
| **d19** (true diameter) | 1.58 | **4** | 1.33 / 3.94 | 0.9905 | 12.4 / 28.4 |
| d15 | 2.00 | 6 | 1.35 / 3.77 | 0.9926 | 12.5 / 25.0 |
| ref_iso_cp0 (baseline) | 1.00 | 32 | 1.39 / 4.10 | 0.9947 | 13.8 / 28.1 |
| d12 | 2.50 | 40 | 1.46 / **8.36** | 0.9894 | 12.5 / **65.2** |
| cp4 | 1.00 | 28 | 1.40 / 4.04 | 0.9862 | 8.6 / 18.4 |
| cp6 | 1.00 | 14 | 1.32 / 3.55 | 0.8984 | 5.9 / 12.9 |
| sharpen3 / d12_sharpen3 | — | — | — | **0.0000** | — |

- **The premise was FALSIFIED.** `diameter` is a calibration fix, not oversegmentation
  pressure, and its optimum is the TRUE value: the curve is U-shaped (rescale → collided)
  1.00 → 32, 1.58 (**d19**) → **4**, 2.00 → 6, 2.50 → 40, 3.33 → 68. Overshooting downward
  buys large spurious blobs, not splitting — `d12`'s p90 candidate is 65 marker-volumes
  (~6 nuclei). Both winning knobs (`anisotropy = 5`, `diameter = 19`) are cases of telling
  cpsam the truth about scale, in z and in xy.
- **`min_size` is inert** — `d12_ms3` reproduces `d12` to every decimal, because tracking's
  `size_threshold = 20` dominates anything cellpose does below ~20.
- **`sharpen_radius = 3` yields an entirely EMPTY segmentation**, zero fragments in every
  frame, verified in the zarr. Do not retry sharpening on DRO. (The key is
  `sharpen_radius`, not the `sharpen` the docstring advertises.)
- Why over-segmenting does not pay, measured: `recall_frag` stays ~0.99 at every rung, so
  fragments still clear the CTC 50% bar. The *typical* candidate is correctly sized
  everywhere (12.4-13.8 marker-volumes ≈ one nucleus); the colliding minority falls back
  to merge-tree nodes that grow with rescale, 23 marker-volumes at d19 → **61.7 (~6 nuclei)
  at d9**. More fragments = more badly-fused merge nodes, because the merge tree is built
  from raw-intensity affinities.
- **Anisotropy subsumes diameter**: every aniso5 condition floors at 2 collisions, and
  adding `diameter = 19` only costs recall.
- **Always re-baseline inside the sweep.** Wave 1's `base_iso_cp0` and wave 2's
  `ref_iso_cp0` are the same parameters in separate sweeps and agree exactly (32
  collisions, 0.9947 recall) — but the Aug-2026 run at those parameters gives 8. Compare
  against an arm run in the same sweep, never a number carried over from an older vintage.
- Launcher gotcha, since fixed: `launch_seg_sweep.py --only` used to gate its collect job
  on only the selected runs, firing early and overwriting `results.csv` with a partial
  table. It now gates on every run's det job id.

### `aniso5_fs1` on the full dataset — the biggest single win (2026-09-11/12)

`aniso5_fs1` (`anisotropy = 5.0` + `flow3D_smooth = 1`) re-run through
`dro1_g_mc5_div`'s **unchanged** ILP costs, so segmentation is the only variable.
Pruned TRA, `dro6_aniso5fs1_mc5_div_ctcseeded` vs the previous best
`dro1_g_mc5_div_ctcseeded`:

| | old | aniso5_fs1 |
|---|---|---|
| TRA | 0.6530 | **0.7173** |
| DET | 0.6552 | **0.7192** |
| LNK | 0.6375 | **0.7042** |
| TE | 0.5544 | **0.6547** |
| fn_edges | 3245 | **2651** |
| SEG | 0.7283 | **0.6649** |

Best TRA/DET/LNK/TE/fn_edges of every ctcseeded run by a wide margin — **one segmentation
change beat the entire 5-batch ILP campaign**, vindicating the "remaining levers are
upstream" call. Seeded lineages reaching frame 49 went 87/180 → **118/183**.

**SEG is the one regression** (0.7283 → 0.6649) and it is real, not a pruning artifact —
the eval set `seg_track_result` to the unpruned run. Better centroids and fewer collisions
help *linking*; voxel-level overlap with the SEG GT got worse. **Do not assume a seg that
improves TRA improves SEG.**

Runtime caveat: ~1722 s/frame, 14 h 07 m total, 13× slower than `03_nuclei_div`.

### Error anatomy of the best run (2026-09-14)

Scripts and JSON in `logs/dro_error_anatomy/` (`error_anatomy.py`,
`break_vs_detectability.py`, `bucket_sizes.py`); they join the cached candidate graph, the
unpruned solution, the pruned one and the segmentation's `detectability.json`, which share
node ids, so no geff scale conversion is involved.

**The whole error budget is 123 break events.** 2477 FN nodes = 123 breaks (GT edge whose
source matched, target did not) + 2348 downstream + 6 frame-0 misses — **20.1 lost nodes
per break**, and 50% of breaks are by t=12. 61/123 terminate the lineage; 62/123 continue
onto a wrong object, and those 62 are where the 1654 FP nodes come from (**FPs are
misrouted lineages, not spurious detections**).

**Classify by the matcher's own criterion.** A first pass using "nearest candidate centroid
within 3 µm" reported 52% segmentation and was wrong here: `01_nuclei` is scored with
`CTCMatcher`, which matches on >50% marker coverage with no distance threshold, and the
candidate-centroid offset is median 1.30 µm / p90 3.62 µm, so a 3 µm radius sweeps in
masses of correctly detected nuclei. Classify instead against `detectability.json`'s
per-marker `tight_node` — no radius needed.

| break cause | n | `tight_size_ratio` median (all markers: 11.0) |
|---|---|---|
| GRAPH: detecting candidate outside the k-NN cap | 58 | 21.7 (29 of 58 > 20×) |
| LINK: candidate selected, not on the seeded lineage | 40 | 22.6 (24 of 40 > 20×) |
| SEG: marker genuinely undetectable | 16 | — |
| GRAPH: beyond `max_edge_distance` | 8 | **2652.7**, offset 33.6 µm |
| ILP: edge existed, candidate not selected | 1 | 36.4 |

**Root cause: under-segmentation ~63%** (16 undetectable + 61 whose only covering candidate
is a >20× blob ≈ 2+ nuclei), genuine k-NN-cap ~24%, ILP/linking ~14%. `tight_size_ratio` at
break markers is ~2× the all-marker median and correlates with the predecessor→candidate
distance at **r = 0.94**, so "the edge was never proposed" is mostly a *symptom*: the only
object covering the nucleus is a merged blob whose centroid is ~9 µm away, which both
pushes it out of the k nearest and would make the edge cost-prohibitive anyway (drift
break-even is 5.71 µm at `drift_weight = 350` / `drift_constant = −2000`).

**`max_children` is a hard k-nearest cap, not just the MaxChildren constraint** —
`utils.add_cand_edges` does `next_kdtree.query(..., k=max_children,
distance_upper_bound=max_edge_distance)`. Verified: 2,005,229 simple edges / 409,315 nodes
= 4.9; out-degree reads 25 only because division hyperedges flatten (5 + C(5,2)×2). Rescue
rates in the k-NN bucket: k=8 → 32/66, k=15 → 48/66, k=25 → 54/66.

**Edge-level linking is nearly solved**: only 80 of 9261 GT edges are FN with both
endpoints matched (55 ILP-rejected, 25 never candidates). Their GT displacement is normal
(1.30 µm vs 1.29 TP) while their *predicted* node distance is 6.05 µm and `area_diff` 0.61
vs 0.06 — the same merged-object story.

### Over-merge rate replaces collisions as the seg metric (Jennifer's catch, 2026-09-14)

In `seg_detectability.summarize`, collisions are built as
`claims.setdefault(entry["tight_node"], []).append(marker)` — they fire **only when two
ANNOTATED markers share a candidate.** DRO annotates 189 of ~4600 objects per frame, so a
blob fusing an annotated nucleus with an *unannotated* neighbour is invisible to it, even
though it displaces the centroid and breaks the link just the same. `tight_size_ratio` sees
those, because the blob is simply ~2× the size and it needs only one annotated marker.

**Definition: over-merge rate = fraction of detected markers with `tight_size_ratio` > 20**
(~2 nuclei; the all-marker median is 11.0 = one nucleus).

Re-ranking the 24 existing `01_nuclei_short` runs (`logs/dro_error_anatomy/rerank.py`, off
the existing `detectability.json`, no re-segmentation) gives Spearman(collision rate,
over-merge rate) = **0.75** — correlated, but the disagreements are at the top of the
ranking, where it matters:

| run | recall | collided | >20× | rank by collisions → by over-merge |
|---|---|---|---|---|
| cp6 | 0.8984 | 14 | **2.7%** | 12 → 1 |
| aniso5_cp2 | 0.9767 | 2 | 4.8% | 3 → 2 |
| cp4 | 0.9862 | 28 | 7.1% | 14 → 3 |
| aniso5_cp0 | 0.9735 | 2 | 11.5% | 5 → 4 |
| **aniso5_cp0_fs1** (production) | 0.9947 | 2 | **20.2%** | **1 → 12** |
| ref_iso_cp0 (old baseline) | 0.9947 | 32 | 27.8% | 18 → 18 |

- **`flow3D_smooth = 1` buys its recall by FUSING**: aniso5_cp0 → aniso5_cp0_fs1 is recall
  0.9735 → 0.9947 but over-merge 11.5% → 20.2%. The knob that made `aniso5_fs1` the winner
  is also what leaves it over-merging.
- **`cellprob_threshold` up is the real over-segmentation lever**, which droseg2 dismissed
  on the wrong metric.
- **Where the fused blob comes from, and it settles the fix:** at the 123 break markers the
  detecting candidate is a **base cellpose FRAGMENT in 93%** of cases (114/123, size ratio
  median 22.6), a merge-tree node in only 7% (ratio ~2600 — the runaway agglomerations). In
  the LINK bucket it is 100% fragments, and base fragments alone clear the CTC bar for
  98/123. So **cellpose is emitting single labels spanning ~2 nuclei**; agglomeration is not
  the culprit and `min_merge_cost` / `max_merge_cost` will not help.

### droseg3 on `01_nuclei_short` — the cellprob ladder (complete 2026-09-14)

9 runs, jobs 154285432-154285450, spec `scripts/02_segmentation/dro_seg_sweep3.toml`. All
carry `anisotropy = 5.0` (settled, not under test). Includes an in-sweep re-baseline
`ref_aniso5_cp0_fs1`, per droseg2's vintage lesson.

| run | overmrg | srP90 | collided | off_med | recall |
|---|---|---|---|---|---|
| aniso5_cp5 | 2.1% | 10.1 | 0 | 1.286 | 0.9344 |
| aniso5_cp4 | 3.7% | 12.7 | 0 | 1.371 | 0.9683 |
| **aniso5_cp3** | 4.5% | 15.0 | 0 | 1.391 | 0.9757 |
| aniso5_cp2 | 4.8% | 16.8 | 2 | 1.423 | 0.9767 |
| **aniso5_cp4_fs1** | 7.9% | 17.6 | 2 | 1.329 | **0.9862** |
| aniso5_cp3_fs1 | 10.6% | 20.7 | 2 | 1.335 | 0.9905 |
| aniso5_cp0 | 11.5% | 21.5 | 2 | 1.448 | 0.9735 |
| aniso5_cp2_fs1 | 13.1% | 24.4 | 2 | 1.372 | 0.9926 |
| ref_aniso5_cp0_fs1 (production) | 20.2% | 31.4 | 2 | 1.383 | 0.9947 |

**Premise supported at the pool level**: over-merge falls monotonically with cellprob in
both ladders (11.5 → 4.8 → 4.5 → 3.7 → 2.1% without fs1; 20.2 → 13.1 → 10.6 → 7.9% with
it), so droseg2's "over-segmentation does not pay" really was an artifact of ranking on
collisions. `aniso5_cp2` strictly dominates `aniso5_cp0`.

Code changed for this wave (`experiments` only — `seg_detectability.py` does not exist on
`mhat_dicty`): `src/mhat/evaluation/seg_detectability.py` gained `OVER_MERGE_RATIO = 20.0`,
`n_over_merged` / `over_merge_rate` in `summarize` and a report line, verified against an
independent computation on 3 runs; `scripts/05_evaluation/collect_seg_sweep.py` emits
`over_merged`, `over_merge_rate`, `size_ratio_median/p90` and ranks on over-merge, with
rows from older `detectability.json` sorting last rather than tying at 0.

### dro7 — seg × `max_children`, and the campaign's closing negative (2026-09-15)

4 chains, jobs 154286595-154286608: the two droseg3 winners on the full 50 frames against
production `aniso5_fs1`, crossed with `max_children` 5 vs 8, ILP costs held FIXED at the
`dro6` best. Build `logs/dro7_launch/build_dro7.py`.

| run | TRA | DET | LNK | SEG | fn_edges | fn_nodes | fp_nodes | TE |
|---|---|---|---|---|---|---|---|---|
| **dro6_aniso5fs1_mc5** (previous best) | **0.7173** | 0.7192 | 0.7042 | **0.6649** | **2651** | **2477** | 1654 | **0.6547** |
| dro7_cp4fs1_mc5 | 0.7061 | 0.7080 | 0.6929 | 0.3629 | 2783 | 2634 | **1181** | 0.6500 |
| dro7_cp4fs1_mc8 | 0.6987 | 0.7003 | 0.6881 | 0.3629 | 2819 | 2682 | 1474 | 0.6427 |
| dro7_cp3_mc5 | 0.6747 | 0.6771 | 0.6581 | 0.4521 | 3124 | 2917 | 1327 | 0.6247 |
| dro7_cp3_mc8 | 0.6747 | 0.6767 | 0.6611 | 0.4521 | 3089 | 2878 | 1760 | 0.6230 |

**Every run loses to dro6.** Two clean negatives:

1. **Pruned TRA is monotonically ANTI-correlated with over-merge rate.** over-merge
   20.2% → 7.9% → 4.5% gives TRA 0.7173 → 0.7061 → 0.6747. The segmentation metric improved
   2.5-5× and tracking got worse every time. **`over_merge_rate` describes fusion honestly
   but is NOT a tracking objective.**
2. **`max_children` 8 never beats 5** here: 0.7061 → 0.6987 (cp4fs1) and 0.6747 → 0.6747
   (cp3), while fp_nodes rise sharply (1181 → 1474, 1327 → 1760). The old 3 → 5 gain does
   not extend; the extra k-NN edges are spent on false positives. Combined with the error
   anatomy (k-NN-starved successors sit ~9 µm away, past the 5.71 µm break-even) this
   closes the axis.

**SEG collapses** 0.6649 → 0.3629 / 0.4521: raising `cellprob_threshold` shrinks masks well
below the GT nucleus extent, and DET falls with it as predicted objects stop covering >50%
of the GT marker.

**Unexpected bonus: tracking is 8-16× faster.** Fewer candidates (308,865 / 358,640 nodes
vs 409,315) → 51 min and 1 h 44 against dro6's 14 h 07 m. mc8 costs 2 h 48 / 5 h 06 and
70-80 GB peak. **A higher-cellprob segmentation is a cheap harness** if a future experiment
needs many DRO tracking runs, even though it scores worse.

**Why the trade lost — the 5-frame crop overstated recall.** Full 50-frame
`seg_detectability` closes the loop:

| segmentation | recall 5-frame | **recall 50tp** | undetectable | over-merge 50tp | collided | off>2µm | TRA |
|---|---|---|---|---|---|---|---|
| `aniso5_fs1` | 0.9947 | **0.9930** | **66** | 17.4% | 104 | 2516 | **0.7173** |
| `aniso5_cp4_fs1` | 0.9862 | **0.9657** | **324** | 4.7% | 46 | 2196 | 0.7061 |
| `aniso5_cp3` | 0.9757 | **0.9614** | **365** | 2.9% | 28 | 2127 | 0.6747 |

**The short crop is not a safe proxy for recall.** The 5-frame estimate was high by 2.05
points for cp4_fs1 and 1.43 for cp3, but only 0.17 for the baseline — the error scales with
how much the knob moves recall. Misses concentrate in LATE frames: cp4_fs1 has 41 misses in
frames 0-9 and **137 in frames 40-49**, so frames 0-4 sample the easiest part of the
sequence. Every DRO seg sweep before this was ranked on frames 0-4.

The arithmetic reconciles: undetectable markers went 66 → 324 (+258), at the measured 0.24
breaks per undetectable marker ≈ +62 breaks; over-merged markers went 1637 → 432 (−1205),
at 61 breaks per 1637 ≈ −45 breaks. Net worse, which is what TRA shows.

**Recall dominates fusion on this dataset.** Every segmentation-side metric except recall
improved (over-merge 3.7×, collisions 2-4×, off>2µm 13%, offset p90 3.62 → 2.99) and
tracking still got worse. **This inverts droseg1's "never rank on detection recall" rule**,
which was written when recall sat at 0.99 across every condition and so had no variance to
spend; once a knob actually moves recall, recall is the binding constraint.

### Parked (2026-09-15, Jennifer's call) — 01_nuclei only

Best stands at `dro6_aniso5fs1_mc5_div_ctcseeded`, **pruned TRA 0.7173** (DET 0.7192,
LNK 0.7042, SEG 0.6649, TE 0.6547).

| axis | verdict |
|---|---|
| ILP cost tuning | exhausted over 5 batches, 34 runs, best +0.0004 |
| `divisions` / `division_weight` | TE monotonic to zero divisions; not a shippable endpoint |
| `max_children` | 3→5 helped, **5→8 does not**; extra k-NN edges go to FPs |
| cellpose `anisotropy` | the one big win (TRA 0.653 → 0.717); already applied |
| cellpose `diameter` | non-monotonic, optimum at the true value, not a lever |
| cellpose `cellprob_threshold` up | **falsified downstream** — over-merge 3.7× better, TRA 0.04 worse |
| `sharpen_radius`, `min_size` | empty segmentation / inert |
| learned affinity model | out of scope by design |

**Standing diagnosis:** all 2477 FN nodes trace to 123 break events (20:1), ~63%
under-segmentation — the nucleus is detected but only inside a blob spanning ~2 cells,
displacing its centroid ~9 µm and putting the correct link past the 5.71 µm drift
break-even. The in-scope cure (shrink masks via cellprob) costs more recall than the fusion
it removes, because it shrinks masks off the dim nuclei instead of separating touching ones.

**If it is reopened**, two things to know first: rank on 50 frames, not the 5-frame crop;
and `waterz_params.scoring_function` is untried (`"symmetric"` vs the default
`OneMinus<MeanAffinity>`), but it only reaches the 9 runaway merge-tree blobs, not the 114
cellpose fragments, so the expected ceiling is low.

### Diagnostics gotcha found during this campaign

The FN-node report header read `Proximity threshold: 20.0` even though the eval config
carried `fn_proximity_threshold = 3.0`. Two names, two scopes: `diagnostics.py:102` reads
**`proximity_threshold` inside the `[diagnostics]` table**, while `fn_analysis.py:670` falls
back to **`fn_proximity_threshold` at the TOP LEVEL**, then `match_threshold`, then 20.0. So
`[diagnostics] fn_proximity_threshold` matches neither and silently gets 20 µm, at which
essentially every FN node is classed "matcher miss" (2040 of 2477) and the
segmentation/solver split is meaningless. The per-node distances are still written to
`diagnostics/diagnostics_summary.json`, so a botched run can be re-classified offline.
Choosing R: on DRO the offset between a GT marker centroid and its *correctly matched*
predicted object is median 1.17 µm / p90 2.71 µm, so R = 3 clips ~10% of good matches —
report across R = 2/3/5 rather than trusting one radius. For `dro7` the eval used
`proximity_threshold = 5.0` for this reason.

---

## CTC frame-0 seed pruning, and why pruned TRA disagrees with TE (2026-09-10)

> Also migrated from the agent memory store on 2026-11-18.

### The method

For Fluo-N3DL-DRO / TRIC / TRIF the CTC evaluates only the cells seeded by the **first
frame of the gold reference** and counts every other tracked cell as an error. Those
frame-0 markers ship with the challenge sequences and using them is *required*, not
leakage — only frames 1..T−1 are withheld. **So sparse-GT CTC metrics are obtainable
after all.**

- `src/mhat/evaluation/ctc_seed_prune.py` — match each frame-0 marker to one predicted
  object under the CTC >50%-cover rule, keep everything forward-reachable, write a sibling
  tracking result.
- `scripts/05_evaluation/prune_to_ctc_seeds.py <eval_config.toml> [--dry-run]` —
  `--dry-run` reports matching and lineage survival without copying the segmentation. Run
  it first: **surviving lineages are the ceiling on pruned TRA.**
- `evaluate_tracks.py` gained **`seg_track_result`** — note, NOT `seg_result`, which in a
  *tracking* config is the segmentation-stage uid (`fn_analysis.py:704`). Getting this
  wrong silently scores SEG against the wrong store.

**DRO `full_50tp` (eval `full_50tp_ctcseeded`):** 189 markers → 180 detected, 9 missed at
frame 0, no merge collisions; 231,752 → 7,126 nodes. Only **87/180 lineages reach frame
49** (median last frame 47, mean 34.2). TRA **0.6163**, DET 0.6186, LNK 0.6003 (unpruned
0 / 0 / 0.880). The dominant error is **lineage truncation, not FPs** (fn_nodes 3476 vs
fp_nodes 1173).

### Pruned TRA and TE are different objectives — and the cost campaign optimized the wrong one

Batch of 19 CTC-pruned re-evals (`reevals/dro_ctcprune`, spec
`scripts/05_evaluation/dro_ctcprune_reeval.toml`). Across 20 runs:

| predictor (from the unpruned sweeps) | Pearson r vs pruned TRA |
|---|---|
| `target_effectiveness` | **−0.462** |
| `fn_edges` | **−0.754** |
| lineages surviving to frame 49 | +0.556 |

**Every run with TE ≥ 0.70 scores TRA below the untuned baseline.** The declared TE winner
`dro1_g_mc8_nodiv` (TE 0.7211) gives TRA 0.5690 — 0.047 *worse* than `full_50tp` (0.6163).

**Mechanism.** DRO GT has zero divisions, yet enabling divisions *helps* pruned TRA: with
more than one successor allowed the solver keeps an edge it would otherwise drop, so the
lineage does not break. A spurious division costs a few AOGM points; a broken lineage costs
every node downstream of it. TE barely notices *where* a track breaks, so the cost campaign
drove divisions to zero, raised TE and destroyed TRA. **Those conclusions are valid for TE
only — do not carry them into TRA work.**

Survival is necessary but not sufficient: `dro2_ad2000` has the most surviving lineages
(134) but TRA 0.5974, because its fp 1968 is the highest in the batch.

TRA best at the time was `dro1_g_mc5_div`, TRA 0.6530 (DET 0.6552, LNK 0.6375, fp 1736,
fn 3072, ns 25), differing from `full_50tp` in **`max_children` 3 → 5 alone**, both with
`divisions = true`; 110/180 lineages survive vs 87. **Superseded 2026-09-12** by
`dro6_aniso5fs1_mc5_div` at TRA 0.7173 — same ILP costs, better segmentation.

Left untested: `max_children = 8, divisions = true`. With divisions on only mc 3 and 5
exist and TRA was still rising at mc 5. Costs a full graph rebuild (~12 h) — both
`max_children` and `divisions` are in `GRAPH_CACHE_KEYS`, so it is a cache miss. Note dro7
later closed mc 5 → 8 with `divisions` as configured there.

## droseg3 on `03_nuclei_div_short` — cellprob DOWN (complete 2026-09-14)

> Migrated 2026-11-18. Both this and the `01_nuclei_short` sweep were named `droseg3` and
> ran concurrently; sweep dirs are dataset-scoped so the collision was harmless. **They
> push `cellprob_threshold` in OPPOSITE directions** — down here (dim, detection-limited
> nuclei), up on `01_nuclei` (fused nuclei).

| label | centroid recall | over-merge | collide | cov p50 |
|---|---|---|---|---|
| `cp_m6` | 0.9621 | 0.4439 | 0.0543 | 791 |
| `cp_m5` | 0.9358 | 0.2897 | 0.0510 | 610 |
| **`cp_m4`** | **0.8905** | 0.1652 | 0.0444 | 472 |
| `cp_m3` | 0.8033 | 0.0903 | 0.0263 | 388 |
| `cp_m2` | 0.6790 | 0.0539 | 0.0181 | 305 |
| `cp_m1` | 0.5440 | 0.0352 | 0.0099 | 247 |
| `cp_m2_d16` | 0.5276 | 0.0403 | 0.0115 | 235 |
| `ref_cp0` | 0.4198 | 0.0212 | 0.0033 | 200 |
| `d16` | 0.2905 | 0.0087 | 0.0016 | 180 |

- **`cellprob_threshold` is a huge lever here: centroid recall 0.42 → 0.89 at `cp_m4`.**
  The optimum is bracketed on marginal net (recall gained minus over-merge paid): the step
  turns negative at `cp_m4 → cp_m5` (+0.045 recall for +0.125 over-merge). Best cumulative
  net is `cp_m4` (+0.327), with `cp_m3` close (+0.314) at little more than half the fusion
  (0.090 vs 0.165) — **`cp_m3` is the conservative pick since fusion is irreversible.**
- **`diameter` is DEAD on this dataset and declaring it actively hurts.** `d16` is the
  worst condition (0.2905, −0.129 below baseline) and `cp_m2_d16` (0.5276) is well below
  `cp_m2` alone (0.6790). **droseg2's "optimum at the TRUE diameter" did NOT transfer** —
  plausibly because `rescale = 30/d` upscales, and upsampling a dim object adds no signal.
- **over-merge runs 3-4× collisions at every rung** (cp_m4: 0.165 vs 0.044). On sparse GT
  `collision_rate` needs two annotated nuclei in one blob and so misses nearly every
  fusion — treat it as a lower bound. Ranking on collisions alone made `cp_m3 → cp_m4` look
  like an easy win (+0.069 net); with over-merge it is +0.012. Threshold here is 863 vox =
  411 (one 03div nucleus) × 2.1, and `cover_volume_p50/p75/p90` are recorded so it can be
  re-derived.
- **Not validated downstream.** All of this is centroid recall on a 5-frame crop; the
  decisive test is a full 50-frame segmentation at cp_m3/cp_m4 → tracking → linajea eval
  against the current `aniso5_fs1` numbers.

### linajea GT — verification and three traps (2026-09-11, migrated 2026-11-18)

The two GT sides (now `<D>/gt/side_{1,2}/`, each a `correct_tracks.zarr` converted by
`scripts/05_evaluation/linajea_to_geff.py`) were verified against
`linajea_baselines_t261-310.json` under LSF job 154272882:

- **Edge counts match the published baselines exactly** — side_1 5,882 nodes / 5,751
  edges, side_2 5,603 / 5,488, against `gt_edges` 5751 and 5488 in the baselines file. The
  conversion and the crop window are right, so results are directly comparable to the
  published figures.
- **The geffs are already cropped AND rebased to t = 0..49**, matching the 50-frame
  `03_nuclei_div` zarr. **Do not pass `linajea_t_min` / `linajea_t_max` for these** — the
  frames are no longer in the original t261-310 numbering.
- **The two sides annotate disjoint cells.** Scoring side_2 against side_1 gives
  normalized `fn_edges = 1.0` — zero edges matched. They must be **scored independently**,
  exactly as the baselines report them, and never concatenated.
- `linajea_metrics.evaluate(gt, gt)` is error-free on this GT (0 FN/FP/IS, 5751/5751
  matched), so the metric is self-consistent.

Metric defaults, both correct for DRO: `MATCHING_THRESHOLD_UM = 15 * 0.406` (6.09 µm) and
`DEFAULT_VOXEL_SIZE = (2.03, 0.406, 0.406)`.
