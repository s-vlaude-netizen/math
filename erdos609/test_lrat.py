"""Tests of the two proof tools drup2lrat.c (DRUP -> LRAT) and lrat_check.c (LRAT checker).  Needs python-sat (cadical153 for the proofs) and gcc.
  1. round trips: formulas (pigeonhole, random 3-SAT, the CNF of L(2) <= 5, ...) -> DRUP proof by CaDiCaL -> drup2lrat -> lrat_check, and drup_check on the DRUP proof: all must accept;
  2. a second implementation of the LRAT rules in Python (`ref_check`, straight from the rules in the header of lrat_check.c); it agrees with lrat_check on the verdict AND the failing clause id
     for every one of several thousand mutated proofs (hint dropped / swapped / duplicated / replaced, literal removed / added / flipped, line dropped / duplicated / inserted, deletion inserted, renumbering, truncation);
  3. soundness: for minimally unsatisfiable formulas (pigeonhole) each clause is replaced in turn by a tautology (the formula becomes satisfiable, the ids stay the same): the proof of the original formula
     must be rejected by lrat_check every time; also random garbage proofs for satisfiable formulas;
  4. special cases: contradiction among the unit clauses of the formula, lemma satisfied at the top level, lemma with a repeated literal, deletion of a clause that is the reason of a unit, proof that ends without the empty clause.
usage: python test_lrat.py [--seed S] [--mutants N] [--quick]"""
import argparse, os, random, subprocess, sys, tempfile, itertools
HERE = os.path.dirname(os.path.abspath(__file__))
from pysat.solvers import Solver

ap = argparse.ArgumentParser()
ap.add_argument("--seed", type=int, default=1); ap.add_argument("--mutants", type=int, default=1500); ap.add_argument("--quick", action="store_true")
a = ap.parse_args()
rng = random.Random(a.seed)
TMP = tempfile.mkdtemp(prefix="lrat_test_")
for prog in ("drup_check", "drup2lrat", "lrat_check"):
    src = os.path.join(HERE, prog + ".c")
    exe = os.path.join(TMP, prog)
    subprocess.run(["gcc", "-O2", "-Wall", "-o", exe, src], check=True)
fails = 0

def write_cnf(path, clauses, nv=None):
    nv = nv or max([abs(l) for c in clauses for l in c] + [1])
    with open(path, "w") as f:
        f.write(f"p cnf {nv} {len(clauses)}\n")
        for c in clauses: f.write(" ".join(map(str, c)) + " 0\n")

def drup_proof(clauses):
    with Solver(name="cadical153", bootstrap_with=clauses, with_proof=True) as s:
        assert s.solve() is False
        return list(s.get_proof())

def run(prog, *args, stdin=None):
    r = subprocess.run([os.path.join(TMP, prog), *args], capture_output=True, text=True, input=stdin)
    return r.returncode, r.stdout, r.stderr

def php(n):
    v = lambda p, h: p * n + h + 1
    cl = [[v(p, h) for h in range(n)] for p in range(n + 1)]
    for h in range(n):
        for p in range(n + 1):
            for q in range(p + 1, n + 1): cl.append([-v(p, h), -v(q, h)])
    return cl

def rand3sat(nv, ratio, seed):
    r = random.Random(seed)
    return [[(v if r.random() < 0.5 else -v) for v in r.sample(range(1, nv + 1), 3)] for _ in range(int(ratio * nv))]

def unsat_random3(nv, seed):
    for s in range(seed, seed + 500):
        cl = rand3sat(nv, 5.0, s)
        with Solver(name="cadical153", bootstrap_with=cl) as sv:
            if not sv.solve(): return cl
    raise RuntimeError

