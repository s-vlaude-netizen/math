#!/usr/bin/env python3
"""alpoge_cones_report.py - turn the output of AlpogeCones.lean into numbers about removable text.

usage: python3 -I alpoge_cones_report.py CONES.tsv SRC_DIR [--dead-out DEAD.tsv] [--top N]

CONES.tsv is the output of AlpogeCones.lean (records R, P, D, S).  SRC_DIR is the source tree that was compiled (the `src` folder of a compile
pass of alpoge_subset_run.py), because the declaration line numbers refer to the compiled text.  Reads text only; nothing is executed.

Prints: characters of the whole tree, of the declarations the proof terms reach, of the declarations they do not reach (split into meta code
and the rest, and by kind and by leading attribute), per-module shares, and the modules none of whose declarations is reached.
`unreached` means: no constant of the declaration occurs in the type or value of any constant the theorem depends on.  Such a declaration can
still matter while the proofs are elaborated (a `simp` lemma, an instance, a macro), so these numbers are an upper bound for what removal
can gain; only a compile decides.  --dead-out writes one line per unreached declaration (module, name, kind, first line, last line, chars, head).
"""
import argparse, os, re, sys, collections
ap = argparse.ArgumentParser()
ap.add_argument('cones'); ap.add_argument('src')
ap.add_argument('--dead-out'); ap.add_argument('--top', type=int, default=15)
a = ap.parse_args()

P = {}; D = {}; S = {}
for l in open(a.cones, encoding='utf-8'):
    f = l.rstrip('\n').split('\t')
    if f[0] == 'P': P[f[1]] = (f[2], int(f[3]), int(f[4]))
    elif f[0] == 'D': D[f[1]] = (f[2], f[3], int(f[4]), int(f[5]), int(f[6]))
    elif f[0] == 'S': S[f[1]] = f[2]

mods = {}
for dp, dn, fn in os.walk(a.src):
    for f in fn:
        if f.endswith('.lean'):
            rel = os.path.relpath(os.path.join(dp, f), a.src)[:-5].replace(os.sep, '.')
            mods[rel] = open(os.path.join(dp, f), encoding='utf-8').read().split('\n')
tot_chars = sum(sum(len(x) + 1 for x in ls) for ls in mods.values())
tot_lines = sum(len(ls) for ls in mods.values())

def text(m, l0, n):
    ls = mods.get(m)
    if ls is None: return ''
    return '\n'.join(ls[l0 - 1:l0 - 1 + n])

KW = re.compile(r'^(?:\s*(?:@\[[^\]]*\]|private|protected|noncomputable|unsafe|partial|nonrec|local|scoped)\s*)*\s*(theorem|lemma|def|instance|abbrev|structure|class|inductive|example|opaque|axiom|irreducible_def|macro|syntax|notation|elab)\b')
def classify(t):
    m = KW.match(t)
    attr = bool(re.match(r'^\s*(?:private\s+|protected\s+|noncomputable\s+)*@\[', t))
    return (m.group(1) if m else 'other'), attr

reach_chars = collections.Counter(); dead_chars = collections.Counter(); meta_chars = collections.Counter()
per_mod = collections.defaultdict(lambda: [0, 0, 0, 0])   # reached chars, dead chars, reached count, dead count
by_kind = collections.Counter(); by_kind_n = collections.Counter(); by_attr = collections.Counter()
rows = []
for p, (m, n, l0) in P.items():
    c = len(text(m, l0, n)) + n
    per_mod[m][0] += c; per_mod[m][2] += 1
for p, (m, k, n, l0, meta) in D.items():
    t = text(m, l0, n); c = len(t) + n
    kw, attr = classify(t)
    if meta:
        meta_chars['all'] += c; continue
    per_mod[m][1] += c; per_mod[m][3] += 1
    by_kind[kw] += c; by_kind_n[kw] += 1
    if attr: by_attr[kw] += c
    rows.append((m, p, kw, l0, l0 + n - 1, c, re.sub(r'\s+', ' ', t.strip())[:90]))

reach = sum(v[0] for v in per_mod.values()); dead = sum(v[1] for v in per_mod.values())
print('tree: %d modules, %d lines, %d characters' % (len(mods), tot_lines, tot_chars))
print('constants: closure %s, project constants in closure %s' % (S.get('closure_constants'), S.get('project_constants_in_closure')))
print('declarations (with a source range): reached %d, unreached %d (+ %d unreached meta declarations: %d characters)' % (len(P), len(rows), len(D) - len(rows), meta_chars['all']))
print('characters in reached declarations   %12d  (%.1f %% of the tree)' % (reach, 100 * reach / tot_chars))
print('characters in unreached declarations %12d  (%.1f %% of the tree)  <- upper bound for removal' % (dead, 100 * dead / tot_chars))
print('rest (headers, imports, namespaces, variable, open, blank lines, ...) %d (%.1f %%)' % (tot_chars - reach - dead - meta_chars['all'], 100 * (tot_chars - reach - dead - meta_chars['all']) / tot_chars))
print('\nunreached by kind (declarations, characters, of which with a leading attribute):')
for k, c in by_kind.most_common():
    print('  %-12s %7d %12d %12d' % (k, by_kind_n[k], c, by_attr[k]))
full_dead = [m for m, v in per_mod.items() if v[2] == 0 and v[3] > 0]
print('\nmodules with unreached declarations only: %d (%d characters of unreached declarations; whole-file characters %d)' % (
    len(full_dead), sum(per_mod[m][1] for m in full_dead), sum(sum(len(x) + 1 for x in mods[m]) for m in full_dead if m in mods)))
no_decl = [m for m in mods if m not in per_mod]
print('modules without any declaration with a range: %d (%d characters)' % (len(no_decl), sum(sum(len(x) + 1 for x in mods[m]) for m in no_decl)))
print('\ntop %d modules by unreached characters (module, unreached, reached):' % a.top)
for m, v in sorted(per_mod.items(), key=lambda kv: -kv[1][1])[:a.top]:
    print('  %-12s %9d %9d' % (m, v[1], v[0]))
if a.dead_out:
    with open(a.dead_out, 'w', encoding='utf-8') as h:
        h.write('module\tdeclaration\tkeyword\tfirst_line\tlast_line\tchars\thead\n')
        for r in sorted(rows): h.write('\t'.join(map(str, r)) + '\n')
