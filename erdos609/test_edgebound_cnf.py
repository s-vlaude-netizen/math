"""Audit of the CNF of edgebound.py (`build_cnf(n, g, M, ell)`), which the four certificates of `edgebound_cert.py 17 11 34` rest on (step 3a of L4_PROOF.md).
Specification: graphs on the vertices 0..n-1 (one Boolean per pair) such that (1) the vertices 0..ell-1 induce the cycle 0-1-...-(ell-1)-0, (2) there is no odd cycle of length < g (odd girth >= g), (3) there are at least M edges.
The oracle decides this by direct computation (cube_spec.shortest_odd_cycle: BFS in the bipartite double cover; no SAT).  For many graphs the edge variables are fixed as assumptions and the clauses must be satisfiable exactly if the oracle accepts:
  * "cells": around a valid graph (a subgraph of the pullback of a labelling of the vertices by Z_ell that is the identity on the cycle, which has odd girth >= ell >= g by construction, so the seeds do not come from the CNF)
    f pairs are chosen (cycle pairs, edges of the seed, other pairs) and all 2^f ways of setting them are tried;
  * random graphs, and valid graphs with one or two random edits.
Configurations: small analogues (n, g, ell) = (9, 7, 7), (11, 7, 7), (11, 7, 9), (11, 9, 9), (13, 9, 9), (13, 9, 11) with M around the extremal value, and the real size n = 17, g = 11 with ell = 11, 13, 15, 17 and M up to the extremal values 32, 25, 20, 17 (valid graphs exist) and just above (none exist: only rejections are tested).
usage: python test_edgebound_cnf.py [--seed S] [--quick]"""
import argparse, itertools, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cube_spec as sp
import edgebound as eb
from pysat.solvers import Solver

ap = argparse.ArgumentParser()
ap.add_argument("--seed", type=int, default=1); ap.add_argument("--quick", action="store_true")
a = ap.parse_args()
rng = random.Random(a.seed)
failures = 0

CONFIGS = [(9, 7, 7, 10), (11, 7, 7, 14), (11, 7, 9, 13), (11, 9, 9, 14), (13, 9, 9, 17), (13, 9, 11, 16),
           (17, 11, 11, 28), (17, 11, 11, 32), (17, 11, 13, 22), (17, 11, 13, 25), (17, 11, 15, 19), (17, 11, 15, 20), (17, 11, 17, 17), (17, 11, 11, 33), (17, 11, 13, 26)]
if a.quick: CONFIGS = [c for c in CONFIGS if c[0] <= 13 or c[2] in (11, 17)][:8]

def oracle(edges, n, g, ell, M):
    es = set(edges)
    for (u, v) in itertools.combinations(range(ell), 2):
        adj = (v == u + 1) or (u == 0 and v == ell - 1)
        if ((u, v) in es) != adj: return False
    if len(es) < M: return False
    return sp.shortest_odd_cycle(list(es), n) >= g

for (n, g, ell, M) in CONFIGS:
    cl, pid = eb.build_cnf(n, g, M, ell)
    pairs = sorted(pid, key=lambda p: pid[p])
    S = Solver(name="cadical153", bootstrap_with=cl)
    def verdict(E):
        return S.solve(assumptions=[pid[p] if p in E else -pid[p] for p in pairs])
    cyc = set((i, i + 1) for i in range(ell - 1)) | {(0, ell - 1)}
    cycpairs = [p for p in pairs if p[0] < ell and p[1] < ell]
    def pullback(phi): return set((u, v) for (u, v) in pairs if (phi[u] - phi[v]) % ell in (1, ell - 1))
    seeds = []
    tries = 0
    while len(seeds) < 8 and tries < 2000:
        tries += 1
        phi = list(range(ell)) + [rng.choice([0, 1, 2, rng.randrange(ell)]) for _ in range(n - ell)]
        P = pullback(phi)
        rest = [e for e in P if e not in cyc]
        if len(cyc) + len(rest) < M: continue
        keep = rng.randint(max(M - len(cyc), 0), len(rest))
        seeds.append(cyc | set(rng.sample(rest, keep)))
    ncells = 0; nvalid = 0; bad = 0
    f = 4 if a.quick else 6
    for _ in range(10 if a.quick else 40):
        if not seeds: break
        base = rng.choice(seeds)
        free = []
        while len(free) < f:
            r = rng.random()
            e = rng.choice(cycpairs) if r < 0.2 else rng.choice(sorted(base)) if r < 0.5 else rng.choice(pairs)
            if e not in free: free.append(e)
        for bits in itertools.product([False, True], repeat=f):
            E = set(base)
            for e, b in zip(free, bits):
                if b: E.add(e)
                else: E.discard(e)
            o = oracle(E, n, g, ell, M); r = verdict(E)
            ncells += 1; nvalid += o
            if o != r:
                bad += 1
                if bad <= 3: print(f"    MISMATCH (cell): oracle {o}, clauses {r}, {len(E)} edges")
    nrand = 0; nvalid_r = 0; bad_r = 0
    for it in range(60 if a.quick else 300):
        if it % 3 == 0:
            p = rng.choice([0.05, 0.1, 0.2])
            E = set(e for e in pairs if not (e[0] < ell and e[1] < ell) and rng.random() < p) | cyc
        elif it % 3 == 1 and seeds:
            E = set(rng.choice(seeds))
            for _ in range(rng.choice([1, 2])): E ^= {rng.choice(pairs)}
        else:
            phi = list(range(ell)) + [rng.choice([0, 1, rng.randrange(ell)]) for _ in range(n - ell)]
            E = set(e for e in pullback(phi) if rng.random() < 0.95) | set(rng.sample(pairs, rng.choice([0, 1])))
        o = oracle(E, n, g, ell, M); r = verdict(E)
        nrand += 1; nvalid_r += o
        if o != r:
            bad_r += 1
            if bad_r <= 3: print(f"    MISMATCH (random): oracle {o}, clauses {r}, {len(E)} edges")
    S.delete()
    failures += bad + bad_r
    print(f"  (n, g, ell, M) = {(n, g, ell, M)}: {len(cl)} clauses; cells {ncells} graphs ({nvalid} valid), random {nrand} graphs ({nvalid_r} valid); mismatches {bad + bad_r}", flush=True)
print("ALL CONSISTENT" if failures == 0 else f"{failures} PROBLEMS")
sys.exit(0 if failures == 0 else 1)
