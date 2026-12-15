#!/usr/bin/env python3
"""alpoge_closure.py - size of the import closure of every Statements/*Proved*.lean file (the 'proof' of that statement).
Text level only; read-only. usage: python3 -I alpoge_closure.py OUT_DIR ROOT [ROOT ...]   (ROOT contains Arithmetic/project-*/src)
writes OUT_DIR/closures.tsv (project, root file, modules, lines, chars, bytes) sorted by modules"""
import collections, os, re, sys

out_dir, roots = sys.argv[1], sys.argv[2:]
os.makedirs(out_dir, exist_ok=True)
IMP = re.compile(r'^(?:(?:public|meta)\s+)*import\s+(?:all\s+)?(\S+)', re.M)
projects = collections.defaultdict(dict)
for root in roots:
    base = os.path.join(root, 'Arithmetic')
    if not os.path.isdir(base): continue
    for proj in sorted(os.listdir(base)):
        src = os.path.join(base, proj, 'src')
        for dp, dn, fn in os.walk(src):
            dn[:] = [d for d in dn if d != '.lake']
            for f in fn:
                if f.endswith('.lean'):
                    p = os.path.join(dp, f); projects[proj].setdefault(os.path.relpath(p, src), p)
rows = []
for proj in sorted(projects):
    info = {}
    for rel, p in projects[proj].items():
        raw = open(p, 'rb').read(); t = raw.decode('utf-8', 'replace')
        info[rel] = (len(t), t.count('\n') + 1, IMP.findall(t))
    for r0 in [r for r in info if r.startswith('Statements/') and 'Proved' in os.path.basename(r)]:
        seen = {r0}; st = [r0]
        while st:
            r = st.pop()
            for m in info[r][2]:
                t = m.replace('.', '/') + '.lean'
                if t in info and t not in seen: seen.add(t); st.append(t)
        rows.append((len(seen), sum(info[r][1] for r in seen), sum(info[r][0] for r in seen), proj, r0))
rows.sort()
with open(os.path.join(out_dir, 'closures.tsv'), 'w', encoding='utf-8') as fh:
    fh.write('modules\tlines\tchars\tproject\troot file\n')
    for r in rows: fh.write('%d\t%d\t%d\t%s\t%s\n' % r)
print('%d Proved files; closure sizes (modules): min %d, median %d, max %d' % (len(rows), rows[0][0], rows[len(rows) // 2][0], rows[-1][0]))
print('%7s %9s %11s  %-20s %s' % ('modules', 'lines', 'chars', 'project', 'root'))
for r in rows[:10] + [None] + rows[-6:]:
    print('...' if r is None else '%7d %9d %11d  %-20s %s' % r)
