"""Independent specification of the cube instances of oddcycle_c9_cubes.py (L4_PROOF.md, section 2, steps 6-7), written separately from build():
  * `violations(assign, profile, k, N, M)`: an oracle that decides, by direct computation (no SAT), which requirements of the instance a colouring violates;
  * `explicit_cnf(profile, k, N, M)`: a second CNF for the same instance with no auxiliary walk variables: the odd cycles of length <= M-2 are written out explicitly
    (lengths 3 and 5 eagerly; 7 and longer lazily by `refine`), the cardinality constraints use a different encoding (totalizer, not sequential counter) and the symmetry clauses are absent.

The instance (k colours, N vertices, M = odd girth sought, L = M - 2): vertex i < M has label i, the other vertices carry the remaining labels in ascending order (profile[a] - 1 extra vertices with label a);
(1) every pair has exactly one colour;
(2) the cycle pairs (i, i + 1 mod M) have colour 0;
(3) a pair whose labels are not adjacent in C_M (chords of the cycle, equal labels, ...) does not have colour 0;
(4) in every colour 1..k-1 there is no odd cycle of length <= L;
(5) colour 0 has at least ceil(C(N, 2) / k) pairs and every colour 1..k-1 at most N - 1 + floor((N - M + 2)^2 / 4) pairs;
(6) for j = 1..k-1: every set of 2^j + 1 vertices uses more than j colours (consequence of L(j) <= M - 2; it is implied by (1)-(5), so it never changes the set of solutions).
"""
import itertools
from collections import deque


def labels(profile):
    M = len(profile)
    lab = list(range(M))
    for a in range(M):
        lab += [a] * (profile[a] - 1)
    return lab


