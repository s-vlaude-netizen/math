#!/usr/bin/env python3
"""dump_cnf.py N TARGET CIRCUITS_FILE OUT.cnf : CNF for 'exists dissociated A in {2..N}, |A| >= TARGET' using the circuit clauses of the file
(each line: elements of a dependent set, clause = not all of them), the primes p > N/2 forced true, cardinality by a sequential counter."""
import sys
sys.path.insert(0, '.')
from pysat.card import CardEnc, EncType
N, target, circfile, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4]
def primes_upto(n): return [p for p in range(2, n + 1) if all(p % q for q in range(2, int(p ** 0.5) + 1))]
x = {c: c - 1 for c in range(2, N + 1)}
clauses = []
for p in primes_upto(N):
    if 2 * p > N: clauses.append([x[p]])
ncirc = 0
for line in open(circfile):
    c = [int(t) for t in line.split()]
    if c and max(c) <= N:
        clauses.append([-x[v] for v in c]); ncirc += 1
card = CardEnc.atleast(lits=[x[c] for c in range(2, N + 1)], bound=target, top_id=N - 1, encoding=EncType.seqcounter)
clauses += card.clauses
nv = max(abs(l) for cl in clauses for l in cl)
with open(out, 'w') as g:
    g.write('p cnf %d %d\n' % (nv, len(clauses)))
    for cl in clauses: g.write(' '.join(map(str, cl)) + ' 0\n')
print('N=%d target=%d circuits=%d vars=%d clauses=%d' % (N, target, ncirc, nv, len(clauses)))