def small_cnf_l2():
    """no 2-colouring of K_5 without a monochromatic triangle or 5-cycle: explicit CNF without auxiliary variables"""
    pairs = list(itertools.combinations(range(5), 2)); pid = {p: i for i, p in enumerate(pairs)}
    var = lambda u, v, c: 1 + pid[(min(u, v), max(u, v))] * 2 + c
    cl = [[var(u, v, 0), var(u, v, 1)] for (u, v) in pairs] + [[-var(u, v, 0), -var(u, v, 1)] for (u, v) in pairs]
    for c in range(2):
        for S in itertools.combinations(range(5), 3): cl.append([-var(S[i], S[(i + 1) % 3], c) for i in range(3)])
        for S in itertools.combinations(range(5), 5):
            for perm in itertools.permutations(S[1:]):
                if perm[0] < perm[-1]:
                    cyc = (S[0],) + perm
                    cl.append([-var(cyc[i], cyc[(i + 1) % 5], c) for i in range(5)])
    return cl

# ---------------------------------------------------------------- reference implementation of the LRAT rules
class Bad(Exception): pass

def ref_check(clauses, lines):
    """lines: list of token lists (ints, or the string 'd' in second position).  Returns ('VERIFIED', None) or ('NOT', id of the offending line or None)"""
    db = {i + 1: tuple(dict.fromkeys(c)) for i, c in enumerate(clauses)}
    top = len(clauses)
    nvars = max([abs(l) for c in clauses for l in c] + [1])
    for toks in lines:
        ident = toks[0]
        if len(toks) > 1 and toks[1] == "d":
            for c in toks[2:-1]:
                if c not in db: return ("NOT", c)
                del db[c]
            continue
        if ident <= top: return ("NOT", ident)
        z = toks.index(0, 1)
        lemma = toks[1:z]; hints = toks[z + 1:-1]
        if any(abs(l) > nvars for l in lemma): return ("NOT", ident)
        if any(h < 0 for h in hints): return ("NOT", ident)
        asg = {}
        for l in lemma:
            if asg.get(abs(l)) == (l > 0): return ("NOT", ident)       # the literal is already true: opposite literal in the lemma
            asg[abs(l)] = not (l > 0)
        conflict = False
        for h in hints:
            if conflict or h not in db: return ("NOT", ident)
            vals = [(asg.get(abs(l)) if abs(l) in asg else None) for l in db[h]]
            truth = [None if v is None else (v if l > 0 else (not v)) for l, v in zip(db[h], vals)]
            if any(t is True for t in truth): return ("NOT", ident)
            un = [l for l, t in zip(db[h], truth) if t is None]
            if not un: conflict = True
            elif len(un) == 1: asg[abs(un[0])] = un[0] > 0
            else: return ("NOT", ident)
        if not conflict: return ("NOT", ident)
        db[ident] = tuple(dict.fromkeys(lemma)); top = ident
        if not lemma: return ("VERIFIED", None)
    return ("NOT", None)

def parse_lrat(text):
    out = []
    for ln in text.split("\n"):
        if not ln.strip(): continue
        t = ln.split()
        out.append([int(t[0])] + [("d" if x == "d" else int(x)) for x in t[1:]])
    return out

def fmt(lines): return "".join(" ".join(map(str, l)) + "\n" for l in lines)

def c_check(cnf_path, lrat_text):
    rc, out, err = run("lrat_check", cnf_path, "-", stdin=lrat_text)
    if rc == 2: return ("ERROR", err.strip())
    if "VERIFIED" in out and "NOT" not in out: return ("VERIFIED", None)
    import re
    m = re.search(r"clause id (-?\d+)\)", out)
    return ("NOT", int(m.group(1)) if m else None)

# ---------------------------------------------------------------- 1. round trips
print("== 1. round trips", flush=True)
formulas = {f"php{n}": php(n) for n in (3, 4, 5, 6, 7)}
for s in range(4 if a.quick else 10): formulas[f"random3sat_{35 + 5 * (s % 3)}_{s}"] = unsat_random3(35 + 5 * (s % 3), 100 * s + 1)
formulas["L2_K5"] = small_cnf_l2()
base_cases = {}
for name, cl in formulas.items():
    cnf = os.path.join(TMP, name + ".cnf"); write_cnf(cnf, cl)
    pr = drup_proof(cl)
    drup = os.path.join(TMP, name + ".drup")
    open(drup, "w").write("\n".join(pr) + "\n")
    rc1, o1, e1 = run("drup_check", cnf, drup)
    rc2, o2, e2 = run("drup2lrat", cnf, drup)
    lrat_text = o2
    v3 = c_check(cnf, lrat_text) if rc2 == 0 else ("ERR", e2)
    v4 = ref_check(cl, parse_lrat(lrat_text)) if rc2 == 0 else None
    ok = rc1 == 0 and rc2 == 0 and v3[0] == "VERIFIED" and v4 and v4[0] == "VERIFIED"
    print(f"  {name}: {len(cl)} clauses, proof {len(pr)} lines; drup_check {'accepts' if rc1 == 0 else 'REJECTS'}; converted ({len(lrat_text.splitlines())} lines); lrat_check {v3[0]}; Python reference {v4[0] if v4 else '-'}  {'ok' if ok else 'PROBLEM'}", flush=True)
    if not ok: fails += 1
    else: base_cases[name] = (cl, cnf, parse_lrat(lrat_text))