def constants(k, N, M):
    return {"L": M - 2, "CAP": N - 1 + (N - M + 2) ** 2 // 4, "MINE": -(-(N * (N - 1) // 2) // k), "AMAX": 2 ** (k - 1)}


def shortest_odd_cycle(edges, N, want_cycle=False):
    """length of the shortest odd cycle of the graph (BFS from every root in the bipartite double cover; 10**9 if bipartite).
    With want_cycle: also the vertex list of one shortest odd cycle (the shortest odd closed walk is always a simple cycle)."""
    adj = [[] for _ in range(N)]
    for (u, v) in edges:
        adj[u].append(v); adj[v].append(u)
    best, cyc = 10 ** 9, None
    for r in range(N):
        dist = {(r, 0): 0}; par = {(r, 0): None}; q = deque([(r, 0)])
        while q:
            (u, p) = q.popleft()
            for v in adj[u]:
                s = (v, 1 - p)
                if s not in dist:
                    dist[s] = dist[(u, p)] + 1; par[s] = (u, p); q.append(s)
        if (r, 1) in dist and dist[(r, 1)] < best:
            best = dist[(r, 1)]
            if want_cycle:
                walk = []; s = (r, 1)
                while s is not None:
                    walk.append(s[0]); s = par[s]
                cyc = walk[:-1]          # closed walk r ... r without repeating the end point
    return (best, cyc) if want_cycle else best


def has_clique(adjmask, N, size):
    """is there a clique with `size` vertices in the graph given by bit masks"""
    def rec(cand, need):
        if need == 0: return True
        if bin(cand).count("1") < need: return False
        while cand:
            v = cand.bit_length() - 1
            cand &= ~(1 << v)
            if rec(cand & adjmask[v], need - 1): return True
            if bin(cand).count("1") < need: return False
        return False
    return rec((1 << N) - 1, size)


def violations(assign, profile, k, N, M):
    """assign: {(u, v) with u < v: iterable of colours}; returns the set of violated requirement names."""
    lab = labels(profile)
    assert len(lab) == N
    const = constants(k, N, M)
    bad = set()
    col = {}
    for (u, v) in itertools.combinations(range(N), 2):
        cs = set(assign[(u, v)])
        if len(cs) != 1: bad.add("one colour per pair")
        else: col[(u, v)] = next(iter(cs))
    for i in range(M):
        e = tuple(sorted((i, (i + 1) % M)))
        if e in col and col[e] != 0: bad.add("cycle pair of colour 0")
    for (u, v), c in col.items():
        if c == 0 and (lab[u] - lab[v]) % M not in (1, M - 1): bad.add("colour 0 only on adjacent labels")
    for c in range(1, k):
        edges = [e for e, cc_ in col.items() if cc_ == c]
        if shortest_odd_cycle(edges, N) <= const["L"]: bad.add("odd cycle of length <= L in a colour 1..k-1")
        if len(edges) > const["CAP"]: bad.add("at most CAP pairs of colours 1..k-1")
    if sum(1 for c in col.values() if c == 0) < const["MINE"]: bad.add("at least MINE pairs of colour 0")
    for j in range(1, k):
        for J in itertools.combinations(range(k), j):
            adjmask = [0] * N
            for (u, v), c in col.items():
                if c in J: adjmask[u] |= 1 << v; adjmask[v] |= 1 << u
            if has_clique(adjmask, N, 2 ** j + 1): bad.add("2^j + 1 vertices with only j colours")
    return bad


def odd_cycles(N, ell):
    """all cycles of length ell in K_N, each once, as vertex tuples (smallest vertex first, second vertex < last vertex)"""
    for S in itertools.combinations(range(N), ell):
        first, rest = S[0], S[1:]
        for perm in itertools.permutations(rest):
            if perm[0] < perm[-1]:
                yield (first,) + perm


def explicit_cnf(profile, k, N, M, eager_up_to=5, pigeon=False):
    """returns (clauses, var, top) where var(u, v, c) is the variable 'pair {u, v} has colour c' (layout: pairs in lexicographic order, colours innermost).
    With pigeon=True the implied clauses of requirement (6) are added: for j = 1..k-1, every set of 2^j + 1 vertices and every set J of j colours, some pair of the set has a colour outside J (they do not change the solutions, but make the solver faster)."""
    from pysat.card import CardEnc, EncType
    lab = labels(profile)
    const = constants(k, N, M)
    pid = {e: i for i, e in enumerate(itertools.combinations(range(N), 2))}
    def var(u, v, c):
        if u > v: u, v = v, u
        return 1 + pid[(u, v)] * k + c
    cl = []
    for (u, v) in pid:
        cl.append([var(u, v, c) for c in range(k)])
        for c1, c2 in itertools.combinations(range(k), 2): cl.append([-var(u, v, c1), -var(u, v, c2)])
    for i in range(M): cl.append([var(i, (i + 1) % M, 0)])
    for (u, v) in pid:
        if (lab[u] - lab[v]) % M not in (1, M - 1): cl.append([-var(u, v, 0)])
    for ell in range(3, min(const["L"], eager_up_to) + 1, 2):
        for cyc in odd_cycles(N, ell):
            for c in range(1, k):
                cl.append([-var(cyc[t], cyc[(t + 1) % ell], c) for t in range(ell)])
    top = len(pid) * k
    enc = CardEnc.atleast(lits=[var(u, v, 0) for (u, v) in pid], bound=const["MINE"], top_id=top, encoding=EncType.totalizer)
    cl.extend(enc.clauses); top = max(top, enc.nv)
    for c in range(1, k):
        enc = CardEnc.atmost(lits=[var(u, v, c) for (u, v) in pid], bound=const["CAP"], top_id=top, encoding=EncType.totalizer)
        cl.extend(enc.clauses); top = max(top, enc.nv)
    if pigeon:
        for j in range(1, k):
            for S in itertools.combinations(range(N), 2 ** j + 1):
                prs = list(itertools.combinations(S, 2))
                for J in itertools.combinations(range(k), j):
                    out = [c for c in range(k) if c not in J]
                    cl.append([var(u, v, c) for (u, v) in prs for c in out])
    return cl, var, top


def refine(model_true, var, k, N, M, solver):
    """given a model (set of true variables) of the lazily refined CNF, adds to `solver` the clauses of the shortest odd cycles of length <= M - 2 in colours 1..k-1 (for every colour: the cycle clause holds for all of them);
    returns the number of cycles found (0: the model has no odd cycle of length <= M - 2 in any colour 1..k-1)"""
    L = M - 2
    found = 0
    for c in range(1, k):
        edges = [(u, v) for (u, v) in itertools.combinations(range(N), 2) if var(u, v, c) in model_true]
        g, cyc = shortest_odd_cycle(edges, N, want_cycle=True)
        if g <= L:
            found += 1
            for c2 in range(1, k):
                solver.add_clause([-var(cyc[t], cyc[(t + 1) % len(cyc)], c2) for t in range(len(cyc))])
    return found
