#!/usr/bin/env python3
"""Summarise multileg.py output files: number of fixed tuples and spiders, violations of (U) delta <= beta and (M) the min-over-free-legs
form, and tuples whose max over d differs from beta (sharpness).   usage: summarize_multileg.py data/multileg_*.jsonl"""
import json, sys
for fn in sys.argv[1:]:
    R = [json.loads(l) for l in open(fn)]
    npoly = sum(r["dmax"] for r in R)
    U = [(tuple(r["L"]), r["beta"], r["max_delta"], r["viol_U"][:6]) for r in R if r["viol_U"]]
    M = [(tuple(r["L"]), r["viol_M"][:6]) for r in R if r["viol_M"]]
    S = [(tuple(r["L"]), r["beta"], r["max_delta"]) for r in R if r["max_delta"] != r["beta"]]
    print(fn.split('/')[-1], "tuples", len(R), "polys", npoly, "| U viol", len(U), "| M viol", len(M), "| sharp mismatch", len(S))
    for name, lst in (("U", U), ("M", M), ("S", S)):
        for x in sorted(lst)[:12]: print("   ", name, x)
