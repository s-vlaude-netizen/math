#!/usr/bin/env python3
"""For every non-identity class of S_n: covering number cn (smallest m with C^m = whole parity coset it must lie in,
taking only m with C^m inside A_n for odd classes, i.e. m even) and the reflection-length lower bound.
Prints the classes whose cn exceeds the bound."""
import sys, math, time
import numpy as np
from sn_classes import support_table
from covering import powers, parity

def analyse(n, verbose=True):
    t0 = time.time()
    parts, supp, sizes = support_table(n)
    p = len(parts); id_idx = parts.index(tuple([1] * n))
    even = np.array([parity(mu) == 0 for mu in parts]); odd = ~even
    out = []
    for a, mu in enumerate(parts):
        if a == id_idx: continue
        ell = n - len(mu)
        P = powers(parts, supp, a, maxm=4 * n)
        cn = None
        for m, s in enumerate(P, start=1):
            par = (parity(mu) * m) % 2
            if par == 0 and s[even].all() and not s[odd].any():
                cn = m; break
        ellmax = n - 1 if n % 2 == 1 else n - 2             # longest reflection length inside A_n
        lb = max(2, math.ceil(ellmax / ell))
        if parity(mu) == 1 and lb % 2 == 1: lb += 1       # need m even to land in A_n
        out.append((mu, ell, parity(mu), cn, lb))
    if verbose:
        print(f"== S_{n}: {len(parts)} classes ({time.time()-t0:.1f}s)")
        for mu, ell, par, cn, lb in sorted(out, key=lambda r: (r[1], r[0])):
            if cn != lb:
                print(f"   class {','.join(map(str,mu)):26s} ell={ell:2d} {'odd ' if par else 'even'} cn={cn} bound={lb}  excess={None if cn is None else cn-lb}")
    return out

if __name__ == '__main__':
    for n in range(int(sys.argv[1]), int(sys.argv[2]) + 1):
        analyse(n)
