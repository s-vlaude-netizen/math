#!/usr/bin/env python3
"""Path with ONE pendant leaf: S(1,b,c) = path on b+c+1 vertices plus a leaf at the vertex with b path-vertices on
one side and c on the other (b <= c).  Profile of the RH-defect delta in c.   usage: leaf_law.py BMAX CMAX"""
import sys
from multiprocessing import Pool
sys.path.insert(0, '../probes/spiders')
from spiders import spider_poly
def delta(legs):
    return sum(m for r, m in spider_poly(legs).complex_roots() if r.imag != 0) // 2
def f(b):  # conjectured law
    return (b + 5) // 6 - (1 if b % 6 == 2 else 0)
def work(b):
    ds = {c: delta((1, b, c)) for c in range(b, CMAX + 1)}
    vals = sorted(set(ds.values()))
    exc = {c: d for c, d in ds.items() if d != f(b)}
    return b, vals, exc
if __name__ == '__main__':
    BMAX, CMAX = int(sys.argv[1]), int(sys.argv[2])
    with Pool(4) as pool:
        for b, vals, exc in pool.imap(work, range(1, BMAX + 1)):
            print(f"b={b:2d} f(b)={f(b)}  values of delta over c in [b,{CMAX}]: {vals}   c with delta != f(b): {exc}", flush=True)
