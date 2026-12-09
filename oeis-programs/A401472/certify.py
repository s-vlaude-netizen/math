#!/usr/bin/env python3
"""certify.py  --circuits FILE  N:TARGET[:enc] ...     certificates for A401472 (Erdos problem 795).

For every spec N:TARGET it builds the CNF F(N, TARGET) = "there is a set A, A subset of {2..N}, |A| >= TARGET, containing no circuit of FILE
and all primes p > N/2" and decides it with CaDiCaL 2.1.2:
  * UNSAT  -> an LRAT proof is written, checked by the independent C checker erdos609/lrat_check (must print "s VERIFIED"), then deleted
              (only its size is logged).  UNSAT proves  g(N) < TARGET  provided every clause of the formula is valid:
                - circuit clauses (not all of D): D is a dependent set (two different subsets with equal product); checked exactly for every line of FILE
                  by the function check_circuit below (exact integer products of all 2^|D| subsets);
                - unit clauses for the primes p > N/2: such a prime lies in no multiplicative relation prod(B) = prod(C), B, C disjoint subsets of {2..N}
                  (p | prod(B) forces an element of B divisible by p, i.e. p itself, as 2p > N; the same for C, so p would be in B and C), hence adding it
                  to any dissociated set keeps it dissociated, so an optimal set can be assumed to contain all of them;
                - the cardinality constraint (sequential counter or totalizer from PySAT, enc = seq | tot): tested on satisfiable instances below.
  * SAT    -> the set A read from the model is verified exactly: A subset of {2..N}, |A| >= TARGET and all 2^|A| subset products are distinct
              (exact integers, function dissociated).
Usage example (PySAT needed for the encodings):  python3 certify.py --circuits circuits_snapshot.txt 44:20 44:19 45:20:tot
Output: one line per spec, appended to the file given by --log (default: stdout only).
"""
import sys, os, subprocess, time, argparse, tempfile

CADICAL = os.environ.get('CADICAL', '/home/user/lean-4.36.0-linux/bin/cadical')
LRATCHECK = os.environ.get('LRATCHECK', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'erdos609', 'lrat_check'))
from pysat.card import CardEnc, EncType


def primes_upto(n):
    return [p for p in range(2, n + 1) if all(p % q for q in range(2, int(p ** 0.5) + 1))]


def dissociated(A):
    """exact: all 2^|A| subset products pairwise distinct"""
    seen = {1}
    for a in A:
        new = [x * a for x in seen]
        for y in new:
            if y in seen:
                return False
        seen.update(new)
    return True


def check_circuit(D):
    """exact: D (list of integers >= 2) is NOT dissociated, i.e. two different subsets have the same product"""
    return not dissociated(D)


def read_circuits(fn):
    out = []
    for line in open(fn):
        c = [int(t) for t in line.split()]
        if c:
            out.append(c)
    return out


def build_cnf(N, target, circuits, enc):
    x = {c: c - 1 for c in range(2, N + 1)}          # variable of the integer c (c in A)
    clauses = [[x[p]] for p in primes_upto(N) if 2 * p > N]
    used = 0
    for D in circuits:
        if max(D) <= N:
            clauses.append([-x[v] for v in D]); used += 1
    et = {'seq': EncType.seqcounter, 'tot': EncType.totalizer}[enc]
    card = CardEnc.atleast(lits=[x[c] for c in range(2, N + 1)], bound=target, top_id=N - 1, encoding=et)
    clauses += card.clauses
    nv = max(abs(l) for cl in clauses for l in cl)
    return clauses, nv, used, x


def write_cnf(fn, clauses, nv):
    with open(fn, 'w') as g:
        g.write('p cnf %d %d\n' % (nv, len(clauses)))
        for cl in clauses:
            g.write(' '.join(map(str, cl)) + ' 0\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--circuits', required=True)
    ap.add_argument('--outdir', default='certs')
    ap.add_argument('--log', default=None)
    ap.add_argument('--skip-circuit-check', action='store_true')
    ap.add_argument('specs', nargs='+', help='N:TARGET or N:TARGET:enc (enc = seq|tot, default seq)')
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)
    circuits = read_circuits(a.circuits)
    if not a.skip_circuit_check:
        t0 = time.time()
        bad = [D for D in circuits if not check_circuit(D)]
        msg = 'circuits in %s: %d, exact check "dependent": %s (%.1fs)' % (a.circuits, len(circuits), 'ALL OK' if not bad else 'FAILED for %s' % bad[:5], time.time() - t0)
        print(msg, flush=True)
        if a.log:
            open(a.log, 'a').write(msg + '\n')
        if bad:
            sys.exit(1)
    for spec in a.specs:
        parts = spec.split(':')
        N, target = int(parts[0]), int(parts[1])
        enc = parts[2] if len(parts) > 2 else 'seq'
        clauses, nv, used, x = build_cnf(N, target, circuits, enc)
        base = os.path.join(a.outdir, 'n%d_t%d_%s' % (N, target, enc))
        write_cnf(base + '.cnf', clauses, nv)
        t0 = time.time()
        # the proof is streamed through a named pipe straight into the LRAT checker (no proof file on disk); for a SAT answer the pipe stays empty
        fifo = base + '.lrat'
        if os.path.exists(fifo):
            os.remove(fifo)
        os.mkfifo(fifo)
        chk = subprocess.Popen([LRATCHECK, base + '.cnf', fifo], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        cmd = [CADICAL, '--lrat', '--no-binary', '--checkproof=0', '-q', base + '.cnf', fifo]
        r = subprocess.run(cmd, capture_output=True, text=True)
        chk_out, chk_err = chk.communicate()
        os.remove(fifo)
        wall = time.time() - t0
        out = r.stdout
        if 's UNSATISFIABLE' in out:
            verdict = 'VERIFIED' if 's VERIFIED' in chk_out else 'NOT VERIFIED: ' + (chk_out + chk_err)[-200:]
            stat = [l for l in chk_out.splitlines() if 'additions' in l]
            line = 'N=%d target=%d enc=%s circuits_used=%d vars=%d clauses=%d: UNSAT (g(%d) <= %d), LRAT %s [%s; proof streamed to the checker, cadical+check %.1fs]' % (
                N, target, enc, used, nv, len(clauses), N, target - 1, verdict, stat[0] if stat else '', wall)
        elif 's SATISFIABLE' in out:
            model = set()
            for l in out.splitlines():
                if l.startswith('v '):
                    for t in l.split()[1:]:
                        v = int(t)
                        if v > 0:
                            model.add(v)
            A = sorted(c for c in range(2, N + 1) if x[c] in model)
            ok = len(A) >= target and dissociated(A) and all(2 <= c <= N for c in A)
            line = ('N=%d target=%d enc=%s circuits_used=%d: SAT, |A|=%d, A %s dissociated (exact)%s, A=%s [cadical %.1fs]' % (
                N, target, enc, used, len(A), 'IS' if ok else 'is NOT',
                '' if ok else ' -> the circuit list is incomplete for this instance, so this answer proves nothing', A, wall))
        else:
            line = 'N=%d target=%d enc=%s: cadical gave no answer: %s' % (N, target, enc, (out + r.stderr)[-200:])
        print(line, flush=True)
        if a.log:
            open(a.log, 'a').write(line + '\n')


if __name__ == '__main__':
    main()
