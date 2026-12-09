#!/usr/bin/env python3
"""run_verify_supports.py LOG... : runs ./verify_support (128-bit exact, meet in the middle) on every '  support:' line of the sweep logs (n <= 130) and
verify_relations.py's pure-Python checker on the small ones (size <= 12) for n > 130; prints one result line per support.
Each 'support:' line precedes the 'n=N count=C' line of its n (as printed by primrel256b -v)."""
import re, subprocess, sys
from math import comb
sys.setrecursionlimit(10000)
def balanced_rel(vals):
    # exact: nonzero relation with coefficients in {-1,0,1}?  (meet in the middle on Python ints, small sizes only)
    from itertools import product
    m = len(vals); h = m // 2
    def sums(v):
        d = {}
        for e in product((-1, 0, 1), repeat=len(v)):
            d.setdefault(sum(a * b for a, b in zip(e, v)), []).append(e)
        return d
    L = sums(vals[:h]); R = sums(vals[h:])
    cnt = 0
    for s, es in L.items():
        if s in R: cnt += len(es) * len(R[s])
    return cnt - 1
def py_check(n, S):
    vals = [comb(n, i) for i in S]
    from itertools import product
    ok_bal = any(sum(e * v for e, v in zip((1,) + e2, vals)) == 0 for e2 in product((-1, 1), repeat=len(S) - 1))
    if not ok_bal: return 'NOT BALANCED'
    for j in range(len(S)):
        if balanced_rel(vals[:j] + vals[j + 1:]): return 'NOT MINIMAL (without %d)' % S[j]
    return 'balanced, minimal (python)'
tot = bad = 0
for fn in sys.argv[1:]:
    pend = []
    for line in open(fn):
        m = re.match(r'\s+support:([\d ]+)\(size', line)
        if m: pend.append([int(x) for x in m.group(1).split()]); continue
        m = re.match(r'n=(\d+) count=(\d+)', line)
        if m:
            n, c = int(m.group(1)), int(m.group(2))
            for S in pend:
                if n <= 130:
                    r = subprocess.run(['./verify_support', str(n)] + [str(i) for i in S], capture_output=True, text=True)
                    res = r.stdout.strip() or r.stderr.strip()
                    ok = 'minimal' in res and r.returncode == 0
                else:
                    res = py_check(n, S); ok = res.startswith('balanced')
                tot += 1; bad += (not ok)
                print('%s  -> %s' % (res[:230], 'OK' if ok else 'FAIL'), flush=True)
            if len(pend) != c: bad += 1; print('n=%d: %d supports verified but count=%d' % (n, len(pend), c))
            pend = []
print('%d supports checked, %d problems' % (tot, bad))
