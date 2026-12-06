#!/usr/bin/env python3
"""Independent re-implementation of the A397559 search in Python (exact big integers), for spot checks: python3 -I primrel_py.py n [n ...]
Same idea as primrel.c (DFS from the top index, first chosen index in A, prune |d| > r[k], record when d == 0) but written separately;
minimal supports are filtered with set inclusion."""
import sys
from math import comb
sys.setrecursionlimit(10000)
def count(n):
    m = (n - 1) // 2
    b = [comb(n, i) for i in range(m + 1)]
    r = []
    s = 0
    for x in b:
        s += x; r.append(s)
    found = []
    nodes = 0
    def rec(k, d, chosen):
        nonlocal nodes
        nodes += 1
        if chosen and d == 0:
            found.append(frozenset(chosen)); return
        if k < 0 or abs(d) > r[k]:
            return
        rec(k - 1, d, chosen)
        chosen.append(k)
        if not chosen[:-1]:
            rec(k - 1, b[k], chosen)
        else:
            rec(k - 1, d + b[k], chosen); rec(k - 1, d - b[k], chosen)
        chosen.pop()
    rec(m, 0, [])
    S = set(found)
    mins = [s for s in S if not any(t < s for t in S)]
    return len(mins), nodes, sorted(sorted(s) for s in mins)
if __name__ == '__main__':
    for a in sys.argv[1:]:
        n = int(a)
        c, nodes, mins = count(n)
        print('n=%d count=%d nodes=%d %s' % (n, c, nodes, mins), flush=True)
