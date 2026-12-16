#!/usr/bin/env python3
"""alpoge_invalidate.py - before re-running alpoge_subset_run.py on a changed tree: forget the results that the change makes stale.

usage: python3 -I alpoge_invalidate.py PASS_OUT NEW_SRC

PASS_OUT is the out folder of an earlier pass (PASS_OUT/src holds the sources it compiled, PASS_OUT/logs/<M>.status its results);
NEW_SRC is the new source tree (the `src` folder of the root that the next pass reads).  A module whose text differs from the earlier pass or is
new, and every module that imports it (directly or not), loses its .status file, so that the resumable driver compiles it again; the rest stays.
Prints how many modules were invalidated.  Reads text only.
"""
import os, re, sys, collections
out, new = sys.argv[1:3]
IMP = re.compile(r'^(?:(?:public|meta)\s+)*import\s+(?:all\s+)?(\S+)', re.M)
def tree(root):
    d = {}
    for dp, dn, fn in os.walk(root):
        for f in fn:
            if f.endswith('.lean'):
                d[os.path.relpath(os.path.join(dp, f), root)[:-5].replace(os.sep, '.')] = open(os.path.join(dp, f), encoding='utf-8').read()
    return d
old_t = tree(os.path.join(out, 'src')) if os.path.isdir(os.path.join(out, 'src')) else {}
new_t = tree(new)
changed = {m for m, t in new_t.items() if old_t.get(m) != t}
users = collections.defaultdict(set)
for m, t in new_t.items():
    for x in IMP.findall(t): users[x].add(m)
stale = set(changed); stack = list(changed)
while stack:
    x = stack.pop()
    for y in users.get(x, ()):
        if y not in stale: stale.add(y); stack.append(y)
n = 0
for m in stale:
    p = os.path.join(out, 'logs', m + '.status')
    if os.path.exists(p): os.remove(p); n += 1
for p in os.listdir(os.path.join(out, 'logs')) if os.path.isdir(os.path.join(out, 'logs')) else []:
    if p.endswith('.status') and p[:-7] not in new_t: os.remove(os.path.join(out, 'logs', p))
print('modules in the new tree %d, text changed or new %d, invalidated with their importers %d (statuses removed: %d)' % (len(new_t), len(changed), len(stale), n))
