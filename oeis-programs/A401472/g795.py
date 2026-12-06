#!/usr/bin/env python3
"""A401472 (Erdos problem 795): g(n) = max |A|, A a subset of {2..n} whose 2^|A| subset products are pairwise distinct ("dissociated").
CEGAR: SAT (cadical) with a cardinality constraint, circuits (minimal multiplicative relations) found by ./circ are added as clauses.
Usage: g795.py N_FROM N_TO [G_START]   computes g(n) for n = N_FROM..N_TO assuming g(N_FROM-1) = G_START (default: from the start, g(1)=0).
Each step decides  g(n) >= g(n-1)+1 ?   (g(n) in {g(n-1), g(n-1)+1} because removing n from an optimal set containing n leaves a set in {2..n-1}).
"""
import subprocess, sys, os, random, time, itertools

CADICAL = '/home/user/lean-4.36.0-linux/bin/cadical'

def primes_upto(n):
    return [p for p in range(2, n + 1) if all(p % q for q in range(2, int(p ** 0.5) + 1))]

def is_dissociated(A):
    """exact check: all subset products distinct"""
    seen = {1}
    for a in A:
        new = [x * a for x in seen]
        for y in new:
            if y in seen:
                return False
        seen.update(new)
    return True

def atleast_clauses(lits, k, nextvar):
    """clauses for 'at least k of lits are true'  (sequential counter on the negations: at most len-k false); returns (clauses, nextvar)"""
    m = len(lits)
    if k <= 0:
        return [], nextvar
    if k > m:
        return [[]], nextvar        # unsatisfiable
    kk = m - k                      # at most kk of the negated literals true
    neg = [-l for l in lits]
    cl = []
    if kk == 0:
        return [[-l] for l in neg], nextvar
    if kk >= m:
        return [], nextvar
    s = {}
    for i in range(1, m):
        for j in range(1, kk + 1):
            s[(i, j)] = nextvar; nextvar += 1
    cl.append([-neg[0], s[(1, 1)]])
    for j in range(2, kk + 1):
        cl.append([-s[(1, j)]])
    for i in range(2, m):
        cl.append([-neg[i - 1], s[(i, 1)]])
        cl.append([-s[(i - 1, 1)], s[(i, 1)]])
        for j in range(2, kk + 1):
            cl.append([-neg[i - 1], -s[(i - 1, j - 1)], s[(i, j)]])
            cl.append([-s[(i - 1, j)], s[(i, j)]])
        cl.append([-neg[i - 1], -s[(i - 1, kk)]])
    cl.append([-neg[m - 1], -s[(m - 1, kk)]])
    return cl, nextvar

def run_cadical(clauses, nvars, proof=None, timeout=None):
    fn = '/tmp/g795_%d.cnf' % os.getpid()
    with open(fn, 'w') as f:
        f.write('p cnf %d %d\n' % (nvars, len(clauses)))
        for c in clauses:
            f.write(' '.join(map(str, c)) + ' 0\n')
    cmd = [CADICAL, '-q', fn]
    if proof:
        cmd += [proof]
    r = subprocess.run(cmd, capture_output=True, text=True)
    sat = None; model = set()
    for line in r.stdout.splitlines():
        if line.startswith('s '):
            sat = ('UNSAT' not in line)
        elif line.startswith('v '):
            for t in line[2:].split():
                v = int(t)
                if v > 0:
                    model.add(v)
    return sat, model

def decide(n, target, circuits, stats, restarts=4, verbose=True, proof=None):
    """is there a dissociated A in {2..n} with |A| >= target?  returns (True, A) or (False, None); 'circuits' (a set of frozensets) is extended in place"""
    free = [p for p in primes_upto(n) if 2 * p > n]
    cand = [c for c in range(2, n + 1) if c not in set(free)]
    idx = {c: i + 1 for i, c in enumerate(cand)}
    need = target - len(free)
    while True:
        clauses = []
        for circ in circuits:
            if all(c in idx for c in circ):
                clauses.append([-idx[c] for c in circ])
        nv = len(cand)
        card, nv = atleast_clauses([idx[c] for c in cand], need, nv + 1) if need > 0 else ([], nv + 1)
        nv -= 1
        clauses += card
        stats['solves'] += 1
        sat, model = run_cadical(clauses, max(nv, 1))
        if not sat:
            if proof:
                run_cadical(clauses, max(nv, 1), proof=proof)
            return False, None
        A = [c for c in cand if idx[c] in model]
        # all circuits among the chosen A (free primes can never be in a circuit)
        r = subprocess.run(['./circ', str(random.randrange(1 << 30)), str(restarts)] + [str(a) for a in A], capture_output=True, text=True)
        out = r.stdout.split('\n')
        if out[0].strip() == 'OK':
            full = sorted(A + free)
            assert is_dissociated(full), 'internal error: circ said OK but set is dependent'
            return True, full
        new = 0
        for line in out:
            if line.startswith('C '):
                circ = frozenset(int(x) for x in line.split()[1:])
                prod_ok = True
                if circ not in circuits:
                    circuits.add(circ); new += 1
        stats['circuits'] = len(circuits)
        assert new > 0, 'no new circuit found'

def main():
    n0, n1 = int(sys.argv[1]), int(sys.argv[2])
    g = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    circuits = set()
    # circuits of the full integer range are valid for every n' >= max(circuit); keep them all (filtered by idx membership in decide)
    for n in range(n0, n1 + 1):
        t0 = time.time(); stats = {'solves': 0, 'circuits': len(circuits)}
        if n == 1:
            g = 0; res = 'g=0'; print('n=1 g=0', flush=True); continue
        ok, A = decide(n, g + 1, circuits, stats)
        if ok:
            g += 1
        print('n=%d g=%d %s solves=%d circuits=%d wall=%.1fs %s' % (n, g, 'UP  ' if ok else 'same', stats['solves'], len(circuits), time.time() - t0, A if ok else ''), flush=True)

if __name__ == '__main__':
    main()
