#!/usr/bin/env python3
"""check_regress.py regress_2_8.log : compares the var4 exact-k results for n = 2..8 with the published a(1..8) = 0,1,3,6,11,17,27,48"""
import re, sys
pub = [0, 0, 1, 3, 6, 11, 17, 27, 48]
res = {}
for l in open(sys.argv[1]):
    m = re.match(r'n=(\d+) k=(\d+) (\w+)', l)
    if m: res[(int(m.group(1)), int(m.group(2)))] = m.group(3)
ok = True
for n in range(2, 9):
    for k in range(pub[n - 1] + 1, pub[n] + 1):
        exp = 'EXISTS' if k == pub[n] else 'none'
        if res.get((n, k)) != exp:
            ok = False; print('MISMATCH', n, k, res.get((n, k)), exp)
print('regression n = 2..8 vs published a(n):', 'all consistent' if ok else 'FAILED')
