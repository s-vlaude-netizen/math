#!/usr/bin/env python3
"""Probe 2: independence polynomials of ALL trees on n vertices (nauty gentreeg).
Reports, per n: number of trees, how many have real-rooted / log-concave / unimodal independence polynomial,
and the first counterexamples to each."""
import subprocess, sys
import numpy as np

def parse_par(line):
    """nauty-gentreeg -p: parent array p_1..p_n (1-based labels, p_1 = 0 for the root)."""
    p = list(map(int, line.split()))
    n = len(p)
    adj = [[] for _ in range(n)]
    for i in range(1, n):
        adj[i].append(p[i] - 1); adj[p[i] - 1].append(i)
    return n, adj

def pmul(p, q):
    r = [0] * (len(p) + len(q) - 1)
    for i, a in enumerate(p):
        if a:
            for j, b in enumerate(q):
                r[i + j] += a * b
    return r

def padd(p, q):
    n = max(len(p), len(q))
    return [(p[i] if i < len(p) else 0) + (q[i] if i < len(q) else 0) for i in range(n)]

def indep_poly(n, adj):
    # root at 0, iterative post-order; returns coefficient list of I(T;x)
    parent = [-1] * n; order = []; stack = [0]; seen = [False] * n; seen[0] = True
    while stack:
        v = stack.pop(); order.append(v)
        for w in adj[v]:
            if not seen[w]:
                seen[w] = True; parent[w] = v; stack.append(w)
    inc = [None] * n; exc = [None] * n   # polys: v in set / v not in set (subtree)
    for v in reversed(order):
        a = [0, 1]; b = [1]
        for w in adj[v]:
            if w != parent[v]:
                a = pmul(a, exc[w])
                b = pmul(b, padd(inc[w], exc[w]))
        inc[v] = a; exc[v] = b
    return padd(inc[0], exc[0])

def real_rooted(coeffs):
    # numerical test with tolerance; flagged borderline cases get re-checked separately
    r = np.roots(coeffs[::-1])
    return float(np.max(np.abs(r.imag / np.maximum(np.abs(r), 1e-12)))) < 1e-7, r

def logconcave(c):
    return all(c[i] * c[i] >= c[i - 1] * c[i + 1] for i in range(1, len(c) - 1))

def unimodal(c):
    i = 0
    while i + 1 < len(c) and c[i] <= c[i + 1]: i += 1
    while i + 1 < len(c) and c[i] >= c[i + 1]: i += 1
    return i == len(c) - 1

if __name__ == '__main__':
    lo, hi = int(sys.argv[1]), int(sys.argv[2])
    for n in range(lo, hi + 1):
        p = subprocess.run(['nauty-gentreeg', '-p', str(n), '-q'], capture_output=True, text=True)
        trees = [l for l in p.stdout.split('\n') if l.strip()]
        tot = len(trees); rr = lc = um = 0; ex_rr = []; ex_lc = None; ex_um = None
        for l in trees:
            nn, adj = parse_par(l)
            c = indep_poly(nn, adj)
            ok, _ = real_rooted(c)
            rr += ok
            if ok and len(ex_rr) < 6: ex_rr.append((l.strip(), sorted(len(a) for a in adj)[-3:]))
            if logconcave(c): lc += 1
            elif ex_lc is None: ex_lc = (l.strip(), c)
            if unimodal(c): um += 1
            elif ex_um is None: ex_um = (l.strip(), c)
        print(f"n={n}: trees={tot} real-rooted={rr} log-concave={lc} unimodal={um}", flush=True)
        if rr > 1: print("   real-rooted (g6, top3 degrees):", ex_rr)
        if ex_lc: print("   first non-log-concave:", ex_lc)
        if ex_um: print("   first non-unimodal:", ex_um)
