#!/usr/bin/env python3
"""Caterpillars (spine v1..vk, a_i pendant leaves on v_i) with real-rooted independence polynomial.
Encoding: leaf vector (a_1..a_k), a_1,a_k>=1 if k>=2; k=1 needs a_1>=2. Up to reversal.
Independence polynomial by 2x2 transfer along the spine:  s_i = (poly if v_i in set, poly if v_i not in set) of the prefix.
  v_i in set : x * prod_{prev not in set} ; leaves must be out         -> x * E_{i-1}
  v_i out    : (1+x)^{a_i} * (I_{i-1}+E_{i-1})
  Leaves of v_i: if v_i in set none of its leaves; if out each leaf free.
Exact real-rootedness: squarefree decomposition + Sturm count on each squarefree factor (sympy)."""
import sys, itertools
import sympy as sp
x = sp.symbols('x')

def padd(p, q):
    n = max(len(p), len(q)); return [(p[i] if i < len(p) else 0) + (q[i] if i < len(q) else 0) for i in range(n)]
def pmul(p, q):
    r = [0] * (len(p) + len(q) - 1)
    for i, a in enumerate(p):
        if a:
            for j, b in enumerate(q): r[i + j] += a * b
    return r
def ppow(p, e):
    r = [1]
    for _ in range(e): r = pmul(r, p)
    return r

def cat_poly(a):
    I, E = [0], [1]          # empty prefix: "in" impossible (0 poly), "out" = 1
    for ai in a:
        newI = pmul([0, 1], E)
        newE = pmul(ppow([1, 1], ai), padd(I, E))
        I, E = newI, newE
    return padd(I, E)

def newton_ok(c):
    n = len(c) - 1
    for k in range(1, n):
        if c[k] * c[k] * k * (n - k) < c[k - 1] * c[k + 1] * (k + 1) * (n - k + 1): return False
    return True

def exact_rr(c):
    p = sp.Poly(c[::-1], x)
    _, facs = p.sqf_list()
    for f, m in facs:
        if f.degree() > 0 and f.count_roots() != f.degree(): return False
    return True

def compositions_vectors(n):
    """all leaf vectors (a_1..a_k) with k + sum a = n, valid caterpillar, canonical under reversal."""
    out = []
    for k in range(1, n):
        s = n - k          # total leaves
        # distribute s leaves over k spine vertices
        def rec(i, left, cur):
            if i == k - 1:
                v = cur + [left]
                yield v; return
            for t in range(left + 1):
                yield from rec(i + 1, left - t, cur + [t])
        for v in rec(0, s, []):
            if k == 1:
                if v[0] < 2: continue
            else:
                if v[0] < 1 or v[-1] < 1: continue
            if tuple(v) <= tuple(v[::-1]): out.append(tuple(v))
    return out

if __name__ == '__main__':
    lo, hi = int(sys.argv[1]), int(sys.argv[2])
    for n in range(lo, hi + 1):
        vs = compositions_vectors(n)
        good = []
        for v in vs:
            c = cat_poly(list(v))
            if newton_ok(c) and exact_rr(c): good.append(v)
        print(f"n={n}: caterpillars={len(vs)} real-rooted={len(good)}", flush=True)
        if n <= int(sys.argv[3]) if len(sys.argv) > 3 else 0:
            for v in good: print("   ", v)
