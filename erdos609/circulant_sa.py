"""Circulant colourings of K_N, N = 2^k + 1: colour of the edge {i,j} depends only on the difference +-(i-j).
Search (simulated annealing over assignments of the (N-1)/2 difference classes to k colours) for a colouring in which no colour class
contains an odd closed walk of length <= T-2, i.e. every monochromatic odd cycle has length >= T.  Then L(k) >= T.
Closed walks of length l at a vertex of the Cayley graph Cay(Z_N, S) number (1/N) * sum_j lambda_j^l with lambda_j = sum_{s in S} cos(2 pi j s / N).
usage: python circulant_sa.py k T [--iters 20000] [--seed 1] [--restarts 10]"""
import argparse, math, random, sys
import numpy as np
ap = argparse.ArgumentParser()
ap.add_argument("k", type=int); ap.add_argument("T", type=int)
ap.add_argument("--iters", type=int, default=20000); ap.add_argument("--seed", type=int, default=1); ap.add_argument("--restarts", type=int, default=10)
ap.add_argument("--n", type=int, default=None)
a = ap.parse_args()
k, T = a.k, a.T
N = a.n if a.n else 2 ** k + 1
D = (N - 1) // 2
ls = list(range(3, T - 1, 2))            # odd lengths 3..T-2
js = np.arange(N)
# cos table: cosd[d][j] = 2 cos(2 pi j d / N)  (contribution of difference class +-d to the eigenvalue lambda_j; N odd so d != -d)
cosd = np.array([[2 * math.cos(2 * math.pi * j * d / N) for j in range(N)] for d in range(1, D + 1)])
def cost_of(lam):
    # lam: (k, N) eigenvalues per colour
    c = 0.0
    for l in ls:
        c += float(np.sum(np.mean(lam ** l, axis=1)))
    return c
def odd_girth_report(assign):
    lam = np.zeros((k, N))
    for d, col in enumerate(assign):
        lam[col] += cosd[d]
    out = []
    for c in range(k):
        g = None
        for l in range(3, 2 * N + 1, 2):
            if round(float(np.mean(lam[c] ** l)), 3) > 0.5:
                g = l; break
        out.append(g)
    return out
best_overall = None
rng = random.Random(a.seed)
for rs in range(a.restarts):
    assign = [rng.randrange(k) for _ in range(D)]
    lam = np.zeros((k, N))
    for d, col in enumerate(assign): lam[col] += cosd[d]
    cost = cost_of(lam)
    cur_best = cost
    T0 = max(1.0, cost * 0.05)
    for it in range(a.iters):
        if cost < 0.5: break
        temp = T0 * (1 - it / a.iters) + 1e-3
        d = rng.randrange(D); old = assign[d]; new = rng.randrange(k)
        if new == old: continue
        lam[old] -= cosd[d]; lam[new] += cosd[d]
        nc = cost_of(lam)
        if nc <= cost or rng.random() < math.exp(-(nc - cost) / temp):
            assign[d] = new; cost = nc
        else:
            lam[old] += cosd[d]; lam[new] -= cosd[d]
    if best_overall is None or cost < best_overall[0]:
        best_overall = (cost, list(assign))
    print(f"restart {rs}: final cost {cost:.1f}", flush=True)
    if cost < 0.5:
        break
cost, assign = best_overall
print(f"k={k} N={N} target odd girth >= {T}: best cost {cost:.2f}")
if cost < 0.5:
    og = odd_girth_report(assign)
    print("FOUND circulant colouring; odd girth per colour:", og)
    classes = {c: [d + 1 for d in range(D) if assign[d] == c] for c in range(k)}
    print("difference classes:", classes)
