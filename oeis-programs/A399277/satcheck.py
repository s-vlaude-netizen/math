#!/usr/bin/env python3
# Independent check of "unrealizable" verdicts: for a step-count vector m[1..n-1] (sum n-1) decide with a SAT solver whether there is a
# permutation p of Z_n with p(0) = 0 whose n-1 consecutive differences (mod n) have exactly m[d] copies of d.
# usage: satcheck.py n file   (file: one vector per line, n-1 integers)   prints the number of instances found SAT / UNSAT
import sys, time
from pysat.solvers import Cadical153
from pysat.card import CardEnc, EncType
from pysat.formula import IDPool

def build(n, m):
    pool = IDPool()
    X = lambda p, v: pool.id(('x', p, v))
    Y = lambda p, d: pool.id(('y', p, d))
    cl = []
    for p in range(n):
        cl.append([X(p, v) for v in range(n)])
        for v in range(n):
            for w in range(v + 1, n):
                cl.append([-X(p, v), -X(p, w)])
    for v in range(n):
        cl.append([X(p, v) for p in range(n)])
        for p in range(n):
            for q in range(p + 1, n):
                cl.append([-X(p, v), -X(q, v)])
    cl.append([X(0, 0)])
    for p in range(n - 1):
        for v in range(n):
            for w in range(n):
                if v != w:
                    cl.append([-X(p, v), -X(p + 1, w), Y(p, (w - v) % n)])
    for d in range(1, n):
        lits = [Y(p, d) for p in range(n - 1)]
        enc = CardEnc.equals(lits=lits, bound=m[d - 1], vpool=pool, encoding=EncType.seqcounter)
        cl.extend(enc.clauses)
    return cl

def solve(n, m):
    cl = build(n, m)
    s = Cadical153(bootstrap_with=cl)
    r = s.solve()
    model = s.get_model() if r else None
    s.delete()
    return r

if __name__ == "__main__":
    n = int(sys.argv[1])
    sat = unsat = 0
    t0 = time.time()
    for line in open(sys.argv[2]):
        m = list(map(int, line.split()))
        if len(m) != n - 1: continue
        r = solve(n, m)
        if r: sat += 1; print("SAT (disagreement!)", m, flush=True)
        else: unsat += 1
    print(f"n={n}: {unsat} UNSAT, {sat} SAT, {time.time()-t0:.1f}s")
