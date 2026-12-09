"""Solve a DIMACS CNF with proof logging and write the proof (DRUP/DRAT text, one clause per line, "d ..." for deletions) to a file, to be checked with drup_check.c.
usage: python prove_cnf.py FILE.cnf PROOF.drup [solver]      (default solver: cadical153; any pysat solver with proof logging: glucose4, maplechrono, lingeling, cadical195, ...)"""
import sys, time
from pysat.formula import CNF
from pysat.solvers import Solver

f = CNF(from_file=sys.argv[1])
name = sys.argv[3] if len(sys.argv) > 3 else "cadical153"
t0 = time.time()
with Solver(name=name, bootstrap_with=f.clauses, with_proof=True) as s:
    res = s.solve()
    print(f"{name}: {'SAT' if res else 'UNSAT'} ({time.time() - t0:.1f} s)", flush=True)
    if res is False:
        proof = s.get_proof()
        with open(sys.argv[2], "w") as out:
            for line in proof: out.write(line + "\n")
        print(f"proof: {len(proof)} lines written to {sys.argv[2]} ({time.time() - t0:.1f} s)", flush=True)
