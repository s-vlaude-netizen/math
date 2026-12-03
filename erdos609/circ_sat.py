"""Circulant k-colourings of K_N (the colour of {x, y} depends only on +-(x-y) mod N) with no monochromatic odd cycle of length <= L  (SAT, walk encoding).
Unknowns: colour of each difference class d = 1..(N-1)/2 (N odd), one Boolean per (class, colour).  W[c][l][e] = "there is a walk of length l from 0 to e in colour c" (only the implications
class colour => W1, W_l(d) & colour(e-d) = c => W_{l+1}(e)), unit clauses forbid W_l(0) for odd l <= L.  A closed walk of odd length <= L exists iff an odd cycle of length <= L does.
Every circulant colouring of K_N with N >= 2^k+1 gives a k-colouring of K_{2^k+1} (restrict to 2^k+1 vertices), so SAT with N = 2^k+1 (or larger) and L = 2j+1 proves L(k) >= 2j+3.
Symmetry breaking: the colour of class 1 is 0.
usage: python circ_sat.py N k L [solver] [--out FILE]"""
import sys, time, itertools
from pysat.solvers import Solver

N = int(sys.argv[1]); k = int(sys.argv[2]); L = int(sys.argv[3])
solver = sys.argv[4] if len(sys.argv) > 4 and not sys.argv[4].startswith("--") else "cadical153"
out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None
assert N % 2 == 1
H = (N - 1) // 2
cnt = 0
def new():
    global cnt; cnt += 1; return cnt
X = {(d, c): new() for d in range(1, H + 1) for c in range(k)}
def x(e, c):                                           # colour of difference e (mod N, nonzero)
    e %= N
    return X[(min(e, N - e), c)]
cl = []
for d in range(1, H + 1):
    cl.append([X[(d, c)] for c in range(k)])
    for c1, c2 in itertools.combinations(range(k), 2): cl.append([-X[(d, c1)], -X[(d, c2)]])
cl.append([X[(1, 0)]])
W = {}
def w(c, l, e):
    key = (c, l, e)
    if key not in W: W[key] = new()
    return W[key]
for c in range(k):
    for e in range(1, N): cl.append([-x(e, c), w(c, 1, e)])
    for l in range(1, L):
        for d in range(N):
            for e in range(N):
                if e == d: continue
                cl.append([-w(c, l, d), -x(e - d, c), w(c, l + 1, e)])    # w(c,1,0) never used: walks of length 1 end at e != 0
    for l in range(3, L + 1, 2): cl.append([-w(c, l, 0)])
# note: w(c, 1, 0) is unconstrained; it is only used as a premise (d = 0 start), which is correct since the walk starts at 0 with length 0
print(f"N = {N}, k = {k}, L = {L}: {cnt} variables, {len(cl)} clauses", flush=True)
t0 = time.time()
with Solver(name=solver, bootstrap_with=cl) as s:
    res = s.solve()
    print(("SAT" if res else "UNSAT"), f"({time.time() - t0:.1f} s)", flush=True)
    if res:
        m = set(v for v in s.get_model() if v > 0)
        col = {d: next(c for c in range(k) if X[(d, c)] in m) for d in range(1, H + 1)}
        print("colours of the difference classes 1.." + str(H) + ":", "".join(map(str, (col[d] for d in range(1, H + 1)))))
        if out:
            with open(out, "w") as f:
                for i in range(N):
                    f.write("".join("." if i == jx else str(col[min((i - jx) % N, (jx - i) % N)]) for jx in range(N)) + "\n")
            print("colouring written to", out, "(check with verify_colouring.py)")
