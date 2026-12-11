import subprocess, sys
sys.path.insert(0, '.')
from trees_indep import parse_par, indep_poly
from trees_rr_structure import newton_ok, exact_real_rooted
import sympy as sp
x = sp.symbols('x')

def canon_str(n, adj):
    # AHU canonical string rooted at the tree centre(s)
    deg = [len(a) for a in adj]; rem = n; leaves = [v for v in range(n) if deg[v] <= 1]; d = deg[:]
    removed = [False] * n
    while rem > 2:
        nl = []
        for v in leaves:
            removed[v] = True; rem -= 1
            for w in adj[v]:
                if not removed[w]:
                    d[w] -= 1
                    if d[w] == 1: nl.append(w)
        leaves = nl
    centres = [v for v in range(n) if not removed[v]]
    def enc(v, p):
        return '(' + ''.join(sorted(enc(w, v) for w in adj[v] if w != p)) + ')'
    if len(centres) == 1: return enc(centres[0], -1)
    a, b = centres
    return '<' + '|'.join(sorted([enc(a, b), enc(b, a)])) + '>'

n = int(sys.argv[1])
p = subprocess.run(['nauty-gentreeg', '-p', str(n), '-q'], capture_output=True, text=True)
for l in p.stdout.split('\n'):
    if not l.strip(): continue
    nn, adj = parse_par(l)
    c = indep_poly(nn, adj)
    if newton_ok(c) and exact_real_rooted(c):
        P = sp.Poly(c[::-1], x)
        fac = sp.factor_list(P)[1]
        print(sorted(len(a) for a in adj if len(a) > 2), 'edges:', [(i+1, p_) for i, p_ in enumerate(map(int, l.split())) if i][:0] or l.strip(), ' I=', c)
