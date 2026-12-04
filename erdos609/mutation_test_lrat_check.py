"""Mutation testing of the LRAT checker lrat_check.c (LEAN_PLAN.md, D.8; same method as mutation_test_cubes.py).

lrat_check.c is the small program on which the trust in every UNSAT certificate of this directory finally rests, so the test battery test_lrat.py has to notice a faulty or lenient checker.
One small change is made to the source of lrat_check.c in a temporary copy (test_lrat.py compiles the C sources that lie next to it), and test_lrat.py --quick is run against the mutated program.
A mutant is KILLED if the battery fails (a verdict differs from the reference implementation of the LRAT rules written in Python, a proof that has to be accepted is rejected, a proof that has to be rejected is accepted, or the program crashes),
it SURVIVES if the battery passes.
Classes: unsound = the mutated checker can accept a clause that does not follow by unit propagation, or a proof that does not end with the empty clause (the dangerous kind: a false VERIFIED),
lenient = accepts proofs that the rules reject, but only ones whose accepted lemmas are still implied (sound, but not the specified checker), strict = rejects proofs that the rules accept.
usage: python mutation_test_lrat_check.py [--only ID ...] [--list]"""
import os, sys, shutil, subprocess, tempfile, time, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = ["lrat_check.c", "drup2lrat.c", "drup_check.c", "test_lrat.py"]
PY = sys.executable
TARGET = "lrat_check.c"

# (id, kind, description, old text, new text); `old` must occur exactly once in the source
MUTANTS = [
    ("sat_hint_ok", "unsound", "a satisfied hint clause is no longer an error (a fully assigned satisfied clause then counts as the conflict)", '            if (ntrue) fail("hint clause is satisfied", id);\n', ""),
    ("unit_loose", "unsound", "a hint with two or more unassigned literals is treated as a unit clause", '            else fail("hint clause is not unit", id);', "            else { val[abs(unit)] = unit > 0 ? 1 : -1; trail[tn++] = abs(unit); }"),
    ("no_conflict_needed", "unsound", "the hints need not lead to a conflict", '        if (!conflict) fail("the hints do not lead to a conflict", id);\n', ""),
    ("first_lemma_ends", "unsound", "the first accepted lemma ends the proof as if it were the empty clause", "        if (n == 0) {", "        if (1) {"),
    ("deleted_usable", "unsound", "a deleted clause can still be used as a hint (it has no literals, so it counts as the conflict)", '            if (h > maxid || len[h] < 0) fail("hint is not an existing clause", id);', '            if (h > maxid || len[h] < -1) fail("hint is not an existing clause", id);'),
    ("sat_unit", "unsound", "a satisfied clause with exactly one unassigned literal is used as a unit clause", '            if (ntrue) fail("hint clause is satisfied", id);', '            if (ntrue && nun != 1) fail("hint clause is satisfied", id);'),
    ("litval_sign", "unsound", "the value of a negative literal is read with the wrong sign", "return l > 0 ? v : -v; }", "return v; }"),
    ("negation_flipped", "unsound", "the literals of the new clause are set to true instead of false", "val[v] = buf[i] > 0 ? -1 : 1; trail[tn++] = v;", "val[v] = buf[i] > 0 ? 1 : -1; trail[tn++] = v;"),
    ("unit_sign", "unsound", "the unit literal of a hint is set to false instead of true", "else if (nun == 1) { val[abs(unit)] = unit > 0 ? 1 : -1; trail[tn++] = abs(unit); }", "else if (nun == 1) { val[abs(unit)] = unit > 0 ? -1 : 1; trail[tn++] = abs(unit); }"),
    ("trail_not_reset", "unsound", "the assignment is not undone after a lemma", "        while (tn) val[trail[--tn]] = 0;\n", ""),
    ("deletion_ignored", "lenient", "deletions are counted but not applied", "                len[x] = -1; ndel++;", "                ndel++;"),
    ("id_order_free", "lenient", "ids need not increase", '        if (id <= maxid) fail("clause id not larger than the earlier ones", id);\n', ""),
    ("taut_ok", "lenient", "a lemma with two opposite literals is not rejected", '            if (cur == 1) fail("tautological clause", id);', "            if (cur == 1) continue;"),
    ("after_conflict_ok", "lenient", "hints after the conflict are not rejected", '            if (conflict) fail("hint after the conflict", id);\n', ""),
    ("rat_as_rup", "lenient", "a negative (RAT) hint is used as if it were positive", '            if (x < 0) fail("RAT hints are not supported", id);', "            if (x < 0) x = -x;"),
    ("no_dedup_formula", "strict", "repeated literals of the clauses of the formula are not removed", "store(++ncl, buf, dedup(buf, n)); n = 0;", "store(++ncl, buf, n); n = 0;"),
    ("no_dedup_lemma", "strict", "repeated literals of an added clause are not removed", "store(id, buf, dedup(buf, n)); nadd++;", "store(id, buf, n); nadd++;"),
]

