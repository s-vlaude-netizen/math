"""Enumerate the reduced Latin squares of order n and classify their nets (rows/columns/symbols as three parallel classes of n-sets on the n^2 cells)
up to isomorphism of the net with the three classes unordered (= main classes of Latin squares).  usage: python latin_nets.py n [outdir]
Writes one representative per class to latin_n<n>_<k>.txt (rows of digits)."""
import sys, itertools, os
import pynauty

def reduced_latin(n):
    """all Latin squares with first row and first column 0..n-1 in order"""
    sq = [[-1] * n for _ in range(n)]
    sq[0] = list(range(n))
    for i in range(n): sq[i][0] = i
    rowused = [set(sq[i][:1]) for i in range(n)]       # symbols used in row i
    colused = [set([sq[0][j]]) for j in range(n)]
    for i in range(1, n): rowused[i] = {i}
    for j in range(n): colused[j] = {j}
    colused[0] = set(range(n))                         # column 0 complete
    cells = [(i, j) for i in range(1, n) for j in range(1, n)]
    out = []
    def rec(k):
        if k == len(cells):
            out.append([row[:] for row in sq]); return
        i, j = cells[k]
        for s in range(n):
            if s not in rowused[i] and s not in colused[j]:
                sq[i][j] = s; rowused[i].add(s); colused[j].add(s)
                rec(k + 1)
                rowused[i].discard(s); colused[j].discard(s); sq[i][j] = -1
    rec(0)
    return out

def net_certificate(L, n):
    """canonical certificate of the net: points = cells, lines = rows, columns, symbols; classes unordered => min over 6 orderings"""
    best = None
    for perm in itertools.permutations(range(3)):
        # vertices: 0..n*n-1 cells; then 3 groups of n lines
        adj = {v: [] for v in range(n * n + 3 * n)}
        for i in range(n):
            for j in range(n):
                v = i * n + j
                keys = (i, j, L[i][j])
                for g in range(3):
                    line = n * n + perm[g] * n + keys[g]
                    adj[v].append(line)
        coloring = [set(range(n * n))] + [set(range(n * n + g * n, n * n + (g + 1) * n)) for g in range(3)]
        g = pynauty.Graph(n * n + 3 * n, directed=False, adjacency_dict=adj, vertex_coloring=coloring)
        cert = pynauty.certificate(g)
        if best is None or cert < best: best = cert
    return best

if __name__ == "__main__":
    n = int(sys.argv[1]); outdir = sys.argv[2] if len(sys.argv) > 2 else "."
    sqs = reduced_latin(n)
    print(f"n={n}: {len(sqs)} reduced Latin squares")
    classes = {}
    for L in sqs:
        c = net_certificate(L, n)
        if c not in classes: classes[c] = L
    print(f"{len(classes)} isomorphism classes of nets (main classes of Latin squares)")
    for k, (c, L) in enumerate(classes.items()):
        with open(os.path.join(outdir, f"latin_n{n}_{k}.txt"), "w") as f:
            for row in L: f.write("".join(map(str, row)) + "\n")
        print(k, L)
