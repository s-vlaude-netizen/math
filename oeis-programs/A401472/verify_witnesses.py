#!/usr/bin/env python3
"""verify_witnesses.py LOG ...   exact check of the lower-bound witnesses printed by g795.py / g795_inc.py ("n=47 g=20 UP ... [6, 14, ...]"):
A is a subset of {2..n}, |A| = g, and all 2^|A| subset products are pairwise distinct (exact integers).  Prints one line per witness."""
import re, sys

def dissociated(A):
    seen = {1}
    for a in A:
        new = [x * a for x in seen]
        for y in new:
            if y in seen:
                return False
        seen.update(new)
    return True

bad = 0; tot = 0
for fn in sys.argv[1:]:
    for line in open(fn):
        m = re.match(r'n=(\d+) g=(\d+) UP .*\[([0-9, ]+)\]', line)
        if not m:
            continue
        n, g = int(m.group(1)), int(m.group(2))
        A = [int(t) for t in m.group(3).split(',')]
        ok = len(A) == g and len(set(A)) == g and all(2 <= a <= n for a in A) and dissociated(A)
        tot += 1; bad += (not ok)
        print('n=%d g=%d: %s  A=%s' % (n, g, 'witness OK' if ok else 'WITNESS FAILS', A))
print('%d witnesses checked, %d failures' % (tot, bad))
sys.exit(1 if bad else 0)
