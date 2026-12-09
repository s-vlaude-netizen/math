"""Convert a results/*.txt colouring (header lines start with '#', then N rows of digits, '.' on the diagonal) to .npy for verify_balanced.py.
usage: python txt2npy.py colouring.txt out.npy"""
import sys, numpy as np
rows = [l.strip() for l in open(sys.argv[1]) if l.strip() and not l.startswith("#")]
N = len(rows)
M = -np.ones((N, N), dtype=np.int64)
for i, row in enumerate(rows):
    for j, ch in enumerate(row):
        if ch != ".": M[i, j] = int(ch)
assert (M == M.T).all()
np.save(sys.argv[2], M)
