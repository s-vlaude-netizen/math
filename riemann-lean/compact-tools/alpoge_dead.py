#!/usr/bin/env python3
"""alpoge_dead.py - which modules of each Alpoge project are NOT reachable, by imports, from the project's
Statements/*Proved*.lean files? Such modules cannot matter for the statements. Text level only; read-only.
usage: python3 -I alpoge_dead.py OUT_DIR ROOT [ROOT ...]      (ROOT contains Arithmetic/project-*/src)
writes OUT_DIR/dead_summary.txt and OUT_DIR/dead_modules.tsv (project, module path, chars, lines)"""
import collections, hashlib, os, re, sys

out_dir, roots = sys.argv[1], sys.argv[2:]
os.makedirs(out_dir, exist_ok=True)
IMP = re.compile(r'^(?:(?:public|meta)\s+)*import\s+(?:all\s+)?(\S+)', re.M)
projects = collections.defaultdict(dict)
for root in roots:
    base = os.path.join(root, 'Arithmetic')
    if not os.path.isdir(base):
        continue
    for proj in sorted(os.listdir(base)):
        src = os.path.join(base, proj, 'src')
        for dp, dn, fn in os.walk(src):
            dn[:] = [d for d in dn if d != '.lake']
            for f in fn:
                if f.endswith('.lean'):
                    p = os.path.join(dp, f)
                    projects[proj].setdefault(os.path.relpath(p, src), p)
L = []
def P(s=''):
    L.append(s); print(s)
tot = collections.Counter(); reach_h = set(); all_h = {}
rows = []; dead_rows = []
P('%-20s %7s %10s %6s | %7s %10s | %7s %10s %5s %s' % ('project', 'files', 'chars', 'roots', 'reach.f', 'reach.chars', 'dead f', 'dead chars', 'dead%', 'top dirs'))
for proj in sorted(projects):
    info = {}
    for rel, p in projects[proj].items():
        raw = open(p, 'rb').read(); text = raw.decode('utf-8', 'replace')
        info[rel] = (len(text), text.count('\n') + 1, IMP.findall(text), hashlib.sha1(raw).digest())
    roots_rel = [r for r in info if r.startswith('Statements/') and 'Proved' in os.path.basename(r)]
    if not roots_rel:
        roots_rel = [r for r in info if r.startswith('Statements/')]
    seen = set(roots_rel); stack = list(roots_rel)
    while stack:
        r = stack.pop()
        for m in info[r][2]:
            t = m.replace('.', '/') + '.lean'
            if t in info and t not in seen:
                seen.add(t); stack.append(t)
    chars = sum(v[0] for v in info.values()); lines = sum(v[1] for v in info.values())
    rc = sum(info[r][0] for r in seen); dead = [r for r in info if r not in seen]
    dc = sum(info[r][0] for r in dead); dl = sum(info[r][1] for r in dead)
    dirs = collections.Counter(r.split('/')[0] if '/' in r else '.' for r in info)
    P('%-20s %7d %10d %6d | %7d %10d | %7d %10d %4.1f%% %s' % (proj, len(info), chars, len(roots_rel), len(seen), rc, len(dead), dc, 100 * dc / max(1, chars), dict(dirs.most_common(3))))
    tot['files'] += len(info); tot['chars'] += chars; tot['lines'] += lines; tot['dead_files'] += len(dead); tot['dead_chars'] += dc; tot['dead_lines'] += dl
    for r in seen:
        reach_h.add(info[r][3])
    for r, v in info.items():
        all_h[v[3]] = v[0]
    for r in dead:
        dead_rows.append((proj, r, info[r][0], info[r][1]))
P('\nall projects as published: %d files, %d chars, %d lines' % (tot['files'], tot['chars'], tot['lines']))
P('not reachable from the Proved roots: %d files (%.1f %%), %d chars (%.1f %%), %d lines (%.1f %%)' % (
    tot['dead_files'], 100 * tot['dead_files'] / tot['files'], tot['dead_chars'], 100 * tot['dead_chars'] / tot['chars'], tot['dead_lines'], 100 * tot['dead_lines'] / tot['lines']))
dist_chars = sum(all_h.values()); dead_dist = sum(c for h, c in all_h.items() if h not in reach_h)
P('distinct contents: %d, %d chars; never reachable in any project: %d contents, %d chars (%.1f %%)' % (
    len(all_h), dist_chars, sum(1 for h in all_h if h not in reach_h), dead_dist, 100 * dead_dist / dist_chars))
with open(os.path.join(out_dir, 'dead_modules.tsv'), 'w', encoding='utf-8') as fh:
    fh.write('project\tmodule file\tchars\tlines\n')
    for r in dead_rows:
        fh.write('%s\t%s\t%d\t%d\n' % r)
open(os.path.join(out_dir, 'dead_summary.txt'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
