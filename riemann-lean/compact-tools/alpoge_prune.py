#!/usr/bin/env python3
"""alpoge_prune.py - delete the declarations that a theorem's proof terms never reach (and the modules that consist only of them).

usage: python3 -I alpoge_prune.py CONES.tsv SRC_DIR OUT_ROOT --proj project-11 --lakefile LAKEFILE.toml [--keep KEEP.txt] [--keep-modules MODS.txt]

CONES.tsv   output of AlpogeCones.lean (records P reached declarations, D unreached declarations, E references between unreached declarations)
SRC_DIR     the source tree that was compiled and cones were computed on (its line numbers are the ones in CONES.tsv)
OUT_ROOT    created: OUT_ROOT/Arithmetic/PROJ/{src,lakefile.toml}, a root that alpoge_subset_run.py can read (--roots OUT_ROOT --proj PROJ)
--keep      file with one declaration name per line that must stay (it and everything it refers to among the unreached declarations stay too)
--keep-modules  file with one module name per line that must stay whole (all its declarations stay, the module is not dropped)

What is removed: every unreached declaration (not meta code) whose source lines do not overlap a reached declaration, line range from `declRangeExt`.
A module with no reached declaration and at least one unreached one is dropped as a file; each importer's `import M` line is replaced by M's own imports
that M re-exported (`public import`), with the importer's modifiers.  Nothing is executed; the output is text.  Whether the result still compiles is
for `alpoge_subset_run.py` to decide: unreached means that no constant of the declaration occurs in the type or value of a constant the theorem depends
on, which is not the same as "not mentioned in the text" (an unused `simp [lemma]` argument names it) or "not needed to parse" (notation, macros).
"""
import argparse, os, re, sys, shutil, collections
ap = argparse.ArgumentParser()
ap.add_argument('cones'); ap.add_argument('src'); ap.add_argument('out')
ap.add_argument('--proj', required=True); ap.add_argument('--lakefile', required=True)
ap.add_argument('--keep'); ap.add_argument('--keep-modules')
a = ap.parse_args()

P = {}; D = {}; E = collections.defaultdict(set)
for l in open(a.cones, encoding='utf-8'):
    f = l.rstrip('\n').split('\t')
    if f[0] == 'P': P[f[1]] = (f[2], int(f[3]), int(f[4]))
    elif f[0] == 'D' and f[6] == '0': D[f[1]] = (f[2], f[3], int(f[4]), int(f[5]))
    elif f[0] == 'E': E[f[1]].update(f[2:])
keep = set(); keepmods = set()
if a.keep: keep = {x.strip() for x in open(a.keep, encoding='utf-8') if x.strip()}
if a.keep_modules: keepmods = {x.strip() for x in open(a.keep_modules, encoding='utf-8') if x.strip()}
# kept declarations bring the unreached declarations they refer to
stack = [k for k in keep if k in D]; keep = set(stack)
while stack:
    x = stack.pop()
    for y in E.get(x, ()):
        if y in D and y not in keep: keep.add(y); stack.append(y)
for p, (m, k, n, l0) in D.items():
    if m in keepmods: keep.add(p)

mods = {}
for dp, dn, fn in os.walk(a.src):
    for f in fn:
        if f.endswith('.lean'):
            rel = os.path.relpath(os.path.join(dp, f), a.src)[:-5].replace(os.sep, '.')
            mods[rel] = open(os.path.join(dp, f), encoding='utf-8').read()
reached_rng = collections.defaultdict(list)
for p, (m, n, l0) in P.items(): reached_rng[m].append((l0, l0 + n - 1))
rm = collections.defaultdict(list); skipped = 0
for p, (m, k, n, l0) in D.items():
    if p in keep: continue
    r = (l0, l0 + n - 1)
    if any(not (r[1] < x[0] or x[1] < r[0]) for x in reached_rng[m]): skipped += 1; continue
    rm[m].append(r)
reached_mods = {m for m in reached_rng}
IMP = re.compile(r'^((?:(?:public|meta)\s+)*)import\s+((?:all\s+)?)(\S+)\s*$')
def imports(text):
    out = []
    for ln in text.split('\n'):
        m = IMP.match(ln)
        if m: out.append((m.group(1).split(), m.group(2).strip(), m.group(3)))
    return out
dropped = {m for m in rm if m not in reached_mods and m not in keepmods and mods.get(m) is not None
           and all(p in keep or True for p in [])}
# a module is dropped only if every unreached declaration of it is removed (none kept, none skipped)
for m in list(dropped):
    decls = [p for p, v in D.items() if v[0] == m]
    if any(p in keep for p in decls) or len(rm[m]) != len(decls): dropped.discard(m)
# the module that the final theorem lives in and the modules of the roots stay
dropped -= {m for m in dropped if m.startswith('Statements.')}
imp_of = {m: imports(t) for m, t in mods.items()}
def resolve(importer_flags, target, seen):
    """imports that replace `import target` (target is dropped) in a module whose line had `importer_flags`"""
    res = []
    for flags, allw, x in imp_of.get(target, []):
        if 'public' not in flags: continue          # not re-exported
        if x in dropped:
            if x in seen: continue
            res += resolve(importer_flags, x, seen | {x})
        else: res.append((x, importer_flags))
    return res
src_out = os.path.join(a.out, 'Arithmetic', a.proj, 'src')
if os.path.exists(a.out): shutil.rmtree(a.out)
os.makedirs(src_out)
shutil.copy(a.lakefile, os.path.join(a.out, 'Arithmetic', a.proj, 'lakefile.toml'))
rm_chars = rm_lines = n_rewritten = 0; tot_before = tot_after = 0
for m, t in mods.items():
    tot_before += len(t)
    if m in dropped: rm_lines += t.count('\n') + 1; rm_chars += len(t); continue
    lines = t.split('\n')
    for (x, y) in sorted(rm.get(m, []), reverse=True):
        rm_chars += sum(len(s) + 1 for s in lines[x - 1:y]); rm_lines += y - x + 1
        del lines[x - 1:y]
    new = []; have = set()
    for ln in lines:
        mm = IMP.match(ln)
        if mm and mm.group(3) in dropped:
            n_rewritten += 1
            flags = mm.group(1).split()
            for x, fl in resolve(flags, mm.group(3), {mm.group(3)}):
                if x in have: continue
                have.add(x); new.append(' '.join(fl + ['import', x]) if fl else 'import ' + x)
            continue
        if mm:
            if mm.group(3) in have: continue
            have.add(mm.group(3))
        new.append(ln)
    t2 = '\n'.join(new)
    tot_after += len(t2)
    path = os.path.join(src_out, *m.split('.')) + '.lean'
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w', encoding='utf-8').write(t2)
print('declarations: unreached %d (kept %d, skipped for overlap with a reached range %d); modules dropped %d; import lines rewritten %d' % (len(D), len(keep), skipped, len(dropped), n_rewritten))
print('removed %d lines, about %d characters of text; tree %d -> %d characters (%.2f %%); %d modules written' % (rm_lines, rm_chars, tot_before, tot_after, 100 * (tot_before - tot_after) / tot_before, len(mods) - len(dropped)))
open(os.path.join(a.out, 'dropped_modules.txt'), 'w').write('\n'.join(sorted(dropped)) + '\n')
