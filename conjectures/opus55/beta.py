#!/usr/bin/env python3
"""Crossing count beta(a,b) for the 3-leg spider S(a,b,c) (exact integer arithmetic, no floating point).
Zeros of F_m = I(P_m;x):  x = -1/(4cos^2 phi), phi = j*pi/(m+2), j = 1..floor((m+1)/2).
On (0, pi/2) the sign of F_k(x(phi)) is the sign of sin((k+2) phi).
  bad zero of F_a :  sign( F_{b-1} F_b ) < 0 there   (R_b = F_{b-1}/F_b < 0)
  bad zero of F_b :  sign( F_{a-1} F_a ) < 0 there
  common zero of F_a and F_b : counted once
beta(a,b) = #bad zeros of F_a + #bad zeros of F_b + #common zeros."""
from fractions import Fraction as Fr

def sgn_sin_pi(t):            # sign of sin(pi t), t rational
    u = t % 2
    return 0 if u == 0 or u == 1 else (1 if u < 1 else -1)

def zeros(m):                  # angles / pi
    return [Fr(j, m + 2) for j in range(1, (m + 1) // 2 + 1)]

def beta(a, b):
    za, zb = set(zeros(a)), set(zeros(b))
    common = za & zb
    bad = 0
    for t in za - common:
        if sgn_sin_pi((b + 1) * t) * sgn_sin_pi((b + 2) * t) < 0: bad += 1
    for t in zb - common:
        if sgn_sin_pi((a + 1) * t) * sgn_sin_pi((a + 2) * t) < 0: bad += 1
    return bad + len(common)

if __name__ == '__main__':
    print("beta table, rows a, columns b=a..24")
    for a in range(1, 13):
        print(f"a={a:2d}: " + ' '.join(str(beta(a, b)) for b in range(a, 25)))
    print("pairs p<=q<=100 with beta = 0:", [(p, q) for p in range(1, 101) for q in range(p, 101) if beta(p, q) == 0 and q != p + 1])
