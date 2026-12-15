#!/usr/bin/env python3
"""alpoge_subset.py - list the modules of one Alpöge project with the smallest import closures (inside the project).

usage: python3 -I alpoge_subset.py PROJECT MAXCLOSURE ROOT [ROOT ...]     (ROOT contains Arithmetic/project-*/src)
For compile experiments on a small part of a proof: such a part needs only its own closure plus Mathlib.
Prints: module, closure size (modules), closure lines, ids (distinct numbered names) in the closure, Mathlib imports.
Read-only; nothing is executed."""
import collections, os, re, sys
proj, maxc, roots = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
IMP = re.compile(r'^(?:(?:public|meta)\s+)*import\s+(?:all\s+)?(\S+)', re.M)
ATOM = re.compile(r'[wv]\d{6}')
files = {}
for root in roots:
    src = os.path.join(root, 'Arithmetic', proj, 'src')
    for dp, dn, fn in os.walk(src):
        for f in fn:
            if f.endswith('.lean'):
                p = os.path.join(dp, f); files.setdefault(os.path.relpath(p, src)[:-5].replace('/', '.'), p)
info = {}
for m, p in files.items():
    t = open(p, encoding='utf-8', errors='replace').read()
    info[m] = (IMP.findall(t), t.count('\n') + 1, set(ATOM.findall(t)))
def closure(m0):
    seen = {m0}; st = [m0]
    while st:
        m = st.pop()
        for i in info[m][0]:
            if i in info and i not in seen: seen.add(i); st.append(i)
    return seen
rows = []
for m in info:
    if m.startswith('Statements.') or m == 'Main': continue
    c = closure(m)
    if len(c) <= maxc:
        ids = set().union(*(info[x][2] for x in c))
        mathlib = sorted({i for x in c for i in info[x][0] if i not in info})
        rows.append((len(c), m, sum(info[x][1] for x in c), len(ids), mathlib))
rows.sort()
print('# modules in project: %d; with closure <= %d: %d' % (len(info), maxc, len(rows)))
for n, m, ln, ni, ml in rows:
    print('%s\tclosure=%d\tlines=%d\tids=%d\tmathlib=%s' % (m, n, ln, ni, ','.join(ml)[:150]))
