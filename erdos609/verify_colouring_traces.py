"""Second, algebraic check of a colouring of K_N (same file format as verify_colouring.py: N lines of N characters, '.' on the diagonal, a digit for the colour of the pair).
For every colour class with 0/1 adjacency matrix A the number of closed walks of length l is trace(A^l) (exact integer arithmetic); a graph has an odd cycle of length <= l exactly if trace(A^l') > 0 for some odd l' <= l
(a closed odd walk contains an odd cycle of at most its length; an odd cycle of length m gives closed walks of every odd length >= m).  So "trace(A^3) = trace(A^5) = 0 in every class" means: no monochromatic odd cycle of length <= 5, hence the
shortest monochromatic odd cycle of the colouring has length >= 7; trace(A^7) > 0 shows that a class has a closed walk of length 7 (an odd cycle of length 7 when the lower traces vanish).
No breadth-first search, no SAT: this is a different method from verify_colouring.py.   usage: python verify_colouring_traces.py FILE [FILE ...]   (default: the two files of results/)"""
import sys
import numpy as np

def check(fn):
    rows = [l.strip() for l in open(fn) if l.strip() and not l.startswith("#")]
    N = len(rows)
    assert all(len(r) == N for r in rows), "not a square matrix"
    col = [[None if i == j else int(rows[i][j]) for j in range(N)] for i in range(N)]
    assert all(rows[i][i] == "." for i in range(N)), "diagonal must be '.'"
    assert all(col[i][j] == col[j][i] for i in range(N) for j in range(N) if i != j), "colouring is not symmetric"
    ks = sorted({col[i][j] for i in range(N) for j in range(N) if i != j})
    shortest = []
    for c in ks:
        A = np.array([[1 if (i != j and col[i][j] == c) else 0 for j in range(N)] for i in range(N)], dtype=object)   # Python integers: exact
        P = A.copy(); tr = {}
        for l in range(2, 2 * N + 2):
            P = P.dot(A)
            if l % 2 == 1: tr[l] = int(sum(P[i][i] for i in range(N)))
        first = next((l for l in sorted(tr) if tr[l] > 0), None)
        shortest.append(first)
        print(f"  colour {c}: {int(A.sum()) // 2} edges, closed walks of length 3, 5, 7, 9: {tr[3]}, {tr[5]}, {tr[7]}, {tr[9]}; shortest odd length with a closed walk: {first}")
    m = min(s for s in shortest if s is not None) if any(s is not None for s in shortest) else None
    print(f"{fn}: N = {N}, {len(ks)} colours; the shortest monochromatic odd cycle has length {m} (shortest odd closed walk in any class)")
    return N, len(ks), m

if __name__ == "__main__":
    files = sys.argv[1:] or ["results/k17_4colours_no_mono_C3_C5.txt", "results/k17_circulant_odd_girth7.txt"]
    ok = True
    for fn in files:
        N, k, m = check(fn)
        good = (m is not None and m >= 7 and N == 2 ** k + 1)
        ok &= good
        print(f"  => {'a ' + str(k) + '-colouring of K_' + str(N) + ' = K_(2^' + str(k) + '+1) with no monochromatic odd cycle of length < ' + str(m) + ': L(' + str(k) + ') >= ' + str(m) if good else 'does NOT show L(k) >= 7'}")
    print("ALL CHECKED" if ok else "PROBLEM")
    sys.exit(0 if ok else 1)
