# NC281-3color_mov / mov2 — tracking log

> **Created 2026-11-18 by migrating the agent memory store into the repo.** This dataset
> was worked on 2026-08-20/21 and never had a log, because **it has no ground truth** and
> therefore no evaluation stage — so there was nothing for the usual
> optimize-and-score loop to write down. The record below is the dataset
> characterization, the tracking run that was launched, and **one open decision**. Last
> activity 2026-08-21; whether the open decision was ever resolved is not recorded
> anywhere, so treat it as open. Paths are as written at the time (pre-layout-migration).

## The datasets

`NC281-3color_mov` and `NC281-3color_mov2` in `mhat/data/`: three nuclei channels each —
`00_nuclei_c0`, `c1`, `c3` (**note c3, not c2**) — with nuclei labeled in different colors
for sparsity.

**Different camera from NC281-sparse-label. Always check pixel size before reusing
parameters:**

| | NC281-sparse-label | NC281-3color_mov / mov2 |
|---|---|---|
| z | 2.1 µm | 2.1 µm (unchanged) |
| y, x | 0.65 µm | **0.4599853515625 µm** |
| shape T,C,Z,Y,X | 20,1,25,512,512 | 361,1,**23**,1152,1831 / 361,1,**26**,1152,1831 |

XY is **1.413× finer**, z identical, so anisotropy goes 3.23 → 4.57. Temporal sampling is
~3× finer, so **60 frames ≈ the same physical time window** as the reference's 20 — hence
the `01_nuclei_c*` 60-frame crops made with `scripts/make_crop_zarr.py`.

**Two facts make the 60-frame crop load-bearing.** `create_seg_hypotheses.py` holds
whole-movie arrays in RAM: `generate_fluorescent_affinities` builds a `(T,3,Z,Y,X)`
float32, and `get_segmentation` does `affinities[:].astype(float32)`, which copies, plus
`fragments[:]`. At T = 60 that peaks ~**93 GB** (mov) / ~**105 GB** (mov2), fine on 12
slots. **At the full T = 361 it would need 350-590 GB** and would have to stream per
timepoint. `generate_flow_frames` has the same pattern.

**Baseline segmentation is well-behaved on raw (un-denoised) data** — measured on mov/c0
with `scripts/02_segmentation/check_fragments.py`, otsu with spot/outline_sigma
`[0.5, 0.707, 0.707]`: background median 800, otsu threshold ≈ 1300, foreground only
**0.17 %** of voxels, **~640 fragments/frame**, median 109 voxels, ~2 % singletons,
**3.2 s/frame**. No fragment explosion, and otsu did not get pulled onto the background
peak despite the sparsity.

## Tracking run (launched 2026-08-21, `experiments` branch, `mhat-cluster` env)

All 6 channels. Parameters are the NC281-sparse-label `02_nuclei_denoised_train` baseline
with **exactly two changes**, everything else verbatim (`size_threshold = 0` already):

- `max_edge_distance` 35 → **15** µm
- `drift_weight` 100 → **220**, `drift_constant` unchanged at −2000

**Only the 3× frame rate required recalibration — the 1.413× finer XY pixel needs none**,
because the tracking distance parameters are in micrometers and scale from the seg zarr's
`axes` attribute.

Jobs 153486810-153486815, `track_{mov,mov2}_{c0,c1,c3}`, 16 slots / 48 h / queue `local`,
`exp_uid = baseline_3x`. Configs `scripts/04_tracking/{mov,mov2}_{c0,c1,c3}_config.toml`,
submitter `scripts/submit_3color_track.sh`, calibration
`scripts/04_tracking/stats_mov_c0_config.toml`. Per-channel summary table (drift stats,
graph size, track stats, runtime, memory):
**`scripts/04_tracking/summarize_3color_tracking.py`**.

At the end of the 2026-08-21 session `mov_c1` (1.98 h) and `mov_c3` (4.50 h) had finished;
`mov_c0`, `mov2_c0`, `mov2_c1`, `mov2_c3` were still running, with `mov2_c3` expected
~13 h.

## OPEN DECISION — `drift_weight` is ~15 % high

The 4-frame `--stats-only` calibration (job 153486694) measured `drift_dist`
**4.222 ± 3.905**, which gave dw = 220. The full 60-frame runs measure **higher, and
consistently across channels**:

| channel | drift_dist | cost SD @ 220 | ideal dw |
|---|---|---|---|
| mov_c1 | 4.882 ± 4.713 | 1037 | 182 |
| mov_c3 | 4.676 ± 4.323 | 951 | 194 |

Baseline reference: dw = 100 → cost SD 824, break-even 1.30 σ above the mean, and
`ideal dw = 2000 / (mean + 1.30 × std)`. The channels converge near **~190**. **The
4-frame sample under-measured**, and density is *not* the driver — c3 has 2.3× c1's
fragments at the same `drift_dist`. Results at 220 are usable; the decision recorded as
pending was whether to re-run at ~190 once all six reported.

## Resourcing lessons

- **Peak RSS ~71 GB regardless of node count**, dominated by whole-array loads (raw
  float64 + fragments uint64). **8 slots (120 GB) is enough.** 16 was requested only for
  parity with `solve_with_motile.py`'s hard-coded `num_threads = 16`, and **the ILP solve
  takes ~2 s**, so that justification is weak.
- Runtime is almost entirely node extraction, scaling with fragments/frame × Z: 1.98 h at
  290 nodes/frame against 4.50 h at 674. **Not solver-bound at all.**

## Watch items

- **Z flow is unreliable for 20-28 % of nodes.** `z_flow_conf_threshold = 1e-7` is a
  baseline value and is possibly mis-scaled for the new camera; those nodes fall back to
  XY-only `drift_dist`.
- **`adhesion` has usable spread here** (std/mean 0.29-0.42 against 0.25 at baseline);
  `cohesion` is still flat (~0.07-0.09) and useless, as at baseline.
- **No ground truth for either movie**, so there is no evaluation stage. Visual check only,
  via `scripts/04_tracking/visualize_results.py`.
