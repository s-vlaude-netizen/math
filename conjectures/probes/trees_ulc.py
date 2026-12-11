import subprocess, sys
from fractions import Fraction
from math import comb
sys.path.insert(0, '.')
from trees_indep import parse_par, indep_poly

def ulc_violation(c, m):
    # c[k] = number of independent sets of size k;  test (c_k/C(m,k)) log-concave for k=1..len-2 (exact integers)
    for k in range(1, len(c) - 1):
        # c_k^2 * C(m,k-1) * C(m,k+1)  >=  c_{k-1} c_{k+1} * C(m,k)^2
        if c[k] * c[k] * comb(m, k - 1) * comb(m, k + 1) < c[k - 1] * c[k + 1] * comb(m, k) ** 2:
            return k
    return None

lo, hi = int(sys.argv[1]), int(sys.argv[2])
for n in range(lo, hi + 1):
    p = subprocess.run(['nauty-gentreeg', '-p', str(n), '-q'], capture_output=True, text=True)
    tot = bad_n = 0; first = None
    for l in p.stdout.split('\n'):
        if not l.strip(): continue
        nn, adj = parse_par(l)
        c = indep_poly(nn, adj)
        tot += 1
        k = ulc_violation(c, nn)
        if k is not None:
            bad_n += 1
            if first is None: first = (l.strip(), c, k)
    print(f"n={n}: trees={tot}  violating ULC(m=n): {bad_n}", ("  first: " + str(first)) if first else "", flush=True)
