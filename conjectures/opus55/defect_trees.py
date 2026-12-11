#!/usr/bin/env python3
"""'Riemann-hypothesis defect' of trees.
For a tree T let delta(T) = (number of non-real zeros of I(T;x), with multiplicity) / 2   (conjugate pairs).
delta = 0  <=>  I(T;x) is real-rooted ("satisfies RH").  Exact: python-flint/Arb root isolation.
For every tree with n vertices (nauty-gentreeg -p) record delta, the number of leaves l, and summarise
max delta per l, together with the extremal trees.   usage: defect_trees.py NLO NHI OUT.jsonl"""
import sys, json, subprocess
from multiprocessing import Pool
from flint import fmpz_poly

def tree_data(line):
    p = list(map(int, line.split())); n = len(p)
    adj = [[] for _ in range(n)]
    for i in range(1, n):
        adj[i].append(p[i] - 1); adj[p[i] - 1].append(i)
    # independence polynomial by DP (root 0)
    order = []; parent = [-1] * n; seen = [False] * n; seen[0] = True; st = [0]
    while st:
        v = st.pop(); order.append(v)
        for w in adj[v]:
            if not seen[w]: seen[w] = True; parent[w] = v; st.append(w)
    X = fmpz_poly([0, 1]); one = fmpz_poly([1])
    inc = [None] * n; exc = [None] * n
    for v in reversed(order):
        a = X; b = one
        for w in adj[v]:
            if w != parent[v]:
                a = a * exc[w]; b = b * (inc[w] + exc[w])
        inc[v] = a; exc[v] = b
    I = inc[0] + exc[0]
    nonreal = sum(m for r, m in I.complex_roots() if r.imag != 0)
    leaves = sum(1 for a in adj if len(a) == 1)
    branch = sum(1 for a in adj if len(a) >= 3)
    return nonreal // 2, leaves, branch, I.degree(), line.strip()

if __name__ == '__main__':
    lo, hi, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    with Pool(4) as pool, open(out, 'a') as f:
        for n in range(lo, hi + 1):
            lines = [l for l in subprocess.run(['nauty-gentreeg', '-p', str(n), '-q'], capture_output=True, text=True).stdout.split('\n') if l.strip()]
            best = {}          # leaves -> [max delta, count attaining, example]
            hist = {}
            for d, l, b, deg, line in pool.imap_unordered(tree_data, lines, chunksize=256):
                hist[(l, d)] = hist.get((l, d), 0) + 1
                cur = best.get(l)
                if cur is None or d > cur[0]: best[l] = [d, 1, line]
                elif d == cur[0]: cur[1] += 1
            rec = {"n": n, "trees": len(lines),
                   "max_delta_by_leaves": {str(l): v for l, v in sorted(best.items())},
                   "hist_leaves_delta": {f"{l},{d}": c for (l, d), c in sorted(hist.items())}}
            f.write(json.dumps(rec) + "\n"); f.flush()
            summ = ' '.join(f"l={l}:{v[0]}" for l, v in sorted(best.items()))
            print(f"n={n} trees={len(lines)}  max delta by leaves: {summ}", flush=True)