def prepare(workdir, mutated_source=None):
    for f in FILES: shutil.copy(os.path.join(HERE, f), workdir)
    if mutated_source is not None:
        with open(os.path.join(workdir, TARGET), "w") as fh: fh.write(mutated_source)

def run_test(workdir):
    t0 = time.time()
    try:
        r = subprocess.run([PY, "test_lrat.py", "--quick"], cwd=workdir, capture_output=True, text=True, timeout=1800)
        out = r.stdout + r.stderr
        ok = r.returncode == 0 and "ALL CONSISTENT" in out
        keep = [l.strip() for l in out.strip().split("\n") if l.strip() and any(w in l for w in ("MISMATCH", "PROBLEM", "ACCEPTED", "Traceback", "Error", "disagreements with the reference: ", "converter exit")) and "disagreements with the reference: 0" not in l]
        why = "" if ok else (" | ".join(keep[:3]) if keep else " | ".join([l for l in out.strip().split("\n") if l][-3:]))[:300]
    except subprocess.TimeoutExpired:
        ok = False; why = "timeout"
    return ok, time.time() - t0, why

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=None); ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.list:
        for (mid, kind, desc, old, new) in MUTANTS: print(f"{mid:20s} {kind:8s} {desc}")
        sys.exit(0)
    src = open(os.path.join(HERE, TARGET)).read()
    with tempfile.TemporaryDirectory() as td:
        prepare(td)
        ok, t, why = run_test(td)
        print(f"baseline (unmutated): {'passes' if ok else 'FAILS ' + why} ({t:.0f} s)", flush=True)
        if not ok: sys.exit(2)
    summary = []
    for (mid, kind, desc, old, new) in MUTANTS:
        if a.only and mid not in a.only: continue
        n = src.count(old)
        if n != 1:
            print(f"mutant {mid}: the pattern occurs {n} times in the source (harness error)"); summary.append((mid, kind, "ERROR", desc)); continue
        with tempfile.TemporaryDirectory() as td:
            prepare(td, src.replace(old, new))
            ok, t, why = run_test(td)
        verdict = "SURVIVED" if ok else "KILLED"
        print(f"mutant {mid} [{kind}]: {desc}\n  -> {verdict} ({t:.0f} s){'' if ok else ': ' + why[:220]}", flush=True)
        summary.append((mid, kind, verdict, desc))
    print("\n== summary")
    for kind in ("unsound", "lenient", "strict"):
        rows = [r for r in summary if r[1] == kind]
        print(f"{kind:8s}: {sum(1 for r in rows if r[2] == 'KILLED')} of {len(rows)} killed")
        for (mid, kd, verdict, desc) in rows:
            if verdict != "KILLED": print(f"   survived: {mid}: {desc}  [{verdict}]")
    surv = [r for r in summary if r[1] == "unsound" and r[2] != "KILLED"]
    print("DANGEROUS MUTANTS (unsound) SURVIVING:", [r[0] for r in surv] if surv else "none")
