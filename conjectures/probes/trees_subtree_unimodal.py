import subprocess, sys
sys.path.insert(0, '.')
from trees_indep import parse_par
from trees_subtree_poly import subtree_poly

def unimodal_from(c, k0):
    seq = c[k0:]
    i = 0
    while i + 1 < len(seq) and seq[i] <= seq[i + 1]: i += 1
    while i + 1 < len(seq) and seq[i] >= seq[i + 1]: i += 1
    return i == len(seq) - 1

lo, hi = int(sys.argv[1]), int(sys.argv[2])
for n in range(lo, hi + 1):
    p = subprocess.run(['nauty-gentreeg', '-p', str(n), '-q'], capture_output=True, text=True)
    tot = 0; viol = {1: 0, 2: 0, 3: 0}; first = {1: None, 2: None, 3: None}
    for l in p.stdout.split('\n'):
        if not l.strip(): continue
        nn, adj = parse_par(l); c = subtree_poly(nn, adj); tot += 1
        for k0 in (1, 2, 3):
            if not unimodal_from(c, k0):
                viol[k0] += 1
                if first[k0] is None: first[k0] = (l.strip(), c)
    print(f"n={n}: trees={tot}  non-unimodal from s_1: {viol[1]}  from s_2: {viol[2]}  from s_3: {viol[3]}", flush=True)
    if first[2]: print("    first non-unimodal from s_2:", first[2])
