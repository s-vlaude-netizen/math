#!/usr/bin/env python3
"""brute.py X : number of Loeschian numbers m with 1 <= m <= X, by direct enumeration of x^2 + x y + y^2 (x >= y >= 0)."""
import sys
X = int(sys.argv[1])
mark = bytearray(X + 1)
x = 1
while x * x <= X:
    for y in range(0, x + 1):
        v = x * x + x * y + y * y
        if v > X: break
        mark[v] = 1
    x += 1
print(sum(mark[1:]))
