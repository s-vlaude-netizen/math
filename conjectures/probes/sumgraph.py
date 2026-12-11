#!/usr/bin/env python3
"""Probe 5: Hamiltonian paths / cycles in the sum-graph G_S(n):  vertices 1..n, i~j  iff  i+j in S.

Exact decision for small n (backtracking with forced-edge / degree pruning and connectivity), and for larger n a
randomised heuristic (Posa rotations) whose output is an explicit certificate path that is re-verified."""
import sys, random, math, time

def make_set(name, N):
    out = set()
    if name == 'square':   out = {k*k for k in range(1, int(math.isqrt(N)) + 2)}
    elif name == 'cube':   out = {k**3 for k in range(1, int(round(N ** (1/3))) + 3)}
    elif name == 'triangular': out = {k*(k+1)//2 for k in range(1, int(math.isqrt(2*N)) + 3)}
    elif name == 'pentagonal': out = {k*(3*k-1)//2 for k in range(1, int(math.isqrt(N)) + 3)}
    elif name == 'fib':
        a, b = 1, 2
        while a <= N: out.add(a); a, b = b, a + b
    elif name == 'pow2':   out = {2**k for k in range(1, N.bit_length() + 2)}
    elif name == 'prime':
        sieve = bytearray([1]) * (N + 1); sieve[0:2] = b'\x00\x00'
        for i in range(2, int(N ** .5) + 1):
            if sieve[i]: sieve[i*i::i] = bytearray(len(sieve[i*i::i]))
        out = {i for i in range(N + 1) if sieve[i]}
    elif name == 'sq_or_cube':
        out = {k*k for k in range(1, int(math.isqrt(N)) + 2)} | {k**3 for k in range(1, int(round(N ** (1/3))) + 3)}
    else: raise ValueError(name)
    return out

def graph(n, S):
    adj = [[] for _ in range(n + 1)]
    for i in range(1, n + 1):
        for j in range(i + 1, n + 1):
            if i + j in S: adj[i].append(j); adj[j].append(i)
    return adj

def exact_ham_path(n, adj, cycle=False, limit=5_000_000):
    """Backtracking.  Returns path/None/'?' (limit hit)."""
    deg = [len(adj[v]) for v in range(n + 1)]
    if n == 1: return [1]
    if any(deg[v] == 0 for v in range(1, n + 1)): return None
    if sum(1 for v in range(1, n + 1) if deg[v] == 1) > (0 if cycle else 2): return None
    nodes = [0]
    # order starts by degree (try low-degree starts first)
    starts = sorted(range(1, n + 1), key=lambda v: deg[v])
    visited = [False] * (n + 1)
    path = []
    rem_deg = deg[:]            # number of unvisited neighbours
    def connected_rest():
        # unvisited vertices must all be reachable from the path end through unvisited vertices
        end = path[-1]
        seen = {end}; stack = [end]; cnt = 0
        while stack:
            u = stack.pop()
            for w in adj[u]:
                if not visited[w] and w not in seen:
                    seen.add(w); stack.append(w); cnt += 1
        return cnt == n - len(path)
    def rec():
        nodes[0] += 1
        if nodes[0] > limit: raise TimeoutError
        v = path[-1]
        if len(path) == n:
            if not cycle: return True
            return path[0] in adj[v]
        # forced: an unvisited vertex of rem_deg 1 other than adjacent-to-end must be the next/last
        cand = [w for w in adj[v] if not visited[w]]
        # prune: unvisited vertices with no unvisited neighbour and not adjacent to the current end
        dead = 0
        for u in range(1, n + 1):
            if not visited[u]:
                nb = sum(1 for w in adj[u] if not visited[w]) + (1 if v in adj[u] else 0)
                if nb == 0: return False
                if nb == 1: dead += 1
        if dead > (1 if not cycle else 1): 
            # more than one vertex that can only be an endpoint of the remaining path
            if dead > 2: return False
        if not connected_rest(): return False
        cand.sort(key=lambda w: sum(1 for x in adj[w] if not visited[x]))
        for w in cand:
            visited[w] = True; path.append(w)
            if rec(): return True
            path.pop(); visited[w] = False
        return False
    try:
        for s in (starts if not cycle else [1]):
            visited[s] = True; path.append(s)
            if rec(): return list(path)
            path.pop(); visited[s] = False
    except TimeoutError:
        return '?'
    return None

def posa(n, adj, tries=200, seed=1):
    rnd = random.Random(seed)
    for t in range(tries):
        # greedy start: Warnsdorff-ish path, then Posa rotations
        v = min(range(1, n + 1), key=lambda u: (len(adj[u]), rnd.random()))
        path = [v]; inp = {v}
        while True:
            cand = [w for w in adj[path[-1]] if w not in inp]
            if not cand: break
            w = min(cand, key=lambda u: (sum(1 for x in adj[u] if x not in inp), rnd.random()))
            path.append(w); inp.add(w)
        pos = {u: i for i, u in enumerate(path)}
        for it in range(20000):
            if len(path) == n: return path
            end = path[-1]
            outside = [u for u in range(1, n + 1) if u not in inp]
            # extend
            ext = [w for w in adj[end] if w not in inp]
            if ext:
                w = rnd.choice(ext); path.append(w); inp.add(w); pos[w] = len(path) - 1; continue
            # extend at the front
            ext = [w for w in adj[path[0]] if w not in inp]
            if ext:
                w = rnd.choice(ext); path.insert(0, w); inp.add(w); pos = {u: i for i, u in enumerate(path)}; continue
            # rotation at the end: neighbour u of end at position i -> reverse path[i+1:]
            nb = [u for u in adj[end] if u in inp and pos[u] < len(path) - 2]
            if not nb: break
            u = rnd.choice(nb); i = pos[u]
            path[i + 1:] = path[i + 1:][::-1]
            pos = {x: j for j, x in enumerate(path)}
        # restart
    return None

def check_path(n, S, path, cycle=False):
    if sorted(path) != list(range(1, n + 1)): return False
    if any(path[i] + path[i + 1] not in S for i in range(n - 1)): return False
    if cycle and path[0] + path[-1] not in S: return False
    return True

if __name__ == '__main__':
    name = sys.argv[1]; lo = int(sys.argv[2]); hi = int(sys.argv[3])
    S = make_set(name, 2 * hi + 5)
    res = []
    for n in range(lo, hi + 1):
        adj = graph(n, S)
        p = exact_ham_path(n, adj)
        if p == '?':
            p2 = posa(n, adj)
            status = 'P' if p2 and check_path(n, S, p2) else '?'
        elif p is None: status = '.'
        else:
            assert check_path(n, S, p); status = 'P'
        res.append(status)
    print(name, f"n={lo}..{hi}:", ''.join(res))
