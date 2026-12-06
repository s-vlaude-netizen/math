#!/usr/bin/env python3
"""A066063 (smallest S subset of {0..n} with S+S covering {0..n}) from A001212.

a(n) = 1 + min{k >= 0 : A001212(k) >= n}, with A001212(0) := 0
(2-stamp postage-stamp problem; S must contain 0 and 1 for n >= 1, and S minus {0}
 is then a set of k stamps whose sums of at most two stamps cover 0..n).

Usage: a066063_from_a001212.py [N]    -> prints "n a(n)" for n = 0..N (N <= 212)
"""
import sys
A001212 = [2,4,8,12,16,20,26,32,40,46,54,64,72,80,92,104,116,128,140,152,164,180,196,212]  # k = 1..24
N = int(sys.argv[1]) if len(sys.argv) > 1 else A001212[-1]
assert N <= A001212[-1], "A001212(25) is unknown, so a(n) for n > 212 cannot be derived"
cover = [0] + A001212          # cover[k] = max n coverable with k stamps (k = 0..24)
def a(n):
    k = 0
    while cover[k] < n:
        k += 1
    return 1 + k
for n in range(N + 1):
    print(n, a(n))
