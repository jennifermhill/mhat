"""Temporally subsample a GT (correct_tracks.zarr + correct_seg.zarr) to every K-th
frame.

Keeps frames OFFSET, OFFSET + K, ...; links follow each track across the skipped
frames, and a track break inside a skipped span stays a break (see
``mhat.evaluation.gt_subsample``). The raw movie must be subsampled the same way
before descriptors are computed on the pair.

Example (20 s from the 10 s NC281-high-resT train GT):
  python scripts/05_evaluation/subsample_gt.py \
      experiments/NC281-high-resT/00_train_t10/gt/manual <out_gt_dir> --stride 2
"""

import argparse
from pathlib import Path

from mhat.evaluation.gt_subsample import subsample_gt


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("gt_dir", type=Path)
    parser.add_argument("out_gt_dir", type=Path)
    parser.add_argument("--stride", type=int, required=True)
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    info = subsample_gt(
        args.gt_dir, args.out_gt_dir, args.stride, args.offset, args.overwrite
    )
    print(
        f"{len(info['frames'])} frames kept; "
        f"nodes {info['source_nodes']} -> {info['nodes']}, "
        f"edges {info['source_edges']} -> {info['edges']}; in {args.out_gt_dir}"
    )


if __name__ == "__main__":
    main()
