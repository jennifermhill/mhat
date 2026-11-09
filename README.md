# mhat: Multi-Hypothesis Affinity Tracking

[![ci](https://github.com/jennifermhill/mhat/actions/workflows/ci.yaml/badge.svg)](https://github.com/jennifermhill/mhat/actions/workflows/ci.yaml)

MHAT does multi-hypothesis segmentation and tracking for 2D+time and 3D+time microscopy
movies. Each frame is cut into small fragments, which are agglomerated by affinity into a
merge tree: every node of the tree (a fragment or a merge of fragments) is a candidate
detection. Candidates in consecutive frames are linked into a candidate graph, using
optical flow to predict motion, and an integer linear program (ILP) picks the
segmentation and the tracks together: one non-overlapping set of candidates per frame,
and the links between them.

## Installation

One environment covers the whole pipeline, on Linux, Windows and macOS. Everything comes
from public conda-forge and PyPI.

```bash
git clone https://github.com/jennifermhill/mhat
cd mhat
conda env create -f environment.yml     # creates the env "mhat", napari viewers included
conda activate mhat
pip install -e ".[flow3d]"              # 3D data only: 3D optical flow (pulls torch)
pip install -e ".[dev]"                 # test tooling
pytest
```

For a byte-reproducible install, use the committed lockfile instead. `uv.lock` is a
single universal lockfile — it resolves every platform at once, so the same file serves
Linux, Windows and macOS:

```bash
uv sync --locked --extra dev            # exactly the versions CI tests
uv run pytest
```

Regenerate it with `uv lock` whenever `pyproject.toml` changes; CI fails if the two
drift apart.

The core install is **headless and CPU-only** — no torch, no CUDA, no GPU. It covers
every stage for **2D** movies: threshold segmentation and waterz affinity agglomeration,
2D optical flow, tracking and evaluation. **3D movies also need `.[flow3d]`**, because
tracking a 3D movie with optical flow requires 3D flow. The cellpose segmentation
backend needs `.[segmentation]`.

Requires **Python 3.11 or newer**. That floor comes from `motile-tracker`; everything
else in the stack accepts 3.10.

### Solver

The ILP is solved with **SCIP by default**, which ships inside the `pyscipopt` wheel —
no separate install and no license. Gurobi is optional and much faster on large
problems:

```bash
pip install -e ".[gurobi]"              # requires your own Gurobi license
```

When a full Gurobi license is found it is used automatically; otherwise the solve falls
back to SCIP (the tracking run prints which one it used). Both find the same optimum,
but when several solutions cost exactly the same they may pick different ones, so check
the solver first when a rerun differs.

### Optional extras

| Extra | What it enables | Notes |
|---|---|---|
| `.[napari]` | The per-stage `visualize_results.py` viewers and `render_tracks_video.py` | Already included by `environment.yml` |
| `.[flow3d]` | 3D Farneback optical flow | Needed for 3D movies; pulls `torch` |
| `.[segmentation]` | The cellpose backend (`seg_method = "cellpose"`) | Pulls `torch` |
| `.[all]` | `napari` + `flow3d` + `segmentation` | Not literally everything — omits `gurobi` |
| `.[gurobi]` | Gurobi instead of SCIP | Needs your own license |
| `.[dev]` | Tests, linting, lockfile tooling | |

Extras are additive and can be combined: `pip install -e ".[napari,flow3d]"` is the same
as installing each in turn. Note pip has no "uninstall an extra" operation — to back one
out, rebuild the environment.

All extras are safe to add to an `environment.yml` environment, including together via
`.[all]`. That is not automatic — it is why `environment.yml` keeps the conda layer down
to just the interpreter and lets pip install everything else, napari included.

<details>
<summary><b>Why the conda layer is minimal (measured, not folklore)</b></summary>

Three environment shapes were built and probed on 2026-08-24:

| Shape | 3D Farneback | cellpose |
|---|---|---|
| conda-forge napari + pip torch | aborts | aborts |
| conda-forge napari + conda-forge torch | aborts | aborts |
| **all-pip (what `environment.yml` builds)** | **works** | **works** |

The abort is `OMP: Error #15: Initializing libomp.dll, but found libiomp5md.dll already
initialized`, and it happens at *import*, not at install — so the install looks fine and
the failure only shows up when you actually run 3D flow or cellpose.

conda-forge's napari pulls in conda numpy (linked against MKL, which loads Intel's
`libiomp5md`) and conda numba (linked against LLVM's `libomp`). pip's torch wheel bundles
a third copy. Two OpenMP families in one process abort. pip's numpy ships a
self-contained `scipy-openblas` instead of MKL, so an all-pip environment only ever loads
one runtime.

Installing torch from conda-forge first does **not** help: the `flow3d`/`segmentation`
extras declare `torch`, so pip installs its own wheel over the top of conda's.

For CUDA builds follow [pytorch.org](https://pytorch.org) rather than pinning a `+cuXXX`
wheel here.
</details>

**`opticalflow3d`** is a PyTorch fork
([jennifermhill/opticalflow3d](https://github.com/jennifermhill/opticalflow3d)), not the
cupy/CUDA package of the same name on PyPI. It is GPLv3 while mhat is BSD-3, so it stays
a separate distribution. Note the import name is capitalized: `from opticalflow3D.helpers ...`.

**`waterz`** (affinity agglomeration, stage 02) is a core dependency. Since 0.10.0 PyPI
ships prebuilt wheels for Linux, Windows and macOS, and the two scoring functions MHAT
uses — the default mean affinity and the size-ratio `scoring_function = "symmetric"` —
are compiled into the wheel, so no C++ toolchain or Boost is needed. Any other
`scoring_function` (for example `"random"`) is compiled on first use through `witty`
and does need a C++ compiler plus Boost headers.

## Pipeline

Each numbered stage under `scripts/` is one script that takes one TOML config and writes
into an output directory you choose.

| Stage | Script | Does |
|---|---|---|
| `02_segmentation` | `create_seg_hypotheses.py` | Fragments, affinities and the merge history |
| `03_opticalflow` | `opticalflow.py` | Farneback optical flow between frames, 2D and/or 3D |
| `04_tracking` | `run_tracking.py` | Builds the candidate graph and solves the ILP |
| `05_evaluation` | `evaluate_tracks.py` | Tracking and segmentation metrics via [traccuracy](https://github.com/live-image-tracking-tools/traccuracy) |

Every stage has a commented `*_config_example.toml` next to its script, which is the
reference for its keys.

### Quickstart

This walks one Cell Tracking Challenge (CTC) sequence through the pipeline. Any movie
works the same way once it is a zarr array (see [Input data](#input-data)).

**1. Convert the raw movie and its ground truth.**

```bash
python scripts/ctc_to_zarr.py ctc/Fluo-C3DL-MDA231/01 data/MDA231_01.zarr \
    --time-scale <frame interval> --time-unit second   # --voxel-size Z Y X if the tifs lack it
python scripts/05_evaluation/convert_ctc_gt.py ctc/Fluo-C3DL-MDA231/01_GT/TRA \
    results/MDA231_01/gt/ctc --raw data/MDA231_01.zarr
```

**2. Make a config for each stage.** Copy each example to a local config and edit it.
Configs named `scripts/<stage>/<name>_config.toml` are git-ignored, so local edits stay
out of the repository:

```bash
cp scripts/02_segmentation/seg_config_example.toml   scripts/02_segmentation/seg_config.toml
cp scripts/03_opticalflow/flow_config_example.toml   scripts/03_opticalflow/flow_config.toml
cp scripts/04_tracking/tracking_config_example.toml  scripts/04_tracking/tracking_config.toml
cp scripts/05_evaluation/eval_config_example.toml    scripts/05_evaluation/eval_config.toml
```

In each, set `raw_path = "data/MDA231_01.zarr"` and `output_dir = "results/MDA231_01"`
(evaluation takes only `output_dir`). Giving each run a readable `exp_uid` makes the next
step easier; without one the uid is a timestamp.

**3. Run segmentation and optical flow.** The two are independent.

```bash
python scripts/02_segmentation/create_seg_hypotheses.py scripts/02_segmentation/seg_config.toml
python scripts/03_opticalflow/opticalflow.py scripts/03_opticalflow/flow_config.toml
```

**4. Track.** In `tracking_config.toml`, set `seg_result` and `flow_result` to the uids of
the two runs from step 3, then:

```bash
python scripts/04_tracking/run_tracking.py scripts/04_tracking/tracking_config.toml
```

Set `verbose = true` to print a table of every cost attribute's mean and spread before
the solve; it is the starting point for tuning (see [Tracking costs](#tracking-costs)).

**5. Evaluate.** In `eval_config.toml`, set `track_result` to the tracking run's uid,
`gt_tracks` / `gt_seg` to the two stores from step 1, and the matcher (see
[Evaluation](#evaluation)), then:

```bash
python scripts/05_evaluation/evaluate_tracks.py scripts/05_evaluation/eval_config.toml
```

The metrics are written to
`results/MDA231_01/tracking/<uid>/evaluation/<label>/track_metrics.json`, beside a copy
of both configs and a `diagnostics/` folder that sorts the errors (for example, whether a
missed ground-truth link was never a candidate or was a candidate the solver rejected).

**6. Look at the result** (needs the napari extra):

```bash
python scripts/04_tracking/visualize_results.py results/MDA231_01/tracking/<uid>
python scripts/04_tracking/visualize_results.py results/MDA231_01/gt/ctc   # the ground truth
```

`scripts/02_segmentation/visualize_results.py` and
`scripts/03_opticalflow/visualize_results.py` show the other stages' runs, and
`scripts/04_tracking/render_tracks_video.py` renders tracks over the raw movie to mp4
(Windows and macOS).

### Input data

The raw movie is a zarr v2 array `(t, c, *spatial)` — `(t, c, z, y, x)` or `(t, c, y, x)`
— with an `axes` attribute that gives each axis's name, type, unit and scale (voxel size
and frame interval). Segmentation reads channel 0. Converters in `scripts/`:

| Script | From |
|---|---|
| `ctc_to_zarr.py` | A CTC sequence folder of `tXXX.tif` |
| `nd2_to_zarr.py` | Nikon `.nd2` — a template: edit the paths at the top; needs `pip install nd2` |
| `n5_to_zarr.py` | A time range of an N5 volume |
| `create_zarr.py` | An OME-zarr, one output zarr per channel |

Ground truth for evaluation is a [geff](https://github.com/live-image-tracking-tools/geff)
graph, plus optionally a label image of the ground-truth cells:

- CTC ground truth: `scripts/05_evaluation/convert_ctc_gt.py` (above).
- Tracks exported from [motile-tracker](https://github.com/funkelab/motile_tracker) work
  as they are.
- Tracks in a CSV table: `scripts/csv_to_geff.py`.

### 2D and 3D

The pipeline works out whether a movie is 2D or 3D from its `axes`; there is no 2D
switch. A few config values have one entry per spatial axis and must match:

| Config | 3D | 2D |
|---|---|---|
| seg `[affinity_params] smoothing` | `[1, 1, 1]` | `[1, 1]` |
| seg `[affinity_params] neighborhood` | `[[1,0,0], [0,1,0], [0,0,1]]` | `[[1,0], [0,1]]` |
| flow | `[2d] do_2d` optional, `[3d] do_3d = true` | `[2d] do_2d = true`, `[3d] do_3d = false` |
| tracking `drift_distance` (no-flow runs only) | 3 values | 2 values |

The neighborhood must step along z, then y, then x (step size is free, order is not); the
segmentation checks this and stops otherwise. For a 3D movie, 2D flow adds an in-plane
estimate on top of the 3D flow, but 3D flow is required.

### Output layout

You give three kinds of path, with no required structure relative to each other:

- **`raw_path`** — the raw movie.
- **`output_dir`** — one directory per raw movie, holding everything computed from it.
- **ground truth** — for evaluation only: `gt_tracks` (a geff), optionally `gt_seg` and
  `ctc_seg_dir`. The pipeline never writes to these.

Inside the output directory the layout is fixed, so each stage finds the others' runs by
uid (a timestamp unless you set `exp_uid`):

```
<output_dir>/
    raw.toml                       the raw movie this directory belongs to
    segmentation/<uid>/            data.zarr  merge_history.csv  config.toml
    opticalflow/{2d,3d}/<uid>/     flow.zarr  config.toml
    tracking/<uid>/                pred_tracks.zarr  pred_seg.zarr  config.toml
        evaluation/<label>/            track_metrics.json  eval_config.toml  diagnostics/
    gt/<label>/                    a convenient place for ground truth (not required)
```

- Every run saves the config that made it. A tracking run's config names the
  segmentation and flow runs it read (`seg_result`, `flow_result`), and records the
  solver, library versions and git commit it ran with.
- A uid can also be a relative path, to group runs inside a stage, e.g.
  `tracking/sweeps/<sweep_id>/runs/<label>` is the run `sweeps/<sweep_id>/runs/<label>`.
  Use forward slashes; a run can't sit inside another run.
- `raw.toml` ties the directory to one raw movie: segmentation, optical flow and
  tracking refuse to run with a different `raw_path`, so results from two movies can
  never be mixed. If the movie moves, or you work on another machine, update its `path`.
- A run is marked complete only when its stage finishes; later stages refuse to read an
  unfinished run.
- Evaluations live inside the tracking run they score, one directory each, named
  `<ground truth>_<metrics>_<timestamp>`, so evaluating against another ground truth or
  metric set never overwrites an earlier result. No run is ever redone in place: a
  fixed `exp_uid` must be new, so to redo a run use a new uid, or delete the old run
  directory first.
- The `visualize_results.py` viewers take a run directory and find everything else from
  it; `--raw` covers a raw path that differs on the viewing machine. The tracking viewer
  and `render_tracks_video.py` also take a ground truth in place of a run (e.g.
  `<output_dir>/gt/ctc`), finding its raw movie through the same `raw.toml`.

### Segmentation

`seg_method` picks how fragments are made: a threshold method (`"otsu"`, `"li"`,
`"triangle"`, `"mean"`, `"mad"`, `"fixed"`), `"cellpose"` (needs `.[segmentation]`; uses
the GPU when CUDA is available), or `"file"`. Fragments should be **over**-segmented —
the merge tree can join fragments, never split them. `merge_threshold` sets how far the
recorded merge history goes.

**Bringing your own segmentation:** any integer label image can be the fragments. Set
`seg_method = "file"` and `fragments_path` to a zarr array `(t, *spatial)` of the raw
movie's shape (per-frame numbering is fine). Stage 02 then computes the affinities, the
merge history and the segmentation hypotheses from it as usual.

### Tracking costs

The ILP minimizes the total cost of what it selects. Each cost term is
`weight × attribute + constant` per selected node or edge, so a positive cost discourages
selection and a negative one encourages it. A term is left out entirely when both its
weight and its constant are 0.

| Config keys | On | Attribute |
|---|---|---|
| `drift_weight`, `drift_constant` | edge | Distance between the two detections after correcting for optical flow (world units) |
| `area_weight`, `area_constant` | edge | Normalized change in size |
| `intensity_weight`, `intensity_constant` | edge | Change in mean intensity |
| `curvature_weight`, `curvature_constant` | pair of edges | How sharply a track turns |
| `cohesion_weight`, `cohesion_constant` | node | `1 - ` the cost of the merge that made the node (1 for a fragment) |
| `adhesion_weight`, `adhesion_constant` | node | The cost of the next merge above the node (1 at the top of the tree) |
| `division_weight` | division | |
| `appear_constant`, `disappear_constant` | node | Per track start / end |

- Cohesion and adhesion are multiplied by the number of fragments a node is made of, so
  the ILP neither favors nor avoids a merge just because it covers more fragments.
- Only the sum of the three edge constants matters; tune one of them.
- With `verbose = true`, compare each term's cost spread (weight × attribute std) with
  the others': a term much smaller than the dominant one has no effect. Keep the edge
  cost mean negative, or no links get selected.
- When diagnosing: many false positives → raise the node cost (cohesion); many false
  negatives or too-merged cells → lower it; poor linking → edge costs.
- `max_edge_distance` limits which links are candidates at all, and each detection gets
  candidate links to its `max_children` nearest neighbors in the next frame.
  `size_threshold` drops fragments smaller than it. `divisions = false` forbids
  divisions.

### Evaluation

`matcher` is required; it decides which predicted detection counts as which ground-truth
cell:

| Ground truth | `matcher` | Threshold |
|---|---|---|
| CTC, or any GT with full cell masks | `"ctc"` (needs `gt_seg`) | none |
| Point annotations | `"point"` | `point_threshold`: largest match distance, world units |
| Masks, matched by overlap | `"iou"` | `iou_threshold` (default 0.6) |
| Points matched to predicted masks | `"point_to_seg"` | none |

`metrics` is a list of traccuracy metric sets: `"ctc"` (TRA, DET, LNK, AOGM), `"basic"`,
`"track_overlap"` (target effectiveness, track fractions, purity), `"division"`,
`"aogm"`, `"complete_tracks"`, `"cca"`. Set `ctc_seg_dir` to a CTC `SEG` folder to also
get the CTC SEG score.

With **sparse** ground truth (not every cell annotated), every unannotated true cell
counts as a false positive, so precision, F1, purity and AOGM are not meaningful. Use
`track_overlap`'s target effectiveness and track fractions and the recalls instead.

## Development

```bash
pip install -e ".[dev]"
pytest
ruff check tests/
```

`tests/` is a fast in-memory smoke suite. `test_tracking_pipeline.py` builds a synthetic
tracking problem and solves it for real — one solve exercises all four of the custom
motile cost/variable subclasses in `src/mhat/tracking/`, which subclass extension points
that are not public motile API. It is the contract behind the `motile>=0.3,<0.4` pin, so
run it before widening any version range. The 3D flow tests are skipped without
`.[flow3d]`.

CI lints only `tests/`; the rest of the repository still has pre-existing lint findings.

Only `src/mhat` is packaged. Keep stray folders out of `src/` — setuptools auto-discovers
every package there, so a directory dropped in would be built into the wheel.

## License

BSD 3-Clause; see [LICENSE](LICENSE). The optional `opticalflow3d` dependency
(`.[flow3d]`) is a separate package under GPLv3.
