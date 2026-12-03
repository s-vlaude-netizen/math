# brute force: all colourings of the 8 difference classes {+-d} of Z_17 with 4 colours; best odd girth of the worst class
import itertools
N = 17
def odd_girth(S):
    # shortest odd closed walk through 0 in Cay(Z_N, S): BFS on (vertex, parity)
    from collections import deque
    dist = {(0, 0): 0}; q = deque([(0, 0)])
    while q:
        v, p = q.popleft()
        for s in S:
            w = (v + s) % N
            key = (w, 1 - p)
            if key not in dist:
                dist[key] = dist[(v, p)] + 1; q.append(key)
    return dist.get((0, 1), 10**9)
best = 0; bestcol = None; cnt9 = 0
cache = {}
for assign in itertools.product(range(4), repeat=8):
    cls = [[] for _ in range(4)]
    for d, c in zip(range(1, 9), assign):
        cls[c] += [d, -d]
    if any(not s for s in cls): continue        # a colour class may be empty only if the other 3 work: allowed in principle, but then 3 colours on K17 (impossible, 17 > 9)
    g = min(odd_girth(tuple(s)) for s in cls)
    if g > best: best = g; bestcol = assign
    if g >= 9: cnt9 += 1
print("best odd girth over all Z17 circulant 4-colourings (all four classes nonempty):", best, "example", bestcol, "; number with odd girth >= 9:", cnt9)
