"""Certificate for one cube of the third encoding, cube_mitm.py (meet-in-the-middle walks, no symmetry clauses): write the CNF in DIMACS format, solve it with proof logging
(CaDiCaL 1.5.3 through python-sat), write the DRUP proof; then check it as for the cubes of build() (cube_proof.py):
    ./drup_check cube_mitm_IDX.cnf cube_mitm_IDX.drup        or        ./drup2lrat cube_mitm_IDX.cnf cube_mitm_IDX.drup | ./lrat_check cube_mitm_IDX.cnf -
usage: python cube_mitm_proof.py IDX [--dir DIR] [--solver cadical153] [--k 4] [--N 17] [--M 9]"""
import argparse, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cube_mitm as mm
import oddcycle_c9_cubes as cc            # only for the list of profiles (re-derived independently by check_profiles.py)
from pysat.solvers import Solver

ap = argparse.ArgumentParser()
ap.add_argument("idx", type=int); ap.add_argument("--dir", default="."); ap.add_argument("--solver", default="cadical153")
ap.add_argument("--k", type=int, default=4); ap.add_argument("--N", type=int, default=17); ap.add_argument("--M", type=int, default=9)
a = ap.parse_args()
k, N, M = a.k, a.N, a.M
cc.configure(k, N, M)
profile = cc.profiles()[a.idx]
t0 = time.time()
cl, var, top = mm.mitm_cnf(profile, k, N, M, pigeon=True)
nvars = max(abs(l) for c in cl for l in c)
base = os.path.join(a.dir, f"cube_mitm_{a.idx}")
with open(base + ".cnf", "w") as f:
    f.write(f"p cnf {nvars} {len(cl)}\n")
    for c in cl: f.write(" ".join(map(str, c)) + " 0\n")
print(f"cube {a.idx} profile {profile}: {nvars} variables, {len(cl)} clauses written to {base}.cnf ({time.time() - t0:.1f} s)", flush=True)
with Solver(name=a.solver, bootstrap_with=cl, with_proof=True) as s:
    res = s.solve()
    print(f"cube {a.idx}: {'SAT' if res else 'UNSAT'} with {a.solver} ({time.time() - t0:.1f} s)", flush=True)
    if res is False:
        proof = s.get_proof()
        with open(base + ".drup", "w") as out:
            for line in proof: out.write(line + "\n")
        print(f"cube {a.idx}: proof of {len(proof)} lines written to {base}.drup ({time.time() - t0:.1f} s)", flush=True)
