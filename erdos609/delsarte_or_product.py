"""Delsarte LP bound (Schrijver's theta') for "covering K_N by k pulled-back circular graphs".

Setting.  Let T_i = Cay(Z_{p_i}, A_i) (A_i symmetric, 0 not in A_i) be k target graphs, e.g. the odd cycle C_9 = Cay(Z_9, {+-1}) or the circular
complete graph K_{16/7} = Cay(Z_16, {7, 8, 9}).  A set K of N vectors in G = Z_{p_1} x ... x Z_{p_k} such that any two distinct vectors x, y
have a coordinate i with x_i - y_i in A_i gives a colouring of K_N with k colours (colour i = a pair whose i-th labels are adjacent in T_i; first
such i) in which every colour class maps homomorphically to T_i, hence has no odd cycle shorter than the odd girth of T_i.
Conversely a colouring of K_N whose classes map to T_1, ..., T_k gives such a set.  K is an independent set of the Cayley graph
Cay(G, N') with N' = { g != 0 : g_i not in A_i for all i }.  Delsarte's LP bound:
    |K| <= max sum_g a(g)   s.t.  a(0) = 1,  a >= 0,  a = 0 on N',  sum_g a(g) cos(2 pi xi.g / p) >= 0 for all characters xi.
(a(g) = |{(x, y) in K^2 : x - y = g}| / |K|.)  The function a may be averaged over the symmetry group (sign changes of single coordinates,
permutations of identical factors), so the LP is solved over orbits.
usage: python delsarte_or_product.py 9:1 9:1 9:1 9:1        (a factor is p:a1,a2,... with A = symmetric closure of {a1, a2, ...}; 16:7,8 is K_{16/7})
       add --brute to compare with an exact search for small cases (clique search in the OR-product graph)."""
import sys, itertools, time
import numpy as np
from scipy.optimize import linprog

def parse(spec):
    p, a = spec.split(':')
    p = int(p)
    A = set()
    for t in a.split(','):
        t = int(t) % p
        A.add(t); A.add((-t) % p)
    assert 0 not in A
    return p, frozenset(A)

def lp_bound(factors, verbose=True):
    k = len(factors)
    ps = [p for p, _ in factors]
    size = int(np.prod(ps))
    grids = np.indices(ps).reshape(k, -1)                       # (k, |G|)
    m = np.stack([np.minimum(grids[i], ps[i] - grids[i]) for i in range(k)])
    # blocks of identical factors
    blocks = {}
    for i, f in enumerate(factors): blocks.setdefault(f, []).append(i)
    msorted = m.copy()
    for f, idx in blocks.items():
        msorted[idx] = np.sort(m[idx], axis=0)
    base = max(ps) + 1
    key = np.zeros(size, dtype=np.int64)
    for i in range(k): key = key * base + msorted[i]
    ukeys, first, orbit_of = np.unique(key, return_index=True, return_inverse=True)
    n_orb = len(ukeys)
    orb_size = np.bincount(orbit_of, minlength=n_orb)
    # forbidden orbits: g != 0 and no coordinate in A_i
    inA = np.zeros((k, size), dtype=bool)
    for i, (p, A) in enumerate(factors):
        inA[i] = np.isin(grids[i], list(A))
    nonzero = (grids != 0).any(axis=0)
    allowed_g = inA.any(axis=0) | ~nonzero                      # differences that may occur (incl. 0)
    forb_orbit = np.zeros(n_orb, dtype=bool)
    forb_orbit[orbit_of[~allowed_g]] = True
    zero_orbit = orbit_of[0]
    assert orb_size[zero_orbit] == 1
    var_orbits = [o for o in range(n_orb) if not forb_orbit[o] and o != zero_orbit]
    if verbose: print(f"|G| = {size}, {n_orb} orbits, {len(var_orbits)} free orbits, {int(forb_orbit.sum())} forbidden orbits", flush=True)
    # character orbit representatives (same orbit structure on the dual group)
    reps = first                                                # one element per orbit
    # C[xi_orbit, g_orbit] = sum_{g in orbit} cos(2 pi sum_i xi_i g_i / p_i)
    C = np.zeros((n_orb, n_orb))
    ang_den = np.array(ps, dtype=float)[:, None]
    for r in range(n_orb):
        xi = grids[:, reps[r]][:, None]
        c = np.cos(2 * np.pi * (xi * grids / ang_den).sum(axis=0))
        C[r] = np.bincount(orbit_of, weights=c, minlength=n_orb)
    # LP:  maximise 1 + sum_O |O| x_O  s.t.  C[:, zero] + sum_O x_O C[:, O] >= 0,  x >= 0
    cvec = -orb_size[var_orbits].astype(float)
    A_ub = -C[:, var_orbits]
    b_ub = C[:, zero_orbit]
    res = linprog(cvec, A_ub=A_ub, b_ub=b_ub, bounds=[(0, None)] * len(var_orbits), method='highs')
    assert res.status == 0, res.message
    return 1.0 - res.fun

def brute_clique(factors, target):
    """Exact: is there a set of 'target' vectors with pairwise some coordinate difference in A_i ?  (simple DFS, vertex 0 fixed at origin)."""
    k = len(factors); ps = [p for p, _ in factors]
    pts = list(itertools.product(*[range(p) for p in ps]))
    idx = {pt: j for j, pt in enumerate(pts)}
    def adj(x, y):
        return any(((x[i] - y[i]) % ps[i]) in factors[i][1] for i in range(k))
    zero = tuple([0] * k)
    cand = [pt for pt in pts if pt != zero and adj(zero, pt)]
    best = [1]
    def rec(cl, cand):
        if len(cl) > best[0]: best[0] = len(cl)
        if len(cl) + len(cand) <= best[0]: return
        for j, v in enumerate(cand):
            if len(cl) + len(cand) - j <= best[0]: return
            rec(cl + [v], [w for w in cand[j + 1:] if adj(v, w)])
    rec([zero], cand)
    return best[0]

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    factors = [parse(a) for a in args]
    t0 = time.time()
    b = lp_bound(factors)
    print(f"LP bound for {args}: {b:.6f}   ({time.time() - t0:.1f} s)")
    if '--brute' in sys.argv:
        print("exact clique number:", brute_clique(factors, None))
