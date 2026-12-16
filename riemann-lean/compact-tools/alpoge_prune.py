#!/usr/bin/env python3
"""alpoge_prune.py - delete the declarations that a theorem's proof terms never reach (and the modules that consist only of them).

usage: python3 -I alpoge_prune.py CONES.tsv SRC_DIR OUT_ROOT --proj project-11 --lakefile LAKEFILE.toml [--keep KEEP.txt] [--keep-modules MODS.txt] [--no-extra-rules] [--root MODULE]

CONES.tsv   output of AlpogeCones.lean (records P reached declarations, D unreached declarations, E references between unreached declarations)
SRC_DIR     the source tree that was compiled and the cones were computed on (its line numbers are the ones in CONES.tsv)
OUT_ROOT    created: OUT_ROOT/Arithmetic/PROJ/{src,lakefile.toml}, a root that alpoge_subset_run.py can read (--roots OUT_ROOT --proj PROJ)
--keep      file with one declaration name per line that must stay (its whole outer declaration and everything it refers to among the unreached ones stay too)
--keep-modules  file with one module name per line that must stay whole

What is removed: every unreached outer declaration (not meta code) that is not kept, by its line range from `declRangeExt`, together with the `omit .. in`,
`open .. in`, `set_option .. in` lines directly above it.  Declarations nested in another declaration's range (structure fields, constructors) belong to the outer
one.  Kept, apart from --keep: declarations with an attribute or of a kind that can change later elaboration without leaving a trace in proof terms (`@[simp]`
lemmas used by `dsimp`, instances, `abbrev`, macros, ...), and those whose numbered id is still written in the remaining text (unless a declaration that stays
has the same id: identical declarations in different namespaces share ids), to a fixpoint.
A module with no reached declaration whose unreached declarations are all removed is dropped as a file; each importer's `import M` line is replaced by the imports
that M re-exported (all of them for a file without `module`, the `public import` ones otherwise).  Nothing is executed; the output is text.  Whether the result compiles
is for `alpoge_subset_run.py` to decide, and `alpoge_prune_fix.py` turns what the compiler complains about into more --keep entries.
"""
import argparse, os, re, sys, shutil, collections
ap = argparse.ArgumentParser()
ap.add_argument('cones'); ap.add_argument('src'); ap.add_argument('out')
ap.add_argument('--proj', required=True); ap.add_argument('--lakefile', required=True)
ap.add_argument('--keep'); ap.add_argument('--keep-modules'); ap.add_argument('--no-extra-rules', action='store_true')
ap.add_argument('--root', help='module to start from: files that no import path from it reaches any more are not written (orphans)')
a = ap.parse_args()

P = {}; D = {}; E = collections.defaultdict(set)
for l in open(a.cones, encoding='utf-8'):
    f = l.rstrip('\n').split('\t')
    if f[0] == 'P': P[f[1]] = (f[2], int(f[3]), int(f[4]))
    elif f[0] == 'D' and f[6] == '0': D[f[1]] = (f[2], f[3], int(f[4]), int(f[5]))
    elif f[0] == 'E': E[f[1]].update(f[2:])
mods = {}
for dp, dn, fn in os.walk(a.src):
    for f in fn:
        if f.endswith('.lean'):
            mods[os.path.relpath(os.path.join(dp, f), a.src)[:-5].replace(os.sep, '.')] = open(os.path.join(dp, f), encoding='utf-8').read()
def slice_text(m, l0, n):
    ls = mods[m].split('\n'); return '\n'.join(ls[l0 - 1:l0 - 1 + n])

# ---- outer declarations: a declaration whose line range lies inside another's (a structure field, a constructor) belongs to the outer one
top = {}
by_mod = collections.defaultdict(list)
for p, (m, k, n, l0) in D.items(): by_mod[m].append((l0, -(l0 + n - 1), len(p), p))
for m, lst in by_mod.items():
    lst.sort()                                  # by first line, longer range first, shorter name first
    cur = None                                  # (last line, name) of the current outer declaration
    for l0, neg_end, _, p in lst:
        end = -neg_end
        if cur is not None and end <= cur[0]: top[p] = cur[1]
        else: top[p] = p; cur = (end, p)
tops = {p for p in D if top[p] == p}
members = collections.defaultdict(list)
for p in D: members[top[p]].append(p)
Et = collections.defaultdict(set)               # references between outer declarations
for p, qs in E.items():
    if p in D:
        for q in qs:
            if q in D and top[q] != top[p]: Et[top[p]].add(top[q])