# ---------------------------------------------------------------- 2. mutants of the proofs: C checker against the Python reference
print("== 2. mutated proofs: lrat_check against the reference", flush=True)
def mutate(lines, cl, r):
    L = [list(l) for l in lines]
    adds = [i for i, l in enumerate(L) if not (len(l) > 1 and l[1] == "d")]
    kind = r.choice(["drop_hint", "swap_hints", "dup_hint", "replace_hint", "drop_lit", "add_lit", "flip_lit", "drop_line", "dup_line", "insert_del", "renumber", "truncate", "bad_final", "shift_ids", "unit_lemma", "neg_hint"])
    if kind in ("drop_hint", "swap_hints", "dup_hint", "replace_hint", "neg_hint"):
        cands = [i for i in adds if L[i].count(0) == 2 and L[i].index(0, 1) < len(L[i]) - 2]
        if not cands: return None, kind
        i = r.choice(cands); z = L[i].index(0, 1); hs = L[i][z + 1:-1]
        if kind == "drop_hint": del hs[r.randrange(len(hs))]
        elif kind == "swap_hints":
            if len(hs) < 2: return None, kind
            p, q = r.sample(range(len(hs)), 2); hs[p], hs[q] = hs[q], hs[p]
        elif kind == "dup_hint": p = r.randrange(len(hs)); hs.insert(r.randrange(len(hs) + 1), hs[p])
        elif kind == "neg_hint": p = r.randrange(len(hs)); hs[p] = -hs[p]
        else: hs[r.randrange(len(hs))] = r.randint(1, L[i][0] + 1)
        L[i] = L[i][:z + 1] + hs + [0]
    elif kind in ("drop_lit", "add_lit", "flip_lit", "unit_lemma"):
        cands = [i for i in adds if L[i].index(0, 1) > 1]
        if kind in ("add_lit",): cands = adds
        if not cands: return None, kind
        i = r.choice(cands); z = L[i].index(0, 1); lits = L[i][1:z]
        nv = max(abs(l) for c in cl for l in c)
        if kind == "drop_lit": del lits[r.randrange(len(lits))]
        elif kind == "add_lit": lits.insert(r.randrange(len(lits) + 1), r.choice([-1, 1]) * r.randint(1, nv))
        elif kind == "flip_lit": p = r.randrange(len(lits)); lits[p] = -lits[p]
        else: lits = lits[:1]
        L[i] = [L[i][0]] + lits + L[i][z:]
    elif kind == "drop_line": del L[r.randrange(len(L))]
    elif kind == "dup_line": i = r.randrange(len(L)); L.insert(i, list(L[i]))
    elif kind == "insert_del":
        i = r.randrange(len(L) + 1); target = r.randint(1, max(l[0] for l in L))
        L.insert(i, [L[max(i - 1, 0)][0] if L else 0, "d", target, 0])
    elif kind == "renumber":
        i = r.choice(adds); L[i][0] += r.choice([-1, 1, 5])
    elif kind == "shift_ids":
        i = r.randrange(len(L)); sh = r.choice([1, 2])
        for j in range(i, len(L)):
            if len(L[j]) > 1 and L[j][1] == "d": L[j] = [L[j][0] + sh, "d"] + [x + sh if x > len(cl) else x for x in L[j][2:-1]] + [0]
            else:
                z = L[j].index(0, 1); L[j] = [L[j][0] + sh] + L[j][1:z + 1] + [h + sh if h > len(cl) else h for h in L[j][z + 1:-1]] + [0]
    elif kind == "truncate": L = L[:r.randrange(len(L))]
    elif kind == "bad_final": L[-1] = [L[-1][0], 1, 0] + L[-1][3:] if len(L[-1]) > 3 else L[-1]
    return L, kind

