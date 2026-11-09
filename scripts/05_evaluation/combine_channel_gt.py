"""Combine the green and red channel GTs of a two-color movie into the merged GT.

Writes ``correct_tracks.zarr`` + ``correct_seg.zarr`` + ``combine_summary.json`` to
OUT_GT_DIR, and ``collisions/`` with every contested-voxel collision (both nodes,
their primary edges and neighbors, the unresolved masks of both channels) for manual
curation. No node is ever dropped. See ``mhat.evaluation.gt_combine`` for the rules.

Example (NC281-high-resT train):
  python scripts/05_evaluation/combine_channel_gt.py \
      experiments/NC281-high-resT/00_train_t10_green/gt/manual \
      experiments/NC281-high-resT/00_train_t10_red/gt/manual \
      data/NC281-high-resT/00_train_t10_green.zarr \
      data/NC281-high-resT/00_train_t10_red.zarr \
      data/NC281-high-resT/00_train_t10.zarr \
      experiments/NC281-high-resT/00_train_t10/gt/manual
"""

import argparse
from pathlib import Path

from mhat.evaluation.gt_combine import combine_channel_gt


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("green_gt_dir", type=Path)
    parser.add_argument("red_gt_dir", type=Path)
    parser.add_argument("green_raw", type=Path)
    parser.add_argument("red_raw", type=Path)
    parser.add_argument("merged_raw", type=Path)
    parser.add_argument("out_gt_dir", type=Path)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    summary = combine_channel_gt(
        args.green_gt_dir,
        args.red_gt_dir,
        args.green_raw,
        args.red_raw,
        args.merged_raw,
        args.out_gt_dir,
        overwrite=args.overwrite,
        echo=lambda s: print(s, flush=True),
    )
    s = summary
    print(f"nodes {s['nodes_in']} -> {s['nodes_out']}, edges {s['edges_out']}")
    print(
        f"{len(s['pairs'])} contested pairs ({s['contested_voxels']} voxels), "
        f"{len(s['nodes_without_mask'])} nodes left without a mask, "
        f"{s['review_pairs']} pairs to review"
    )
    print(
        f"{s['collision_nodes']} collision + {s['context_nodes']} context nodes "
        f"in {args.out_gt_dir / 'collisions'}"
    )


if __name__ == "__main__":
    main()
