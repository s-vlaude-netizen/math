import sys, numpy as np
from sn_classes import support_table
from covering import powers, parity
n = int(sys.argv[1]); lam = tuple(map(int, sys.argv[2].split(',')))
parts, supp, sizes = support_table(n)
a = parts.index(lam)
P = powers(parts, supp, a, maxm=4*n)
ell = n - len(lam)
print(f"S_{n}, class {lam}, ell={ell}")
for m, s in enumerate(P, start=1):
    par = (parity(lam) * m) % 2
    target = [i for i, mu in enumerate(parts) if parity(mu) == par]
    miss = [parts[i] for i in target if not s[i]]
    if m >= 2 and miss:
        print(f"  m={m}: missing {len(miss)} of {len(target)} classes (largest ell = {max(n-len(mu) for mu in miss)}): ", [','.join(map(str,mu)) for mu in miss][:14])
    elif m >= 2:
        print(f"  m={m}: covers everything of parity {par}"); break
