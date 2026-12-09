#!/usr/bin/env python3
"""A402144: number of finite sequences of length n that cover an initial interval {1..m} of positive integers but do not have 1-based restricted growth.
a(n) = A000670(n) - A000110(n) (Fubini minus Bell: every 1-based restricted growth sequence covers an initial interval, and the normal sequences are counted by A000670).
usage: python3 fubini_minus_bell.py N [brute]   (brute: compare with direct enumeration of all sequences for n <= 8)"""
import sys
from itertools import product
from math import comb

def fubini(N):          # A000670: ordered set partitions, F(n) = sum_{k=1..n} C(n,k) F(n-k), F(0) = 1
    F = [1]
    for n in range(1, N + 1):
        F.append(sum(comb(n, k) * F[n - k] for k in range(1, n + 1)))
    return F

def bell(N):            # A000110 via the Bell triangle
    B = [1]; row = [1]
    for n in range(1, N + 1):
        new = [row[-1]]
        for x in row: new.append(new[-1] + x)
        row = new; B.append(row[0])
    return B

def brute(n):
    cnt = 0
    for s in product(range(1, n + 1), repeat=n):
        m = max(s)
        if set(s) != set(range(1, m + 1)): continue          # must cover an initial interval
        mx = 0; rg = s[0] == 1
        for v in s:
            if v > mx + 1: rg = False; break
            mx = max(mx, v)
        if not rg: cnt += 1
    return cnt

if __name__ == '__main__':
    N = int(sys.argv[1]); F = fubini(N); B = bell(N)
    a = [F[n] - B[n] for n in range(1, N + 1)]
    print(','.join(map(str, a)))
    if len(sys.argv) > 2:
        b = [brute(n) for n in range(1, 9)]
        print('brute n=1..8:', b, '->', 'equal' if b == a[:8] else 'DIFFER')
