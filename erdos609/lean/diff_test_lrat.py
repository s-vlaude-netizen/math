"""Differential test of two LRAT checkers on mutated proofs: `lrat_check` (C, erdos609/lrat_check.c) against `lratcheck` (LratCheck.lean: Lean's verified checker `Std.Tactic.BVDecide.LRAT.check`).
Random mutations (flip a literal, replace a hint, drop a hint, drop a whole lemma line, drop a literal, truncate the proof) are applied to given proofs; both checkers decide; the verdicts are compared.
Known and expected difference: Lean's checker numbers the lemmas by position and ignores the ids in the file, so a proof with a gap in the ids is rejected by it (`droplemma` with an unreferenced id), while
`lrat_check` accepts it (standard LRAT semantics); when the dropped id is referenced later both reject.  A truncated file is a parse error (ERR) for Lean and a rejection for `lrat_check`.
usage: python3 diff_test_lrat.py LRATCHECK_C LRATCHECK_LEAN SEED CNF LRAT N [CNF LRAT N ...]     (N = number of mutants per file: N // 5 of each of the five kinds, plus one truncated proof; mutations that do not apply to a short lemma are skipped)"""
import random, subprocess, sys, os, collections, tempfile
own_bin, lean_bin, seed = sys.argv[1], sys.argv[2], int(sys.argv[3])
cases = [(sys.argv[i], sys.argv[i + 1], int(sys.argv[i + 2])) for i in range(4, len(sys.argv), 3)]
rng = random.Random(seed); W = tempfile.mkdtemp()
def own(cnf, lrat):
    r = subprocess.run([own_bin, cnf, lrat], capture_output=True, text=True); out = r.stdout + r.stderr
    return "OK" if "s VERIFIED" in out and "NOT" not in out else "REJ"
def lean(cnf, lrat):
    r = subprocess.run([lean_bin, cnf, lrat], capture_output=True, text=True)
    return "OK" if r.returncode == 0 else ("REJ" if r.returncode == 1 else "ERR")
def mutate(lines, kind):
    L = list(lines)
    adds = [i for i, l in enumerate(L) if l.strip() and l.split()[1] != "d"]
    i = rng.choice(adds[:-1] if kind != "truncate" else adds)
    t = L[i].split(); z = t.index("0", 1)
    if kind == "flip" and z > 1: j = rng.randrange(1, z); t[j] = str(-int(t[j]))
    elif kind == "hint" and len(t) - 1 > z + 1: j = rng.randrange(z + 1, len(t) - 1); t[j] = str(max(1, abs(int(t[j])) + rng.choice([-3, -2, -1, 1, 2, 5, 1000])))
    elif kind == "drophint" and len(t) - 1 > z + 1: j = rng.randrange(z + 1, len(t) - 1); del t[j]
    elif kind == "droplemma": del L[i]; return L
    elif kind == "dropliteral" and z > 2: j = rng.randrange(1, z); del t[j]
    elif kind == "truncate": return L[:adds[-1]]
    else: return None
    L[i] = " ".join(t); return L
tot = collections.Counter(); bad = []
for cnf, lrat, n in cases:
    lines = open(lrat).read().split("\n")
    print(os.path.basename(lrat), "unmutated: lrat_check", own(cnf, lrat), "Lean", lean(cnf, lrat), flush=True)
    for kind in ["flip", "hint", "drophint", "droplemma", "dropliteral"] * (n // 5) + ["truncate"]:
        m = mutate(lines, kind)
        if m is None: continue
        fn = os.path.join(W, "m.lrat"); open(fn, "w").write("\n".join(m))
        a, b = own(cnf, fn), lean(cnf, fn); tot[(kind, a, b)] += 1
        if a != b: bad.append((os.path.basename(lrat), kind, a, b))
print("mutants:", sum(tot.values()), "same verdict:", sum(v for (k, a, b), v in tot.items() if a == b), "different verdict:", len(bad))
for kind in ["flip", "hint", "drophint", "droplemma", "dropliteral", "truncate"]:
    print(f"  {kind:12s}", {f"lrat_check {a} / Lean {b}": v for (k, a, b), v in sorted(tot.items()) if k == kind})
