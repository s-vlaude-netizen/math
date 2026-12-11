import subprocess, sys
sys.path.insert(0, '.')
from trees_indep import parse_par
from trees_subtree_poly import subtree_poly

def lc_from(c, k0):
    """log-concavity of c_k for k >= k0 : c_i^2 >= c_{i-1} c_{i+1} for i >= k0+1"""
    bad = [i for i in range(k0 + 1, len(c) - 1) if c[i] * c[i] < c[i - 1] * c[i + 1]]
    return bad

lo, hi = int(sys.argv[1]), int(sys.argv[2])
for n in range(lo, hi + 1):
    p = subprocess.run(['nauty-gentreeg', '-p', str(n), '-q'], capture_output=True, text=True)
    tot = 0; viol = {2: 0, 3: 0}; first = {2: None, 3: None}
    for l in p.stdout.split('\n'):
        if not l.strip(): continue
        nn, adj = parse_par(l); c = subtree_poly(nn, adj); tot += 1
        for k0 in (2, 3):
            b = lc_from(c, k0)
            if b:
                viol[k0] += 1
                if first[k0] is None: first[k0] = (l.strip(), c, b)
    print(f"n={n}: trees={tot}  LC-violations starting at s_2: {viol[2]}   starting at s_3: {viol[3]}", flush=True)
    for k0 in (2, 3):
        if first[k0]: print(f"    first (k0={k0}):", first[k0])
