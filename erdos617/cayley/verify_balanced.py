"""Independent verifier: is the edge colouring (N x N matrix of colours in 0..r-1, -1 on the diagonal; .npy) a balanced r-colouring of K_N,
i.e. does EVERY (r+1)-subset of vertices see ALL r colours?  Brute force over all C(N, r+1) subsets, no symmetry used.
usage: python verify_balanced.py colouring.npy r"""
import itertools, sys
import numpy as np
col = np.load(sys.argv[1]); r = int(sys.argv[2]); N = col.shape[0]
assert (col == col.T).all() and ((col >= 0) | np.eye(N, dtype=bool)).all() and col.max() < r
full = (1 << r) - 1
bit = np.where(col >= 0, 1 << np.maximum(col, 0), 0).astype(np.int64)
it = itertools.combinations(range(N), r + 1)
bad = 0; total = 0
while True:
    block = list(itertools.islice(it, 400000))
    if not block: break
    S = np.array(block, dtype=np.int64)
    m = np.zeros(len(S), dtype=np.int64)
    for x in range(r + 1):
        for y in range(x + 1, r + 1):
            m |= bit[S[:, x], S[:, y]]
    total += len(S); bad += int((m != full).sum())
print(f"N={N} r={r}: {total} subsets of size {r+1}, {bad} miss a colour -> {'BALANCED' if bad == 0 else 'NOT balanced'}")
sizes = [int((col == c).sum() // 2) for c in range(r)]
print("edges per colour:", sizes, "total", sum(sizes), "of", N * (N - 1) // 2)
