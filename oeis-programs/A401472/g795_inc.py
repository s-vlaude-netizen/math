#!/usr/bin/env python3
"""A401472 (Erdos problem 795), incremental CEGAR with one persistent SAT solver for all n <= NMAX (pysat, CaDiCaL 1.5.3).
Variables x_c (c = 2..NMAX): c is in the set A.  Clauses: circuits (valid for every n).  Cardinality: totalizer over the negated literals.
For a given n: assume x_c false for c > n, the primes p > n/2 true (WLOG: they lie in no circuit), and 'at least target elements'.
Usage: g795_inc.py N_FROM N_TO NMAX [G_START]     (g(n) in {g(n-1), g(n-1)+1})
"""
import subprocess, sys, random, time, json, os
from pysat.solvers import Cadical153
from pysat.card import ITotalizer

def primes_upto(n):
    return [p for p in range(2, n + 1) if all(p % q for q in range(2, int(p ** 0.5) + 1))]

def is_dissociated(A):
    seen = {1}
    for a in A:
        new = [x * a for x in seen]
        for y in new:
            if y in seen:
                return False
        seen.update(new)
    return True

def main():
    n0, n1, NMAX = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    g = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    circfile = sys.argv[5] if len(sys.argv) > 5 else 'circuits.txt'
    x = {c: c - 1 for c in range(2, NMAX + 1)}
    solver = Cadical153()
    ys = [-x[c] for c in range(2, NMAX + 1)]
    tot = ITotalizer(lits=ys, ubound=len(ys), top_id=NMAX - 1)
    for cl in tot.cnf.clauses:
        solver.add_clause(cl)
    circuits = set()
    # reload circuits from a previous run
    try:
        for line in open(circfile):
            c = frozenset(int(t) for t in line.split())
            if c and max(c) <= NMAX and c not in circuits:
                circuits.add(c); solver.add_clause([-x[v] for v in c])
    except FileNotFoundError:
        pass
    cf = open(circfile, 'a')
    P = primes_upto(NMAX)
    for n in range(n0, n1 + 1):
        t0 = time.time(); solves = 0; newc = 0
        if n == 1:
            print('n=1 g=0', flush=True); continue
        target = g + 1
        free = [p for p in P if 2 * p > n and p <= n]
        K = len(ys) - target
        result = None
        while True:
            assum = [-x[c] for c in range(n + 1, NMAX + 1)] + [x[p] for p in free] + [-tot.rhs[K]]
            solves += 1
            sat = solver.solve(assumptions=assum)
            if not sat:
                result = None; break
            model = solver.get_model()
            ms = set(l for l in model if l > 0)
            A = [c for c in range(2, n + 1) if x[c] in ms]
            Anf = [c for c in A if c not in free]
            r = subprocess.run(['./circ', str(random.randrange(1 << 30)), os.environ.get('CIRC_RESTARTS', '40')] + [str(a) for a in Anf], capture_output=True, text=True)
            out = r.stdout.split('\n')
            if out[0].strip() == 'OK':
                assert is_dissociated(A), 'internal error'
                result = sorted(A); break
            got = 0
            for line in out:
                if line.startswith('C '):
                    c = frozenset(int(t) for t in line.split()[1:])
                    if c not in circuits:
                        assert not is_dissociated(sorted(c)), 'circuit is not dependent'
                        circuits.add(c); got += 1; newc += 1
                        solver.add_clause([-x[v] for v in c])
                        cf.write(' '.join(map(str, sorted(c))) + '\n')
            cf.flush()
            assert got > 0, 'no new circuit'
        if result is not None:
            g += 1
        print('n=%d g=%d %s solves=%d new_circuits=%d total=%d wall=%.1fs %s' % (n, g, 'UP  ' if result else 'same', solves, newc, len(circuits), time.time() - t0, result if result else ''), flush=True)

if __name__ == '__main__':
    main()
