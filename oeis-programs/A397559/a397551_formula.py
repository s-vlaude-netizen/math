#!/usr/bin/env python3
"""A397551(n) from the DFS-found balanced supports FOUND(n) of A397559 (primrel256b -v):
   a(n) = sum_{S in FOUND(n)} 2^f(S),  f(S) = (m+1) - |S|,  provided (i) no two supports in FOUND(n) are disjoint (injectivity) and (ii) the families
   F_S = { sum_{i in X} C(n,i) + (1/2) sum_{i in S} C(n,i) : X subset of complement(S) } are pairwise disjoint (checked here exactly by a DFS on the relation
   sum e_i C(n,i) = 0 with e_i = +-1 on S xor S', 0 on S and S', 0/+-2 elsewhere).
usage: python3 -I a397551_formula.py n [n ...]      prints the value and the status of the checks."""
import sys, subprocess, re
from math import comb

def found(n):
    out = subprocess.run(['./primrel256b', str(n), '2', '-v'], capture_output=True, text=True).stdout
    sups = []
    for line in out.split('\n'):
        m = re.match(r'\s+FOUND:([\d ]+)\(size', line)
        if m: sups.append(frozenset(int(x) for x in m.group(1).split()))
    return sups

def overlap(n, S, T):
    """True iff F_S and F_T intersect (exists e as described with sum e_i b_i = 0)"""
    m = (n - 1) // 2
    b = [comb(n, i) for i in range(m + 1)]
    sym = S ^ T
    both = S & T
    maxabs = [0 if i in both else (1 if i in sym else 2) for i in range(m + 1)]
    r = []; s = 0
    for i in range(m + 1):
        s += maxabs[i] * b[i]; r.append(s)
    sys.setrecursionlimit(10000)
    nodes = 0
    def rec(k, d):
        nonlocal nodes
        nodes += 1
        if k < 0: return d == 0
        if abs(d) > r[k]: return False
        if i_in_both(k): return rec(k - 1, d)
        if k in sym: return rec(k - 1, d + b[k]) or rec(k - 1, d - b[k])
        return rec(k - 1, d) or rec(k - 1, d + 2 * b[k]) or rec(k - 1, d - 2 * b[k])
    def i_in_both(k): return k in both
    res = rec(m, 0)
    return res, nodes

def value(n):
    m = (n - 1) // 2
    F = found(n)
    if not F:
        return 0, 'no balanced support: a(n) = 0 (exact)'
    status = []
    ok = True
    for S in F:
        for T in F:
            if S is not T and not (S & T):
                ok = False; status.append('disjoint supports present (injectivity not guaranteed)')
    for i in range(len(F)):
        for j in range(i + 1, len(F)):
            res, nodes = overlap(n, F[i], F[j])
            if res:
                ok = False; status.append('families %d,%d overlap' % (i, j))
    v = sum(2 ** (m + 1 - len(S)) for S in F)
    return v, ('exact (single support)' if len(F) == 1 and ok else ('exact (%d supports, families disjoint & injective)' % len(F) if ok else 'NOT GUARANTEED: ' + '; '.join(status)))

if __name__ == '__main__':
    for a in sys.argv[1:]:
        n = int(a)
        v, st = value(n)
        print('n=%d a(n)=%d   [%s]' % (n, v, st), flush=True)
