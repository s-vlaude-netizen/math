"""Re-solve a DIMACS CNF with several SAT solvers (second opinions for the UNSAT claims of this directory).
usage: python resolve_cnf.py FILE [solver ...]      (default solvers: cadical153 kissat404 glucose4 maplechrono)
Prints one line per solver: result and time.  The files are made by `lemma_hom_cegar.py --dump FILE`."""
import sys, time
from pysat.formula import CNF
from pysat.solvers import Solver

f = CNF(from_file=sys.argv[1])
names = sys.argv[2:] or ["cadical153", "kissat404", "glucose4", "maplechrono"]
print(f"{sys.argv[1]}: {f.nv} variables, {len(f.clauses)} clauses", flush=True)
for name in names:
    t0 = time.time()
    with Solver(name=name, bootstrap_with=f.clauses) as s:
        res = s.solve()
    print(f"{name}: {'SAT' if res else 'UNSAT'} ({time.time() - t0:.1f} s)", flush=True)
