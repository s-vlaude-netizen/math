#!/usr/bin/env python3
"""Look for 'magic' sampling grids  phi_k = k*pi/N'  (N' = r + c) on which 4g(phi_k) alternates weakly in sign,
which is the mechanism behind the proof of Theorem 1 (there c = p+3).  For each (p,q) and offset c, report
the set of r in 1..RMAX for which the weak alternation (-1)^k * sgn * 4g(phi_k) >= 0 holds for k=1..ceil(N'/2)-1
for a fixed global sign.   usage: magic_points.py RMAX

CAVEAT / status: INCONCLUSIVE experiment. It tests the full function g, which for q = p+1 still contains the
factor sin((p+2)phi) (= F_p) that spoils the alternation, so even the proven consecutive case (offset c = p+3,
after dividing out F_p) is NOT detected here. A meaningful version must divide out common factors first.
Kept only as a record; no conclusion about the sporadic pairs (2,4), (2,7), (4,8) can be drawn from it."""
import sys, cmath, math
import numpy as np
RMAX = int(sys.argv[1]) if len(sys.argv) > 1 else 60
def g4(p, q, r, phi):
    s, d = p + q, q - p
    W = np.exp(1j * (s + 4) * phi) * (1 - 2j * np.sin(2 * phi)) + np.exp(-1j * s * phi) - 2 * np.cos(d * phi)
    return (np.exp(1j * r * phi) * W).imag
def weak_alt(p, q, r, Np, tol=1e-9):
    K = (Np + 1) // 2 - 1
    if K < 1: return False
    k = np.arange(1, K + 1); phi = k * math.pi / Np
    v = g4(p, q, r, phi) * (-1.0) ** k
    return bool(np.all(v >= -tol) or np.all(v <= tol))
for (p, q) in [(1, 2), (2, 3), (3, 4), (5, 6), (2, 4), (2, 7), (4, 8), (1, 3), (3, 5), (2, 5)]:
    out = []
    for c in range(-8, 20):
        ok = [r for r in range(1, RMAX + 1) if weak_alt(p, q, r, r + c)]
        if len(ok) >= 0.9 * RMAX: out.append((c, len(ok)))
    print(f"(p,q)=({p},{q}): offsets c with weak alternation for >=90% of r<={RMAX}:", out)
