"""Audit of the lemma CNF of L4_PROOF.md, step 5 (lemma_hom_cegar.py, certified final CNF results/lemma_hom_cegar_final.cnf.gz).  The script lemma_hom_cegar.py is NOT modified or imported as a module:
its source up to the first solver call is executed (with --selftest to omit the symmetry clauses) to obtain the clause lists, so the tests apply to exactly the code that produced the certified CNF.

 1. the clauses regenerated from the current source equal the first clauses of the shipped final CNF (so the certificate refers to this code);
 2. the base clauses (induced 9-cycle on 0..8, walk encoding of odd girth >= 9, at least 34 edges; symmetry clauses excluded) against an oracle that works by direct computation:
    for graphs around valid graphs (subgraphs of pullbacks of C_9 with >= 34 edges and the cycle), all completions of f freed pairs, and for random graphs, the clauses (edge variables as assumptions) must be satisfiable exactly if the oracle accepts;
 3. the symmetry clauses (lex-leader for the 28 swaps of outside vertices, the rotation and the reflection of the cycle) against the definition E <=lex g(E) for each generator g;
 4. every blocking clause of the shipped CNF is the complement of the pullback of a labelling phi of the 17 vertices that is the identity on the cycle vertices:
    the edge variables of the clause are exactly the pairs (not both on the cycle) whose labels are not adjacent in C_9.  Then the clause says "G has an edge outside the pullback of phi", which every graph without a homomorphism to C_9
    that is the identity on the cycle must satisfy, so the clauses cannot remove a counterexample of the lemma.
usage: python test_lemma_cnf.py [--samples N] [--seed S] [--quick] [--skip-shipped]"""
import sys, os, gzip, itertools, random, argparse, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cube_spec as sp
from pysat.solvers import Solver

ap = argparse.ArgumentParser()
ap.add_argument("--samples", type=int, default=400); ap.add_argument("--seed", type=int, default=1); ap.add_argument("--quick", action="store_true")
ap.add_argument("--skip-shipped", action="store_true", help="do not require the shipped final CNF to start with the clauses the source generates (for mutation testing of the source)")
a = ap.parse_args()
N, C = 17, 9
SRC = open(os.path.join(HERE, "lemma_hom_cegar.py")).read()
MARK = 'print(f"G-solver:'

def generate(selftest):
    code = SRC[:SRC.index(MARK)]
    saved = sys.argv
    sys.argv = ["lemma_hom_cegar.py", "--min", "34"] + (["--selftest"] if selftest else [])
    ns = {"__name__": "lemma_source"}
    try: exec(compile(code, "lemma_hom_cegar.py", "exec"), ns)
    finally: sys.argv = saved
    return ns

failures = 0
ns_sym, ns_base = generate(False), generate(True)
cl_sym, cl_base = ns_sym["cl"], ns_base["cl"]
eid = ns_base["eid"]                                  # pair -> variable 1..136
pairs = list(eid)
assert [eid[p] for p in pairs] == list(range(1, 137))
assert cl_sym[:len(cl_base)] == cl_base
sym_clauses = cl_sym[len(cl_base):]

print("== 1. the shipped final CNF extends the clauses of the current source", flush=True)
shipped = []
with gzip.open(os.path.join(HERE, "results", "lemma_hom_cegar_final.cnf.gz"), "rt") as f:
    hdr = f.readline().split()
    for line in f:
        lits = [int(t) for t in line.split()]
        assert lits[-1] == 0
        shipped.append(lits[:-1])
assert int(hdr[3]) == len(shipped)
same = shipped[:len(cl_sym)] == cl_sym
print(f"  header: {hdr[2]} variables, {hdr[3]} clauses; the source generates {len(cl_sym)} clauses ({len(cl_base)} base + {len(sym_clauses)} symmetry), {ns_sym['nxt'] - 1} variables; first {len(cl_sym)} shipped clauses identical: {same}")
if not same and not a.skip_shipped: failures += 1
blocks = shipped[len(cl_sym):]

if a.skip_shipped:
    print("== 4. structure of the blocking clauses: skipped (--skip-shipped; the blocking clauses are the shipped clauses after the generated ones, so this part depends on the generated clause count)", flush=True)
