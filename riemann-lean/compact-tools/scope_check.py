#!/usr/bin/env python3
"""Static check for edits that change the scope of `variable` binders (the two bugs of round 3, found 2026-12-09 when the full build failed).

    scope_check.py REPO OLD HOOK NEW [--revert]

REPO is a git repository, OLD the commit before the hoist stage, HOOK the commit after it, NEW the commit after the omit stage.

D1 (omit stage, HOOK..NEW): the tool wrapped runs of identical `omit/include ... in` prefixes in `section ... end`. If the wrapped range holds a command that
   changes the scope (`variable`, `open`, `universe`, `attribute`, `set_option`, `namespace`, `local`, ...) that command now ends at the `end` instead of at the
   end of the file, so later declarations see other binders. Reported: files with such a range.
D3 (hoist stage): the new `variable` line holds a binder group without a type, `variable {D}`, for a name that an earlier `variable` line binds; that changes the binder annotation of the existing
   variable `D` for every later declaration of the file, not only for the declarations the tool took the binder from (found when the second build of round 3
   failed in `New/Exchange/LValueRatio.lean`: `LiftIndex` had lost its explicit `D`). D2 also counts type-less groups as names now.
D2 (hoist stage, OLD..HOOK): the tool moved binder lists into a new `variable` line. If another `variable` command of the file binds one of the same names, which
   one a declaration sees depends on the order of the two. Reported: files whose new `variable` line shares a binder name with another `variable` line.
The certificate of the stage (`OleanDiff`: same constants, alpha-equivalent types) ignores binder annotations, so neither case was noticed there.
--revert prints the file lists as `git checkout` targets: D2 files go back to OLD, D1 files go back to HOOK.
"""
import difflib
import re
import subprocess
import sys

SCOPE = re.compile(r"^(variable|universe|open|export|attribute|set_option|namespace|section|end|noncomputable\s+section|local\s|scoped\s|@\[(local|scoped)|"
                   r"notation|infix|infixl|infixr|prefix|postfix|macro|syntax|elab|initialize|omit|include)\b")
PREFIX_IN = re.compile(r"\bin\s*$")
BINDER = re.compile(r"[({\[⦃]\s*([^:(){}\[\]⦃⦄,]+?)\s*:")
TYPELESS = re.compile(r"[({⦃]\s*([^:(){}\[\]⦃⦄,]+?)\s*[)}⦄]")


def sh(repo, *a):
    return subprocess.run(["git", "-C", repo, *a], check=True, capture_output=True, text=True).stdout


def files_between(repo, a, b):
    return [f for f in sh(repo, "diff", "--name-only", a, b).split("\n") if f.endswith(".lean")]


def show(repo, rev, f):
    try:
        return sh(repo, "show", f"{rev}:{f}").split("\n")
    except subprocess.CalledProcessError:
        return []


def added_idx(old, new):
    sm = difflib.SequenceMatcher(None, old, new, autojunk=False)
    add = set()
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag in ("insert", "replace"):
            add.update(range(j1, j2))
    return add


def names(line):
    out = set()
    for m in BINDER.finditer(line):
        out.update(m.group(1).split())
    for m in TYPELESS.finditer(line):
        out.update(m.group(1).split())
    return out


def main():
    repo, old, hook, new = sys.argv[1:5]
    revert = "--revert" in sys.argv
    d1, d2 = [], []
    for f in files_between(repo, hook, new):
        a, b = show(repo, hook, f), show(repo, new, f)
        add = added_idx(a, b)
        secs = [j for j in sorted(add) if b[j].strip() == "section"]
        for j in secs:
            k = next((x for x in sorted(add) if x > j and b[x].strip() == "end"), None)
            if k is None:
                d1.append((f, j + 1, "no matching added end"))
                continue
            bad = [x for x in range(j + 1, k) if x not in add and SCOPE.match(b[x]) and not PREFIX_IN.search(b[x])]
            if bad:
                d1.append((f, j + 1, f"line {bad[0] + 1}: {b[bad[0]][:70]}"))
    for f in files_between(repo, old, hook):
        a, b = show(repo, old, f), show(repo, hook, f)
        add = added_idx(a, b)
        newvars = [j for j in sorted(add) if b[j].startswith("variable") and not PREFIX_IN.search(b[j])]
        for j in newvars:
            nm = names(b[j])
            for x, line in enumerate(b):
                if x != j and line.startswith("variable") and not PREFIX_IN.search(line) and nm & names(line):
                    d2.append((f, j + 1, f"shares {sorted(nm & names(line))} with line {x + 1}: {line[:60]}"))
                    break
    d3 = []
    for f in files_between(repo, old, hook):
        a, b = show(repo, old, f), show(repo, hook, f)
        add = added_idx(a, b)
        for j in sorted(add):
            if b[j].startswith("variable") and not PREFIX_IN.search(b[j]):
                tl = {n for m in TYPELESS.finditer(b[j]) for n in m.group(1).split()}
                earlier = {n for x in range(j) if b[x].startswith("variable") and not PREFIX_IN.search(b[x]) for n in names(b[x])}
                if tl & earlier:
                    d3.append((f, j + 1, f"annotation update of the variable(s) {sorted(tl & earlier)} bound earlier: {b[j][:60]}"))
    print(f"D1 (omit stage, scope command inside a wrapped range): {len({f for f, _, _ in d1})} files, {len(d1)} places")
    for f, j, why in d1:
        print(f"  {f}:{j}  {why}")
    print(f"D2 (hoist stage, new variable line shares a binder name with another): {len({f for f, _, _ in d2})} files, {len(d2)} places")
    for f, j, why in d2:
        print(f"  {f}:{j}  {why}")
    print(f"D3 (hoist stage, new variable line updates the annotation of an existing variable): {len({f for f, _, _ in d3})} files, {len(d3)} places")
    for f, j, why in d3:
        print(f"  {f}:{j}  {why}")
    d2 = d2 + d3
    if revert:
        print("\n# revert commands")
        d2f = sorted({f for f, _, _ in d2})
        d1f = sorted({f for f, _, _ in d1} - set(d2f))
        for f in d2f:
            print(f"git checkout {old} -- {f}")
        for f in d1f:
            print(f"git checkout {hook} -- {f}")


if __name__ == "__main__":
    main()