stats = {}; total_mut = 0; total_dis = 0
for name, (cl, cnf, lines) in base_cases.items():
    if name.startswith("php7") or name.startswith("random3sat_4"): count = a.mutants // 3
    else: count = a.mutants
    if a.quick: count //= 5
    acc = rej = mism = 0
    for _ in range(count):
        m, kind = mutate(lines, cl, rng)
        if m is None: continue
        try: ref = ref_check(cl, m)
        except Exception as e: ref = ("EXC", str(e))
        cres = c_check(cnf, fmt(m))
        if ref[0] == "EXC" or cres[0] == "ERROR": continue                   # malformed syntax: the C checker may refuse to read it, no verdict to compare
        same = (ref == cres) or (ref[0] == cres[0] == "NOT" and (ref[1] == cres[1]))
        if not same:
            mism += 1
            if mism <= 3: print(f"    MISMATCH in {name} ({kind}): reference {ref}, lrat_check {cres}")
        if cres[0] == "VERIFIED": acc += 1
        else: rej += 1
        s = stats.setdefault(kind, [0, 0]); s[0 if cres[0] == "VERIFIED" else 1] += 1
    print(f"  {name}: {acc + rej} mutants, {acc} accepted, {rej} rejected by lrat_check; disagreements with the reference: {mism}", flush=True)
    fails += mism; total_mut += acc + rej; total_dis += mism
print(f"  total: {total_mut} mutated proofs, {total_dis} disagreements between lrat_check and the reference")
print("  by kind (accepted / rejected):", {k: tuple(v) for k, v in sorted(stats.items())})

# ---------------------------------------------------------------- 3. soundness
print("== 3. soundness: proof of F against a satisfiable F' (one clause replaced by a tautology)", flush=True)
for name in ("php4", "php5") if a.quick else ("php4", "php5", "php6"):
    cl, cnf, lines = base_cases[name]
    nsat = naccept = 0
    for j in range(len(cl)):
        cl2 = [list(c) for c in cl]; cl2[j] = [1, -1]
        with Solver(name="cadical153", bootstrap_with=cl2) as sv: sat = sv.solve()
        if not sat: continue
        nsat += 1
        p2 = os.path.join(TMP, "mut.cnf"); write_cnf(p2, cl2)
        res = c_check(p2, fmt(lines))
        if res[0] == "VERIFIED": naccept += 1; print(f"    ACCEPTED although clause {j + 1} was replaced: {name}")
    print(f"  {name}: {nsat} satisfiable variants, proof accepted for {naccept}  {'ok' if naccept == 0 else 'PROBLEM'}")
    fails += naccept
garbage = 0; gtested = 0
for it in range(100 if a.quick else 400):
    nv = rng.randint(4, 12)
    cl = rand3sat(nv, 2.0, rng.randint(0, 10 ** 6))
    with Solver(name="cadical153", bootstrap_with=cl) as sv:
        if not sv.solve(): continue
    p2 = os.path.join(TMP, "g.cnf"); write_cnf(p2, cl, nv)
    lines = []; nid = len(cl)
    for _ in range(rng.randint(1, 12)):
        nid += 1
        lits = [rng.choice([-1, 1]) * rng.randint(1, nv) for _ in range(rng.randint(0, 3))]
        hints = [rng.randint(1, nid - 1) for _ in range(rng.randint(0, 8))]
        lines.append([nid] + lits + [0] + hints + [0])
    lines.append([nid + 1, 0] + [rng.randint(1, nid) for _ in range(rng.randint(0, 8))] + [0])
    res = c_check(p2, fmt(lines)); garbage += res[0] == "VERIFIED"; gtested += 1