else:
    print("== 4. structure of the blocking clauses", flush=True)
    bad = 0
    for t, lits in enumerate(blocks):
        ok = all(l > 0 and l <= 136 for l in lits)
        if ok:
            S = set(pairs[l - 1] for l in lits)
            phi = list(range(C)) + [None] * (N - C)
            for v in range(C, N):
                A = sorted(i for i in range(C) if (i, v) not in S)           # cycle vertices NOT in the clause: the two neighbours of phi(v) in C_9
                if len(A) == 2 and (A[1] - A[0]) % C in (2, C - 2):
                    phi[v] = (A[0] + 1) % C if (A[1] - A[0]) % C == 2 else (A[1] + 1) % C
                else: ok = False; break
            if ok:
                want = set((u, v) for (u, v) in pairs if not (u < C and v < C) and (phi[u] - phi[v]) % C not in (1, C - 1))
                ok = (want == S) and len(set(lits)) == len(lits)
        if not ok:
            bad += 1
            if bad <= 3: print("  clause", t, "is not the complement of a pullback of a labelling that is the identity on the cycle:", lits[:12])
    print(f"  {len(blocks)} blocking clauses, {len(blocks) - bad} of the form 'some edge outside the pullback of a labelling phi, identity on the cycle', {bad} not")
    failures += bad


def oracle(edges):
    """graph (set of pairs) satisfies: 0..8 induced 9-cycle, no odd cycle of length <= 7, >= 34 edges"""
    for (u, v) in itertools.combinations(range(C), 2):
        adj = (v == u + 1) or (u == 0 and v == C - 1)
        if ((u, v) in edges) != adj: return False
    if len(edges) < 34: return False
    return sp.shortest_odd_cycle(list(edges), N) > 7

def pullback(phi):
    return set((u, v) for (u, v) in pairs if (phi[u] - phi[v]) % C in (1, C - 1))

rng = random.Random(a.seed)
print("== 2. base clauses against the oracle", flush=True)
S_base = Solver(name="cadical153", bootstrap_with=cl_base)
def verdict(edges):
    o = oracle(edges)
    r = S_base.solve(assumptions=[eid[p] if p in edges else -eid[p] for p in pairs])
    return o, r
seeds = []
while len(seeds) < 12:                                 # valid graphs: cycle + subgraph of the pullback of a random labelling, >= 34 edges
    phi = list(range(C)) + [rng.choice([0, 1, 2, rng.randrange(C)]) for _ in range(N - C)]
    P = pullback(phi)
    if len(P) < 34: continue
    cyc = set((i, i + 1) for i in range(C - 1)) | {(0, C - 1)}
    rest = [e for e in P if e not in cyc]
    keep = rng.randint(34 - len(cyc), len(rest))
    E = cyc | set(rng.sample(rest, keep))
    seeds.append(E)
nvalid = nsamples = bad = 0
plan = (20, 4) if a.quick else (80, 6)
cat_cyc = [e for e in pairs if e[0] < C and e[1] < C]
for _ in range(plan[0]):
    base = rng.choice(seeds)
    free = []
    while len(free) < plan[1]:
        r = rng.random()
        e = rng.choice(cat_cyc) if r < 0.2 else rng.choice(sorted(base)) if r < 0.5 else rng.choice(pairs)
        if e not in free: free.append(e)
    for bits in itertools.product([False, True], repeat=plan[1]):
        E = set(base)
        for e, b in zip(free, bits):
            if b: E.add(e)
            else: E.discard(e)
        o, r = verdict(E)
        nsamples += 1; nvalid += o
        if o != r:
            bad += 1
            if bad <= 5: print("  MISMATCH: oracle", o, "clauses", r, "edges", len(E))
