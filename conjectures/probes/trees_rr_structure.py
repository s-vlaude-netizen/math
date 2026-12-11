#!/usr/bin/env python3
"""Which trees have a real-rooted independence polynomial?  Exact test (sympy real_roots with multiplicity)
on the candidates that survive Newton's inequalities, then describe their structure."""
import subprocess, sys
from collections import Counter
sys.path.insert(0, '.')
from trees_indep import parse_par, indep_poly
import sympy as sp
x = sp.symbols('x')

def newton_ok(c):
    n = len(c) - 1
    for k in range(1, n):
        # a_k^2 >= a_{k-1} a_{k+1} (1+1/k)(1+1/(n-k))   (necessary for real-rootedness, positive coeffs)
        if c[k] * c[k] * k * (n - k) < c[k - 1] * c[k + 1] * (k + 1) * (n - k + 1):
            return False
    return True

def exact_real_rooted(c):
    p = sp.Poly(c[::-1], x)
    return len(sp.real_roots(p)) == p.degree()

def describe(n, adj):
    deg = sorted((len(a) for a in adj), reverse=True)
    leaves = sum(1 for a in adj if len(a) == 1)
    # diameter via double BFS
    def bfs(s):
        d = {s: 0}; q = [s]
        for v in q:
            for w in adj[v]:
                if w not in d: d[w] = d[v] + 1; q.append(w)
        far = max(d, key=d.get); return far, d[far]
    a, _ = bfs(0); b, diam = bfs(a)
    # caterpillar: removing leaves leaves a path
    inner = [v for v in range(n) if len(adj[v]) > 1]
    cat = all(sum(1 for w in adj[v] if len(adj[w]) > 1) <= 2 for v in inner)
    return deg[0], leaves, diam, cat, tuple(deg)

if __name__ == '__main__':
    lo, hi = int(sys.argv[1]), int(sys.argv[2])
    for n in range(lo, hi + 1):
        p = subprocess.run(['nauty-gentreeg', '-p', str(n), '-q'], capture_output=True, text=True)
        rows = []
        for l in p.stdout.split('\n'):
            if not l.strip(): continue
            nn, adj = parse_par(l)
            c = indep_poly(nn, adj)
            if newton_ok(c) and exact_real_rooted(c):
                rows.append((describe(nn, adj), l.strip()))
        maxdeg = Counter(r[0][0] for r in rows)
        cat = Counter(r[0][3] for r in rows)
        print(f"n={n}: real-rooted trees={len(rows)}  by max degree={dict(sorted(maxdeg.items()))}  caterpillar? {dict(cat)}", flush=True)
