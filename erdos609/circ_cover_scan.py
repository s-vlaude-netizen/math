"""Scan of the interval-dilate circulant colourings (circ_cover_sat.py) over N for fixed k and j (README.md, item 16).

For every N with 2^k + 1 <= N <= floor(((2j+1)/j)^k) (the upper end is the volume bound N (j/(2j+1))^k <= 1: N points of the torus with pairwise sup-distance > j/(2j+1) give disjoint cubes of that side)
and N not divisible by 3 or 5 (an element of order 3 or 5 is never in the open middle interval, so some difference class is uncovered; for j = 3, odd girth 9), decide by SAT whether k multipliers a
exist such that every nonzero d of Z_N has a d in I = (jN/(2j+1), (j+1)N/(2j+1)).  A solution gives a circulant k-colouring of K_N, N >= 2^k+1, in which every colour class has odd girth >= 2j+3,
hence a k-colouring of K_{2^k+1} with L(k) >= 2j+3 (the check below re-computes the odd girth of every class on the first 2^k+1 vertices by BFS).
UNSAT for all N says only that no such circulant (cyclic lattice with the whole group Z_N covered) exists; other colourings and subsets of a lattice are not excluded.
usage: python circ_cover_scan.py k j [--timeout SEC] [--nmin N] [--nmax N] [--solver NAME] [--primes]"""
import sys, time, threading, argparse
from collections import deque
import numpy as np
from pysat.solvers import Solver
from pysat.card import CardEnc, EncType

ap = argparse.ArgumentParser()
ap.add_argument("k", type=int); ap.add_argument("j", type=int)
ap.add_argument("--timeout", type=float, default=60); ap.add_argument("--nmin", type=int, default=None); ap.add_argument("--nmax", type=int, default=None)
ap.add_argument("--solver", default="cadical153")
ap.add_argument("--primes", action="store_true", help="only prime N, and fix the multiplier 1 (valid for prime N: scaling all multipliers by a unit permutes the solutions)")
a = ap.parse_args()
k, j = a.k, a.j
lo = a.nmin if a.nmin is not None else 2 ** k + 1
hi = a.nmax if a.nmax is not None else int(((2 * j + 1) / j) ** k)

def odd_girth_of_class(N, S, n):
    """odd girth of the Cayley graph on the vertices 0..n-1 of Z_N with connection set S (symmetric); BFS from every root, an edge inside a layer d gives an odd closed walk of length 2d+1"""
    best = 10 ** 9
    adj = [[y for y in range(n) if (y - x) % N in S] for x in range(n)]
    for r in range(n):
        dist = {r: 0}; q = deque([r])
        while q:
            u = q.popleft()
            for v in adj[u]:
                if v not in dist: dist[v] = dist[u] + 1; q.append(v)
                elif dist[v] == dist[u]: best = min(best, 2 * dist[u] + 1)
    return best

def verify(N, mult):
    n = 2 ** k + 1
    t = np.arange(N); I = (t * (2 * j + 1) > j * N) & (t * (2 * j + 1) < (j + 1) * N)
    classes = {m: {d for d in range(1, N) if I[(m * d) % N]} for m in mult}
    cover = all(any(d in classes[m] for m in mult) for d in range(1, N))
    og = []
    for m in mult:
        S = classes[m]
        og.append(odd_girth_of_class(N, S, n))
    return cover, og

print(f"k = {k}, odd girth >= {2*j+3}, N from {lo} to {hi}, timeout {a.timeout} s per N", flush=True)
tally = {"SAT": 0, "UNSAT": 0, "TIMEOUT": 0, "skipped": 0}
for N in range(lo, hi + 1):
    if N % 3 == 0 or N % 5 == 0 or (a.primes and any(N % q == 0 for q in range(2, int(N ** 0.5) + 1))):
        tally["skipped"] += 1; continue
    t = np.arange(N, dtype=np.int64)
    I = (t * (2 * j + 1) > j * N) & (t * (2 * j + 1) < (j + 1) * N)
    H = (N - 1) // 2
    d = np.arange(1, H + 1, dtype=np.int64)
    cov = {}
    for m in range(1, H + 1):
        row = I[(m * d) % N]
        if row.any(): cov[m] = row
    var = {m: i + 1 for i, m in enumerate(cov)}
    cl = []
    trivial = False
    for di in range(H):
        c = [var[m] for m in cov if cov[m][di]]
        if not c: trivial = True; break
        cl.append(c)
    if trivial:
        print(f"N = {N}: a difference class that no multiplier covers: UNSAT", flush=True); tally["UNSAT"] += 1; continue
    if a.primes: cl.append([var[1]])
    enc = CardEnc.atmost(lits=list(var.values()), bound=k, top_id=len(var), encoding=EncType.seqcounter)
    cl.extend(enc.clauses)
    t0 = time.time()
    s = Solver(name=a.solver, bootstrap_with=cl)
    timer = threading.Timer(a.timeout, lambda: s.interrupt()); timer.start()
    res = s.solve_limited(expect_interrupt=True)
    timer.cancel()
    el = time.time() - t0
    if res is None:
        print(f"N = {N}: TIMEOUT ({el:.0f} s)", flush=True); tally["TIMEOUT"] += 1
    elif res is False:
        print(f"N = {N}: UNSAT ({el:.1f} s)", flush=True); tally["UNSAT"] += 1
    else:
        mset = set(x for x in s.get_model() if x > 0)
        mult = sorted(m for m in var if var[m] in mset)
        cover, og = verify(N, mult)
        print(f"N = {N}: SAT ({el:.1f} s) multipliers {mult}; every d covered: {cover}; odd girth of the classes on the first {2**k+1} vertices: {og}", flush=True)
        tally["SAT"] += 1
    s.delete()
print("tally:", tally, flush=True)