print(f"  cells: {nsamples} graphs around valid graphs, {nvalid} valid; mismatches {bad}", flush=True)
failures += bad
bad = nsamples = nvalid = 0
for it in range(a.samples // (4 if a.quick else 1)):
    if it % 3 == 0:                                    # random sparse graph plus the cycle
        p = rng.choice([0.05, 0.1, 0.15, 0.25])
        E = set(e for e in pairs if not (e[0] < C and e[1] < C) and rng.random() < p) | (set((i, i + 1) for i in range(C - 1)) | {(0, C - 1)})
    elif it % 3 == 1:                                  # dense subgraph of a pullback plus a few extra edges
        phi = list(range(C)) + [rng.choice([0, 1, rng.randrange(C)]) for _ in range(N - C)]
        E = set(e for e in pullback(phi) if rng.random() < 0.95)
        E |= set(rng.sample(pairs, rng.choice([0, 1, 2])))
    else:                                              # valid graph with one or two random edits
        E = set(rng.choice(seeds))
        for _ in range(rng.choice([1, 2])):
            e = rng.choice(pairs)
            E ^= {e}
    o, r = verdict(E)
    nsamples += 1; nvalid += o
    if o != r:
        bad += 1
        if bad <= 5: print("  MISMATCH: oracle", o, "clauses", r, "edges", len(E))
print(f"  random graphs: {nsamples} graphs, {nvalid} valid; mismatches {bad}", flush=True)
failures += bad
S_base.delete()

print("== 3. symmetry clauses against the definition (E <=lex g(E) for every generator g)", flush=True)
gens = []
for i, j in itertools.combinations(range(C, N), 2):
    s = list(range(N)); s[i], s[j] = j, i; gens.append(s)
s = list(range(N))
for i in range(C): s[i] = (i + 1) % C
gens.append(s)
s = list(range(N))
for i in range(C): s[i] = (-i) % C
gens.append(s)
idx = {p: t for t, p in enumerate(pairs)}
def act(bits, sigma): return [bits[idx[(min(sigma[u], sigma[v]), max(sigma[u], sigma[v]))]] for (u, v) in pairs]
S_sym = Solver(name="cadical153", bootstrap_with=sym_clauses)
bad = acc = rej = 0
for it in range(a.samples):
    bits = [rng.random() < rng.choice([0.2, 0.4, 0.6]) for _ in pairs]
    if it % 2 == 1:                                    # descent to a local minimum for all generators
        for _ in range(10 ** 4):
            moved = False
            for g in gens:
                G = act(bits, g)
                if G < bits: bits = G; moved = True
            if not moved: break
    o = all(bits <= act(bits, g) for g in gens)
    r = S_sym.solve(assumptions=[eid[p] if bits[idx[p]] else -eid[p] for p in pairs])
    acc += o; rej += (not o)
    if o != r:
        bad += 1
        if bad <= 5: print("  MISMATCH: oracle", o, "clauses", r)
print(f"  {len(gens)} generators, {len(sym_clauses)} clauses; {a.samples} graphs: {acc} satisfy E <= g(E) for all generators, {rej} violate one; mismatches {bad}")
failures += bad
# leave-one-out: descent to a local minimum for all generators EXCEPT g (so the graph typically violates only g); the clauses must reject it exactly if it violates g.
# A clause family of one generator that is missing or weakened is noticed here, and nowhere else (the graphs of the first part violate many generators at once).
bad = nviol = nloo = 0
for gi in range(len(gens)):
    others = [g for k, g in enumerate(gens) if k != gi]
    for rep in range(4 if a.quick else 16):
        bits = [rng.random() < rng.choice([0.2, 0.4, 0.6]) for _ in pairs]
        for attempt in range(2):                       # second attempt: apply g (violates g if the first descent satisfied g, for the involutions) and descend again
            for _ in range(10 ** 4):
                moved = False
                for g in others:
                    G = act(bits, g)
                    if G < bits: bits = G; moved = True
                if not moved: break
            if attempt == 1 or not (bits <= act(bits, gens[gi])): break
            bits = act(bits, gens[gi])
        o = all(bits <= act(bits, g) for g in gens)
        r = S_sym.solve(assumptions=[eid[p] if bits[idx[p]] else -eid[p] for p in pairs])
        nloo += 1; nviol += (not o)
        if o != r:
            bad += 1
            if bad <= 5: print("  MISMATCH (leave-one-out, generator", gi, "): oracle", o, "clauses", r)
print(f"  leave-one-out: {nloo} graphs (local minima for all generators but one), {nviol} violate that generator; mismatches {bad}")
failures += bad
S_sym.delete()
print("ALL CONSISTENT" if failures == 0 else f"{failures} PROBLEMS")
sys.exit(0 if failures == 0 else 1)