print(f"  random garbage proofs for satisfiable formulas: {gtested} tested, accepted {garbage}  {'ok' if garbage == 0 else 'PROBLEM'}")
fails += garbage

# ---------------------------------------------------------------- 4. special cases
print("== 4. special cases", flush=True)
def case(name, clauses, drup_lines, expect_convert=0, expect_verdict="VERIFIED"):
    global fails
    cnf = os.path.join(TMP, "sp.cnf"); write_cnf(cnf, clauses)
    drup = os.path.join(TMP, "sp.drup"); open(drup, "w").write("\n".join(drup_lines) + ("\n" if drup_lines else ""))
    rc, out, err = run("drup2lrat", cnf, drup)
    if rc != expect_convert: print(f"  {name}: converter exit {rc}, expected {expect_convert}: {err.strip()}"); fails += 1; return
    if rc == 0:
        v = c_check(cnf, out); r = ref_check(clauses, parse_lrat(out))
        ok = v[0] == expect_verdict and r[0] == expect_verdict
        print(f"  {name}: converted, lrat_check {v[0]}, reference {r[0]}  {'ok' if ok else 'PROBLEM'}")
        if not ok: fails += 1
    else: print(f"  {name}: converter exit {rc} as expected")
case("units contradict in the formula", [[1], [-1]], [])
case("units propagate to a conflict", [[1], [-1, 2], [-2, 3], [-3]], [])
case("explicit empty lemma", [[1, 2], [1, -2], [-1, 2], [-1, -2]], ["1 0", "0"])
case("empty lemma after unit lemmas", [[1, 2], [1, -2], [-1, 2], [-1, -2]], ["1 0", "2 0", "0"])
case("lemma satisfied at the top level", [[1], [-1, 2], [3, 4], [-3, 4], [3, -4], [-3, -4]], ["1 3 0", "2 -4 0", "4 0", "-4 0", "0"])
case("lemma with a variable beyond the header (not supported)", [[1, 2], [1, -2], [-1, 2], [-1, -2]], ["1 5 0"], 2)
case("lemma with a repeated literal", [[1, 2], [1, -2], [-1, 2], [-1, -2]], ["1 1 0", "0"])
case("deletion of the reason of a unit", [[1], [-1, 2], [-2, 3, 4], [-2, 3, -4], [-3, 5], [-3, -5]], ["d 1 0", "d -1 2 0", "3 0", "d -2 3 4 0", "0"])
case("proof without the empty clause", [[1, 2], [1, -2], [-1, 2], [-1, -2]], ["1 2 0"], 1)
case("a unit lemma makes the propagation conflict (no explicit empty clause needed)", [[1, 2], [1, -2], [-1, 2], [-1, -2]], ["1 0"])
case("lemma that is not RUP", [[a, b, c] for a in (1, -1) for b in (2, -2) for c in (3, -3)], ["1 0"], 1)
case("tautology in the formula keeps its id", [[1, -1], [1], [-1]], [])
case("repeated literals in the formula", [[1, 1, 2], [-1, 2, 2], [1, -2, -2], [-1, -2, -2, -1]], ["2 0", "d 1 1 2 0"])
case("tautology and repeated literals in the formula, deletions of them in the middle of the proof",
     [[3, -3, 1], [1, 1, 2, 3], [1, 2, -3], [1, -2, 3], [1, -2, -3], [-1, 2, 3], [-1, 2, -3], [-1, -2, 3], [-1, -2, -3]],
     ["1 2 0", "d 3 -3 1 0", "d 1 1 2 3 0", "1 -2 0", "1 0", "2 0"])
case("deleting a clause that a later lemma needs (the lemma is then not RUP)", [[1, 1, 2, 3], [1, 2, -3], [1, -2, 3], [1, -2, -3], [-1, 2, 3], [-1, 2, -3], [-1, -2, 3], [-1, -2, -3]],
     ["d 1 1 2 3 0", "1 2 0"], 1)
case("lemma that is a tautology (not supported)", [[1, 2], [1, -2], [-1, 2], [-1, -2]], ["1 -1 0"], 2)
print("ALL CONSISTENT" if fails == 0 else f"{fails} PROBLEMS")
sys.exit(0 if fails == 0 else 1)
