#!/usr/bin/env python3
"""Probe 1: greedy sets avoiding solutions of  a*x + b*y = c*z.

G is built by scanning m = start, start+1, ... and admitting m iff no (x,y,z) in (G+{m})^3
that uses m solves the equation non-trivially.  Two notions of 'non-trivial':
  mode 'ne'  : x,y,z not all equal      (the natural one when a+b=c: x=y=z always solves it)
  mode 'dist': x,y,z pairwise distinct
Straightforward O(|G|^2) per candidate reference implementation (slow, but obviously right);
used to validate faster code later.
"""
import sys, itertools

def greedy(a, b, c, N, start=0, mode='ne'):
    G = []
    S = set()
    for m in range(start, N):
        ok = True
        cand = G + [m]
        cs = S | {m}
        for x in cand:
            for y in cand:
                if m not in (x, y) and False:
                    pass
                num = a * x + b * y
                if num % c:
                    continue
                z = num // c
                if z not in cs:
                    continue
                if m not in (x, y, z):
                    continue          # solution does not involve the new element
                if mode == 'ne' and x == y == z:
                    continue
                if mode == 'dist' and (x == y or y == z or x == z):
                    continue
                ok = False
                break
            if not ok:
                break
        if ok:
            G.append(m); S.add(m)
    return G

def digits(n, B):
    d = []
    while n:
        d.append(n % B); n //= B
    return d[::-1] or [0]

if __name__ == '__main__':
    a, b, c, N = map(int, sys.argv[1:5])
    start = int(sys.argv[5]) if len(sys.argv) > 5 else 0
    mode = sys.argv[6] if len(sys.argv) > 6 else 'ne'
    G = greedy(a, b, c, N, start, mode)
    print(len(G), G[:60])
