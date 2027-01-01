#!/usr/bin/env python3
"""Misst die unoptimierte Blood-Referenz (blood_orig) separat."""
import sys
import bench_common
from run_bench_all import BENCHMARKS

VERSIONS = ["blood_orig"]

if __name__ == "__main__":
    bench_common.run_suite(VERSIONS, BENCHMARKS, sys.argv[1:], "blood_orig_0030_results.json")