keep = set(); keepmods = set()
def keep_with_deps(p):
    st = [top[p]] if p in top else []
    while st:
        x = st.pop()
        if x in keep: continue
        keep.add(x)
        for y in Et.get(x, ()):
            if y not in keep: st.append(y)
if a.keep:
    for x in open(a.keep, encoding='utf-8'):
        if x.strip(): keep_with_deps(x.strip())
if a.keep_modules: keepmods = {x.strip() for x in open(a.keep_modules, encoding='utf-8') if x.strip()}
for p in sorted(tops):
    if D[p][0] in keepmods: keep_with_deps(p)

# ---- attributes and kinds that can matter without leaving a trace in proof terms; names still written in the remaining text
ATTR = re.compile(r'^\s*(?:(?:private|protected|noncomputable|unsafe|partial|nonrec)\s+)*(?:@\[|instance\b|class\b|abbrev\b|macro\b|syntax\b|notation\b|infix|elab\b|initialize\b|attribute\b|local\b|scoped\b)')
TOK = re.compile(r'\b[wv]\d{6}\b(?!\.[A-Za-z_])')      # only numbered ids; a plain name such as `mk` or `add` matches too much text
ID = re.compile(r'[wv]\d{6}')
rr = collections.defaultdict(list)
for q, (m, n, l0) in P.items(): rr[m].append((l0, l0 + n - 1))
def overlaps_reached(p):
    m, k, n, l0 = D[p]
    return any(not (l0 + n - 1 < x[0] or x[1] < l0) for x in rr.get(m, ()))
if not a.no_extra_rules:
    n_attr = 0
    for p in sorted(tops):
        m, k, n, l0 = D[p]
        if p not in keep and ATTR.match(slice_text(m, l0, n)): keep_with_deps(p); n_attr += 1
    print('kept for attributes or kind: %d' % n_attr)
    removed_lines = collections.defaultdict(set)
    for p in sorted(tops):
        if not overlaps_reached(p): m, k, n, l0 = D[p]; removed_lines[m].update(range(l0, l0 + n))
    ment_mod = collections.defaultdict(set); ment_all = set(); dtoks = {}
    for m, t in mods.items():
        rl = removed_lines.get(m, ())
        for i, ln in enumerate(t.split('\n'), 1):
            if i not in rl:
                f = TOK.findall(ln); ment_mod[m].update(f); ment_all.update(f)
    for p in sorted(tops):
        m, k, n, l0 = D[p]; dtoks[p] = set(TOK.findall(slice_text(m, l0, n)))
    ids_of = {p: {x.split('.')[-1] for x in members[p] if ID.fullmatch(x.split('.')[-1])} for p in tops}
    alive_all = {p.split('.')[-1] for p in P if not p.startswith('_private.')}
    alive_mod = collections.defaultdict(set)
    for p, (m, n, l0) in P.items(): alive_mod[m].add(p.split('.')[-1])
    def mark_alive(p):
        m = D[p][0]
        for x in ids_of[p]:
            alive_mod[m].add(x)
            if not p.startswith('_private.'): alive_all.add(x)
        ment_mod[m] |= dtoks[p]; ment_all.update(dtoks[p])
    for p in sorted(keep): mark_alive(p)
    n_text = 0; changed = True
    while changed:
        changed = False
        for p in sorted(tops):
            if p in keep: continue
            m = D[p][0]
            for x in ids_of[p]:
                if x in alive_all or x in alive_mod[m]: continue
                if (x in ment_mod[m]) if p.startswith('_private.') else (x in ment_all):
                    before = set(keep); keep_with_deps(p)
                    for q in keep - before: mark_alive(q); n_text += 1
                    changed = True; break
    print('kept because the name is still written in the text: %d' % n_text)

# ---- what is removed
PREFIX_IN = re.compile(r'^\s*(?:omit|open|set_option|include|variable|attribute|universe|local notation|local macro)\b.*\bin\s*$')
rm = collections.defaultdict(list); skipped = 0; removed_names = []
for p in sorted(tops):
    if p in keep: continue
    if overlaps_reached(p): skipped += 1; continue
    m, k, n, l0 = D[p]; rm[m].append((l0, l0 + n - 1)); removed_names.append((m, l0, l0 + n - 1, k, p))
reached_mods = {m for m, v in rr.items() if v}
dropped = {m for m in rm if m not in reached_mods and m not in keepmods}
for m in list(dropped):
    decls = [p for p in tops if D[p][0] == m]
    if any(p in keep for p in decls) or len(rm[m]) != len(decls): dropped.discard(m)
