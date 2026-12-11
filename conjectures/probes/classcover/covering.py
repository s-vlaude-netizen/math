#!/usr/bin/env python3
import sys, math
import numpy as np
from sn_classes import support_table, partitions

def parity(mu):  # sign of a permutation with cycle type mu:  (-1)^(n - #cycles)
    return (sum(mu) - len(mu)) % 2          # 0 even, 1 odd

def powers(parts, supp, a, maxm=60):
    """P_m = set of classes met by C_a^m, m = 1, 2, ..."""
    p = len(parts)
    cur = np.zeros(p, dtype=bool); cur[a] = True
    out = [cur.copy()]
    for m in range(2, maxm + 1):
        nxt = np.zeros(p, dtype=bool)
        for b in np.nonzero(cur)[0]:
            nxt |= supp[b, a]
        cur = nxt
        out.append(cur.copy())
        if m >= 2 and len(out) >= 4 and (out[-1] == out[-3]).all() and (out[-2] == out[-4]).all(): break
    return out

def cover_numbers(parts, supp, a):
    n = sum(parts[0])
    p = len(parts)
    even = np.array([parity(mu) == 0 for mu in parts]); odd = ~even
    P = powers(parts, supp, a)
    ce = co = None
    for m, s in enumerate(P, start=1):
        if ce is None and m % 2 == 0 or (ce is None and parity(parts[a]) == 0):
            pass
    # first m with P_m == whole even classes (all of A_n) -- for even classes any m, for odd classes only even m
    res = {}
    for m, s in enumerate(P, start=1):
        par = (parity(parts[a]) * m) % 2
        target = even if par == 0 else odd
        if (s[target]).all() and not s[~target].any():
            res.setdefault(par, m)
    return res, P

if __name__ == '__main__':
    n = int(sys.argv[1])
    parts, supp, sizes = support_table(n)
    id_idx = parts.index(tuple([1] * n))
    print(f"S_{n}: {len(parts)} classes")
    rows = []
    for a, mu in enumerate(parts):
        if a == id_idx: continue
        res, P = cover_numbers(parts, supp, a)
        ell = n - len(mu)
        lb = math.ceil((n - 1) / ell)
        cn_even = res.get(0); cn_odd = res.get(1)
        rows.append((ell, mu, cn_even, cn_odd, lb))
    rows.sort(key=lambda r: (r[0], r[1]))
    print(" ell  class                      cn(A_n)  cn(odd coset)  LB=ceil((n-1)/ell)   cn(A_n)-LB")
    for ell, mu, ce, co, lb in rows:
        s = ','.join(map(str, mu))
        d = (ce - lb) if ce is not None else None
        print(f"{ell:4d}  {s:28s} {str(ce):>7s} {str(co):>12s} {lb:12d} {str(d):>14s}")
