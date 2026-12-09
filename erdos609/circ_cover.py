"""Interval-dilate colourings of K_N, N = 2^k+1 (circulant colourings, see README.md item 16).
Let I = {t in Z_N : j N/(2j+1) < t < (j+1) N/(2j+1)} (the 'middle interval').  For a multiplier a in Z_N let S_a = {d in Z_N : a d in I}.
The graph Cay(Z_N, S_a) maps homomorphically (x -> a x) to Cay(Z_N, I), which has no odd closed walk of length <= 2j+1 (a sum of l <= 2j+1 elements of I lies strictly between l j N/(2j+1) and
l (j+1) N/(2j+1), which contains no multiple of N for odd l <= 2j+1), so every S_a has odd girth >= 2j+3.  If k multipliers a_1..a_k satisfy: for every d != 0 some a_c d lies in I, then colouring
the pair {x, y} by the least c with a_c (x-y) in I is a k-colouring of K_N with odd girth >= 2j+3 in every class, i.e. L(k) >= 2j+3 for N = 2^k+1.  Search: simulated annealing over the k-subsets of multipliers,
cost = number of difference classes {d, -d} not covered.   usage: python circ_cover.py k j [seconds] [seed] [--N N]   (N defaults to 2^k+1; any N >= 2^k+1 is valid)"""
import sys, time, random
import numpy as np

k = int(sys.argv[1]); j = int(sys.argv[2]); budget = float(sys.argv[3]) if len(sys.argv) > 3 else 60; seed = int(sys.argv[4]) if len(sys.argv) > 4 and not sys.argv[4].startswith('--') else 1
N = int(sys.argv[sys.argv.index("--N") + 1]) if "--N" in sys.argv else 2 ** k + 1      # any N >= 2^k+1 will do: K_N contains K_{2^k+1}
assert N >= 2 ** k + 1
t = np.arange(N, dtype=np.int64)
I = (t * (2 * j + 1) > j * N) & (t * (2 * j + 1) < (j + 1) * N)
H = (N - 1) // 2                                       # difference classes d = 1..H (class {d, N-d}); I is symmetric
d = np.arange(1, H + 1, dtype=np.int64)
cov = np.zeros((H + 1, H), dtype=np.uint8)            # cov[a, d-1] = 1 iff a*d mod N in I   (a = 1..H, up to sign)
for a in range(1, H + 1): cov[a] = I[(a * d) % N]
size = cov.sum(axis=1)
print(f"N = {N} (k = {k}), odd girth >= {2*j+3}: |I| = {int(I.sum())}, classes {H}, largest multiplier covers {int(size.max())} classes, k * max = {k * int(size.max())}", flush=True)
rng = random.Random(seed)
cands = [a for a in range(1, H + 1) if size[a] > 0]
best_overall = H
t0 = time.time(); restarts = 0
while time.time() - t0 < budget:
    restarts += 1
    chosen = rng.sample(cands, k)
    count = cov[chosen].sum(axis=0).astype(np.int32)
    cost = int((count == 0).sum())
    T = 2.0
    steps = 0
    while cost > 0 and time.time() - t0 < budget and steps < 200000:
        steps += 1
        i = rng.randrange(k); old = chosen[i]
        new = rng.choice(cands)
        if new in chosen: continue
        count2 = count - cov[old] + cov[new]
        cost2 = int((count2 == 0).sum())
        if cost2 <= cost or rng.random() < np.exp(-(cost2 - cost) / T):
            chosen[i] = new; count = count2; cost = cost2
            if cost < best_overall:
                best_overall = cost; print(f"  best uncovered classes so far: {cost} ({time.time()-t0:.0f} s, restart {restarts})", flush=True)
        T = max(0.15, T * 0.99997)
    if cost == 0:
        print("COVERING FOUND, multipliers:", sorted(chosen), flush=True)
        # independent check: every nonzero d is mapped into I by some multiplier
        bad = [dd for dd in range(1, N) if not any(I[(a * dd) % N] for a in chosen)]
        print("independent check, uncovered d:", len(bad), flush=True)
        sys.exit(0)
print(f"no covering found in {budget:.0f} s ({restarts} restarts); best uncovered classes {best_overall}")