dropped -= {m for m in dropped if m.startswith('Statements.')}
IMP = re.compile(r'^((?:(?:public|meta)\s+)*)import\s+((?:all\s+)?)(\S+)\s*$')
def imports(text):
    out = []
    for ln in text.split('\n'):
        m = IMP.match(ln)
        if m: out.append((m.group(1).split(), m.group(2).strip(), m.group(3)))
    return out
imp_of = {m: imports(t) for m, t in mods.items()}
def resolve(importer_flags, target, seen):
    """imports that replace `import target` (target is dropped) in a module whose line had `importer_flags`"""
    res = []
    is_module = re.search(r'^module\s*$', mods.get(target, ''), re.M) is not None   # module system: only `public import` is re-exported; plain files: every import
    for flags, allw, x in imp_of.get(target, []):
        if is_module and 'public' not in flags: continue
        if x in dropped:
            if x in seen: continue
            res += resolve(importer_flags, x, seen | {x})
        else: res.append((x, importer_flags))
    return res
src_out = os.path.join(a.out, 'Arithmetic', a.proj, 'src')
if os.path.exists(a.out): shutil.rmtree(a.out)
os.makedirs(src_out)
shutil.copy(a.lakefile, os.path.join(a.out, 'Arithmetic', a.proj, 'lakefile.toml'))
rm_chars = rm_lines = n_rewritten = 0; tot_before = tot_after = 0; out_text = {}
for m, t in mods.items():
    tot_before += len(t)
    if m in dropped: rm_lines += t.count('\n') + 1; rm_chars += len(t); continue
    lines = t.split('\n')
    gone = set()
    for (x, y) in rm.get(m, []):
        gone.update(range(x, y + 1))
        j = x - 1                                       # `omit .. in` and the like directly above belong to the declaration
        while True:
            while j >= 1 and lines[j - 1].strip() == '' and j not in gone: j -= 1
            if j >= 1 and j not in gone and PREFIX_IN.match(lines[j - 1]): gone.add(j); j -= 1
            else: break
    for i in gone: rm_chars += len(lines[i - 1]) + 1
    rm_lines += len(gone)
    lines = [ln for i, ln in enumerate(lines, 1) if i not in gone]
    new = []; have = set()
    for ln in lines:
        mm = IMP.match(ln)
        if mm and mm.group(3) in dropped:
            n_rewritten += 1
            flags = mm.group(1).split()
            for x, fl in resolve(flags, mm.group(3), {mm.group(3)}):
                if ('', x) in have: continue
                have.add(('', x)); new.append(' '.join(fl + ['import', x]) if fl else 'import ' + x)
            continue
        if mm:
            key = (mm.group(2).strip(), mm.group(3))      # `import all X` (private names visible) is not a duplicate of `public import X`
            if key in have: continue
            have.add(key)
        new.append(ln)
    out_text[m] = '\n'.join(new)
orphans = []
if a.root:
    seen = {a.root}; todo = [a.root]
    while todo:
        x = todo.pop()
        for ln in out_text[x].split('\n'):
            mm = IMP.match(ln)
            if mm and mm.group(3) in out_text and mm.group(3) not in seen: seen.add(mm.group(3)); todo.append(mm.group(3))
    orphans = sorted(set(out_text) - seen)
    for m in orphans: del out_text[m]
for m, t2 in out_text.items():
    tot_after += len(t2)
    path = os.path.join(src_out, *m.split('.')) + '.lean'
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w', encoding='utf-8').write(t2)
print('declarations: unreached %d, outer %d (kept %d, skipped for overlap with a reached range %d); modules dropped %d; import lines rewritten %d' % (
    len(D), len(tops), len(keep), skipped, len(dropped), n_rewritten))
print('removed %d lines, about %d characters of text; tree %d -> %d characters (%.2f %%); %d modules written' % (
    rm_lines, rm_chars, tot_before, tot_after, 100 * (tot_before - tot_after) / tot_before, len(out_text)))
open(os.path.join(a.out, 'dropped_modules.txt'), 'w').write('\n'.join(sorted(dropped)) + '\n')
open(os.path.join(a.out, 'orphan_modules.txt'), 'w').write(''.join(m + '\n' for m in orphans))
open(os.path.join(a.out, 'removed_ranges.tsv'), 'w').write(''.join('%s\t%d\t%d\t%s\t%s\n' % t for t in sorted(removed_names)))
if a.root: print('orphans (not reached from %s after the rewrite, not written): %d' % (a.root, len(orphans)))
open(os.path.join(a.out, 'outer_of.tsv'), 'w').write(''.join('%s\t%s\n' % (p, top[p]) for p in sorted(D) if top[p] != p))
