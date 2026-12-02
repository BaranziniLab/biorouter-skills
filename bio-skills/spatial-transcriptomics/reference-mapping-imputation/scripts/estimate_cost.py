#!/usr/bin/env python3
"""Estimate memory and disk for a reference-to-spatial mapping before it runs.

Written for Biorouter. Made by the Baranzini Lab (Wanjun Gu, UCSF). Apache-2.0. Standard library only, no network, writes nothing.

Give the shapes: --reference-cells, --spatial-units (cells or spots in the spatial data),
--reference-genes, --mapped-genes (genes to project; keep this to the genes you need),
--folds (cross-validation trainings, 0 for none), --bytes 4 (float32). It prints dense sizes:
  cells mode matrix       reference cells x spatial units
  projection              spatial units x mapped genes (dense, as the usual mappers build it)
  projection on disk      the same, uncompressed; compress and project only what you need
  cross-validation        number of full trainings
and exits 1 when any size is above --ask-above-gb, meaning: say the numbers to the person and
ask before running. Exit 0 otherwise, 2 for a usage error.
"""
import argparse
import sys


def gb(n):
    return n / 1024 ** 3


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--reference-cells", type=int, required=True)
    ap.add_argument("--spatial-units", type=int, required=True)
    ap.add_argument("--reference-genes", type=int, required=True)
    ap.add_argument("--mapped-genes", type=int)
    ap.add_argument("--folds", type=int, default=0)
    ap.add_argument("--bytes", type=int, default=4)
    ap.add_argument("--ask-above-gb", type=float, default=8.0)
    a = ap.parse_args(argv)
    if min(a.reference_cells, a.spatial_units, a.reference_genes, a.bytes) <= 0 or a.folds < 0:
        print("sizes must be positive", file=sys.stderr)
        return 2
    mg = a.mapped_genes or a.reference_genes
    sizes = {
        "cells_mode_matrix_gb": gb(a.reference_cells * a.spatial_units * a.bytes),
        "projection_in_memory_gb": gb(a.spatial_units * mg * a.bytes),
        "projection_on_disk_uncompressed_gb": gb(a.spatial_units * mg * a.bytes),
    }
    for k, v in sizes.items():
        print(f"{k}: {v:.2f}")
    print(f"cross_validation_trainings: {a.folds}")
    big = [k for k, v in sizes.items() if v > a.ask_above_gb]
    if big:
        print(f"ASK THE PERSON FIRST: {', '.join(big)} above {a.ask_above_gb} GB")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
