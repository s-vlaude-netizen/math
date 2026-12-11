#!/usr/bin/env python3
"""Numerical check of the proof ingredients for  S(p,p+1,r)  (two legs of consecutive length):
   I(S(p,p+1,r);x) = F_p(x) * H(x),  H = F_{p+1} F_r + x F_{p-1} F_{r-1}.
   With x = -1/(4cos^2 phi):   H(x) = (2cos phi)^{-(p+r+1)} sin^{-2}(2 phi) * h(phi),
        h(phi) = sin(N phi) sin(2 phi) + (cos(N phi) - cos((r-p+1) phi))/2,   N = p+r+3.
   At phi_k = k pi/N:  (-1)^k h(phi_k) = (1 - (-1)^k cos((r-p+1) k pi/N))/2 >= 0  (weak alternation).
   Checks: (i) identity, (ii) predicted degree of H, (iii) weak alternation signs of H(x_k) (Arb balls), (iv) real-rootedness."""
import sys
from flint import fmpz_poly, arb, ctx
ctx.prec = 200
X = fmpz_poly([0, 1])
F = {-1: fmpz_poly([1]), 0: fmpz_poly([1])}
def getF(m):
    if m not in F:
        F[m] = getF(m - 1) + X * getF(m - 2)
    return F[m]
def deg_pred(p, r):
    N = p + r + 3
    return N // 2 - (1 if (p % 2 == 1 and r % 2 == 0) else 0)
bad = 0; cnt = 0
P, R = int(sys.argv[1]), int(sys.argv[2])
for p in range(1, P + 1):
    for r in range(1, R + 1):
        H = getF(p + 1) * getF(r) + X * getF(p - 1) * getF(r - 1)
        N = p + r + 3
        D = H.degree()
        ok = (D == deg_pred(p, r)) and H[D] > 0
        # (i) identity at a few phi values
        for t in (arb(3) / 17, arb(5) / 13, arb(7) / 11):
            phi = t * arb.pi() / 2
            c = phi.cos(); x = -1 / (4 * c * c)
            lhs = H(x)
            h = (N * phi).sin() * (2 * phi).sin() + ((N * phi).cos() - (((r - p + 1) * phi).cos())) / 2
            rhs = h / ((2 * c) ** (p + r + 1) * (2 * phi).sin() ** 2)
            if not (lhs - rhs).contains(0): ok = False
        # (iii) weak alternation
        K = (N + 1) // 2 - 1
        for k in range(1, K + 1):
            phi = k * arb.pi() / N; c = phi.cos(); x = -1 / (4 * c * c)
            v = H(x) * (-1) ** k
            if v < 0: ok = False        # certainly negative ball
        # (iv) real-rooted (certified)
        if not all(rt.imag == 0 for rt, m in H.complex_roots()): ok = False
        cnt += 1
        if not ok: bad += 1; print("FAIL", p, r)
print(f"checked {cnt} pairs (p<= {P}, r<= {R}); failures: {bad}")
