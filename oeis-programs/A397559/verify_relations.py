#!/usr/bin/env python3
"""Exact verification of the primitive supports printed by primrel/primrel256 -v.
usage: python3 -I verify_relations.py LOGFILE...      (lines  '  support: i j k ...'  followed by  'n=N count=C ...')
For each support S of index set for n: finds a partition S = A u B with equal sums of binomial(n,i) (exhaustive over 2^(|S|-1) sign patterns),
and checks that no proper nonempty subset of S is balanced (exhaustive over all signed subsets via subset-sum DP on dictionaries).
Also checks that the number of verified supports equals the printed count."""
import sys, re
from math import comb

def balanced(vals):
    """is there a nonempty subset pair (A,B) disjoint, not both empty, with equal sums?  <=> two different subsets of vals with equal subset sums"""
    seen = {0}
    for v in vals:
        new = set()
        for s in seen:
            t = s + v
            if t in seen or t in new:
                return True
            new.add(t)
        seen |= new
    return False

def check_support(n, S):
    vals = [comb(n, i) for i in S]
    k = len(S)
    part = None
    for mask in range(1 << (k - 1)):                       # element 0 (largest index = last) goes to A: use sorted descending
        d = vals[-1]
        for j in range(k - 1):
            d += vals[j] if (mask >> j) & 1 else -vals[j]
        if d == 0:
            part = mask; break
    if part is None:
        return 'NOT BALANCED'
    # minimality: no proper subset balanced.  Proper subsets: remove one element and test balance of the rest (balanced subsets are inherited by supersets,
    # so it suffices to test S minus one element each).
    for j in range(k):
        rest = vals[:j] + vals[j + 1:]
        if balanced(rest):
            return 'NOT MINIMAL (without index %d)' % S[j]
    A = [S[-1]] + [S[j] for j in range(k - 1) if (part >> j) & 1]
    B = [S[j] for j in range(k - 1) if not (part >> j) & 1]
    return 'ok  A=%s B=%s' % (A, B)

def main():
    total_ok = total_bad = 0
    for fn in sys.argv[1:]:
        pend = []
        for line in open(fn):
            m = re.match(r'\s+support:([\d ]+)\(size', line)
            if m:
                pend.append([int(x) for x in m.group(1).split()])
                continue
            m = re.match(r'n=(\d+) count=(\d+)', line)
            if m:
                n, c = int(m.group(1)), int(m.group(2))
                res = [check_support(n, S) for S in pend]
                ok = all(r.startswith('ok') for r in res) and len(pend) == c
                for S, r in zip(pend, res):
                    print('n=%d S=%s: %s' % (n, S, r))
                if ok: total_ok += 1
                else:
                    total_bad += 1; print('n=%d: PROBLEM (count %d, supports %d)' % (n, c, len(pend)))
                pend = []
    print('n values with all supports verified: %d, problems: %d' % (total_ok, total_bad))
if __name__ == '__main__':
    main()
