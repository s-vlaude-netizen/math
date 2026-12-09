"""SAT version of circ_cover.py: is there a set of k multipliers a (mod N = 2^k+1) such that every nonzero d has a*d in the middle interval I_j for some chosen a?
One Boolean per multiplier class (a in 1..(N-1)/2, only those with a nonempty set S_a), one clause per difference class {d, -d} (some chosen multiplier covers it), at most k chosen (sequential counter).
SAT => explicit k-colouring of K_N (N = 2^k+1) with odd girth >= 2j+3 in every class (L(k) >= 2j+3); UNSAT => no interval-dilate colouring (other colourings are not excluded).
usage: python circ_cover_sat.py k j [solver] [--kk K] [--N N] [--fix1]      (--fix1: N prime, WLOG multiplier 1 is chosen; --kk: number of multipliers if different from k; --N: number of vertices, default 2^k+1, any N >= 2^k+1)"""
import sys, time
import numpy as np
from pysat.solvers import Solver
from pysat.card import CardEnc, EncType

k = int(sys.argv[1]); j = int(sys.argv[2]); solver = sys.argv[3] if len(sys.argv) > 3 and not sys.argv[3].startswith("--") else "cadical153"
kk = int(sys.argv[sys.argv.index("--kk") + 1]) if "--kk" in sys.argv else k
N = int(sys.argv[sys.argv.index("--N") + 1]) if "--N" in sys.argv else 2 ** k + 1      # any N >= 2^k+1 will do: K_N contains K_{2^k+1}
assert N >= 2 ** k + 1
t = np.arange(N, dtype=np.int64)
I = (t * (2 * j + 1) > j * N) & (t * (2 * j + 1) < (j + 1) * N)
H = (N - 1) // 2
d = np.arange(1, H + 1, dtype=np.int64)
cov = {}
for a in range(1, H + 1):
    row = I[(a * d) % N]
    if row.any(): cov[a] = row
var = {a: i + 1 for i, a in enumerate(cov)}
cl = []
for di in range(H):
    cl.append([var[a] for a in cov if cov[a][di]])
    if not cl[-1]: print("a class that no multiplier covers: UNSAT trivially"); sys.exit(0)
if "--fix1" in sys.argv:                                   # N prime: multiplying all multipliers by a unit u permutes the solutions, so WLOG the multiplier 1 is chosen
    cl.append([var[1]])
enc = CardEnc.atmost(lits=list(var.values()), bound=kk, top_id=len(var), encoding=EncType.seqcounter)
cl.extend(enc.clauses)
print(f"N = {N}, odd girth >= {2*j+3}, at most {kk} multipliers among {len(var)} candidates, {len(cl)} clauses", flush=True)
t0 = time.time()
with Solver(name=solver, bootstrap_with=cl) as s:
    res = s.solve()
    print(("SAT" if res else "UNSAT"), f"({time.time()-t0:.1f} s)", flush=True)
    if res:
        m = set(x for x in s.get_model() if x > 0)
        mult = sorted(a for a in var if var[a] in m)
        bad = [dd for dd in range(1, N) if not any(I[(a * dd) % N] for a in mult)]
        print("multipliers:", mult, "; independent check, uncovered d:", len(bad))
