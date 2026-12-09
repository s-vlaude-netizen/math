"""Independent check of an edge colouring of K_N given as an N x N digit matrix ('.' on the diagonal): for every colour class compute the
odd girth (length of the shortest odd cycle; BFS from every root, an edge inside a BFS layer d gives an odd closed walk of length 2d+1)
and report the shortest monochromatic odd cycle of the colouring.   usage: python verify_colouring.py file   (matrix lines only)"""
import sys
from collections import deque
rows = [l.strip() for l in open(sys.argv[1]) if l.strip() and set(l.strip()) <= set(".0123456789")]
N = len(rows)
assert all(len(r) == N for r in rows)
for i in range(N):
    for j in range(N):
        if i == j: assert rows[i][j] == "."
        else: assert rows[i][j] == rows[j][i] and rows[i][j] != "."
colours = sorted(set(rows[i][j] for i in range(N) for j in range(N) if i != j))
best = 10 ** 9
for c in colours:
    adj = [[j for j in range(N) if j != i and rows[i][j] == c] for i in range(N)]
    og = 10 ** 9
    for r in range(N):
        d = [-1] * N; d[r] = 0; q = deque([r])
        while q:
            v = q.popleft()
            for w in adj[v]:
                if d[w] < 0: d[w] = d[v] + 1; q.append(w)
        for a in range(N):
            for b in adj[a]:
                if d[a] >= 0 and d[a] == d[b]: og = min(og, 2 * d[a] + 1)
    print(f"colour {c}: {sum(len(a) for a in adj)//2} edges, odd girth {og if og < 10**9 else 'infinity (bipartite)'}")
    best = min(best, og)
print(f"N={N}, {len(colours)} colours: shortest monochromatic odd cycle has length {best}")
