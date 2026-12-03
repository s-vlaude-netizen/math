"""L(3) = 5 without SAT: pigeonhole lemma + edge counting + a small exhaustive decomposition search.

Claim: every 3-colouring of K_9 has a monochromatic odd cycle of length <= 5.
Proof sketch (checked by this script where it says "computed"):
  1. Suppose all three classes have odd girth >= 7.  If a class were bipartite, the cell argument (see README, item 1) gives a monochromatic triangle
     (two classes bipartite) or a 2-coloured K_5 (one class bipartite; every 2-colouring of K_5 has a mono odd cycle of length <= 5), or two vertices in the same
     cell with no colour (three bipartite classes: 9 vertices, 8 cells).  So all three classes are non-bipartite with odd girth >= 7.
  2. computed: the maximum number of edges of a non-bipartite graph on 9 vertices with odd girth >= 7 is 12 (all triangle-free graphs on 9 vertices are
     generated, ~1900 isomorphism classes; this agrees with the Caccetta-Jia / Lin-Ning-Wu bound (n-2k+1)^2/4 + 2k-1 = 12 for n = 9, k = 2).
     Since 3 * 12 = 36 = C(9,2), every class has exactly 12 edges and is one of the extremal graphs.
  3. computed: K_9 is not the edge-disjoint union of three extremal graphs (fix the first as a labelled representative, run over all 9! images of every extremal
     type for the second, test whether the remaining 12 edges form an extremal graph).
usage: python l3_by_counting.py"""
import itertools, sys
from collections import deque
from pynauty import Graph, certificate

def oddgirth(n, adj):
    """shortest odd cycle length (None if bipartite): BFS in the bipartite double cover"""
    best = None
    for s in range(n):
        dist = {(s, 0): 0}
        dq = deque([(s, 0)])
        while dq:
            v, p = dq.popleft()
            for w in adj[v]:
                st = (w, 1 - p)
                if st not in dist:
                    dist[st] = dist[(v, p)] + 1
                    dq.append(st)
        d = dist.get((s, 1))
        if d is not None and (best is None or d < best): best = d
    return best

def cert(n, edges):
    adj = {i: [] for i in range(n)}
    for u, v in edges: adj[u].append(v)
    return certificate(Graph(n, adjacency_dict=adj))

def adjlists(n, edges):
    adj = [[] for _ in range(n)]
    for u, v in edges: adj[u].append(v); adj[v].append(u)
    return adj

# step 2: all triangle-free graphs on n <= 9 vertices by vertex extension (neighbourhood of the new vertex independent)
levels = {1: {cert(1, []): []}}
for n in range(2, 10):
    cur = {}
    for edges in levels[n - 1].values():
        m = n - 1
        adjs = adjlists(m, edges)
        es = set(map(tuple, edges))
        adjset = [set(a) for a in adjs]
        # independent subsets S of the m old vertices
        def rec(i, S):
            if i == m:
                yield list(S); return
            yield from rec(i + 1, S)
            if all(j not in adjset[i] for j in S):
                S.append(i)
                yield from rec(i + 1, S)
                S.pop()
        for S in rec(0, []):
            ne = list(edges) + [(s, m) for s in S]
            c = cert(n, ne)
            if c not in cur: cur[c] = ne
    levels[n] = cur
    print(f"triangle-free graphs on {n} vertices: {len(cur)}", flush=True)

best = 0
extremal = []
for edges in levels[9].values():
    g = oddgirth(9, adjlists(9, edges))
    if g is None or g < 7: continue          # bipartite or has a pentagon
    if len(edges) > best: best = len(edges); extremal = []
    if len(edges) == best: extremal.append(edges)
print(f"maximum number of edges of a non-bipartite graph on 9 vertices with odd girth >= 7: {best}; {len(extremal)} extremal isomorphism class(es)")
assert best == 12
for e in extremal: print("  extremal graph:", sorted(e), "odd girth", oddgirth(9, adjlists(9, e)))

# step 3: decompositions of K_9 into three extremal graphs
allpairs = set(itertools.combinations(range(9), 2))
def norm(e): return tuple(sorted(e))
ext_certs = set(cert(9, e) for e in extremal)
count = 0; disjoint_pairs = 0
H1 = set(norm(e) for e in extremal[0])
for t, e2 in enumerate(extremal):
    seen = set()
    for perm in itertools.permutations(range(9)):
        img = frozenset(norm((perm[u], perm[v])) for u, v in e2)
        if img in seen: continue
        seen.add(img)
        if img & H1: continue
        disjoint_pairs += 1
        rest = allpairs - H1 - img
        if len(rest) != 12: continue
        if cert(9, list(rest)) in ext_certs: count += 1
print(f"labelled copies of the second graph edge-disjoint from the first: {disjoint_pairs}; completions to a decomposition with an extremal third graph: {count}")
print("L(3) = 5 confirmed" if count == 0 else "DECOMPOSITION EXISTS: L(3) > 5")
