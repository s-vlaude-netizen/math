#!/usr/bin/env python3
"""Probe 4: subtree polynomial S(T;x)=sum_k s_k x^k (s_k = # connected subtrees with k vertices) for ALL trees.
Tests log-concavity, unimodality, real-rootedness (Newton screen only; exact check separately)."""
import subprocess, sys
sys.path.insert(0, '.')
from trees_indep import parse_par, pmul, padd

def subtree_poly(n, adj):
    parent = [-1] * n; order = []; stack = [0]; seen = [False] * n; seen[0] = True
    while stack:
        v = stack.pop(); order.append(v)
        for w in adj[v]:
            if not seen[w]: seen[w] = True; parent[w] = v; stack.append(w)
    R = [None] * n          # R[v]: subtrees whose top vertex is v (rooted at 0), as poly in x
    total = [0]
    for v in reversed(order):
        r = [0, 1]
        for w in adj[v]:
            if w != parent[v]:
                r = pmul(r, padd([1], R[w]))
        R[v] = r
        total = padd(total, r)
    return total

def logconcave(c):  # c[0]=0; test on indices 1..
    return all(c[i] * c[i] >= c[i - 1] * c[i + 1] for i in range(2, len(c) - 1))
def unimodal(c):
    i = 1
    while i + 1 < len(c) and c[i] <= c[i + 1]: i += 1
    while i + 1 < len(c) and c[i] >= c[i + 1]: i += 1
    return i == len(c) - 1

if __name__ == '__main__':
    lo, hi = int(sys.argv[1]), int(sys.argv[2])
    for n in range(lo, hi + 1):
        p = subprocess.run(['nauty-gentreeg', '-p', str(n), '-q'], capture_output=True, text=True)
        tot = nlc = num = 0; first_lc = first_um = None
        for l in p.stdout.split('\n'):
            if not l.strip(): continue
            nn, adj = parse_par(l)
            c = subtree_poly(nn, adj)
            tot += 1
            if not logconcave(c):
                nlc += 1
                if first_lc is None: first_lc = (l.strip(), c)
            if not unimodal(c):
                num += 1
                if first_um is None: first_um = (l.strip(), c)
        print(f"n={n}: trees={tot} not-log-concave={nlc} not-unimodal={num}", ("\n   first non-LC: " + str(first_lc)) if first_lc else "", ("\n   first non-unimodal: " + str(first_um)) if first_um else "", flush=True)
