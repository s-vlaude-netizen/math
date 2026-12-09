#!/usr/bin/env python3
"""Analyse closure_all.tsv / project_all.tsv written by Closure.lean.  usage: python3 -I analyze_closure.py KERNELDIR [SRCDIR]"""
import sys, os, collections, re

kdir = sys.argv[1]
src = sys.argv[2] if len(sys.argv) > 2 else None

clos = [l.rstrip('\n').split('\t') for l in open(os.path.join(kdir, 'closure_all.tsv')) if l.strip()]
proj = [l.rstrip('\n').split('\t') for l in open(os.path.join(kdir, 'project_all.tsv')) if l.strip()]

def origin(m):
    r = m.split('.')[0]
    if r in ('Lib', 'New', 'Main', 'Statements'): return 'project'
    if r in ('Init', 'Lean', 'Std'): return 'core'
    if r == 'Mathlib': return 'Mathlib'
    return 'other-package'

by = collections.Counter(origin(m) for _, m, _ in clos)
print('closure total', len(clos), dict(by))
kinds = collections.Counter(k for k, _, _ in clos)
print('closure kinds', dict(kinds))
mods_clos = collections.Counter(m for _, m, _ in clos if origin(m) == 'project')
print('project modules with >=1 constant in the closure:', len(mods_clos))

# project constants
tot = collections.Counter(); live = collections.Counter(); modtot = collections.Counter(); modlive = collections.Counter()
blocks = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0, set()]))  # module -> (s,e) -> [n, nlive, kinds]
for inclo, kind, mod, name, s, e in proj:
    inclo = int(inclo); s = int(s); e = int(e)
    tot[kind] += 1; live[kind] += inclo
    modtot[mod] += 1; modlive[mod] += inclo
    if s > 0:
        b = blocks[mod][(s, e)]
        b[0] += 1; b[1] += inclo; b[2].add(kind)
print('project constants', sum(tot.values()), 'in closure', sum(live.values()))
for k in sorted(tot): print(f'  {k:8s} total {tot[k]:8d}  in closure {live[k]:8d}  dead {tot[k]-live[k]:8d}')

dead_mods = [m for m in modtot if modlive[m] == 0]
print('project modules in the build:', len(modtot), ' with NO constant in the closure:', len(dead_mods))
for m in sorted(dead_mods)[:60]: print('   ', m, modtot[m])

# source blocks
nblocks = sum(len(b) for b in blocks.values())
deadblocks = {m: [(se, v) for se, v in b.items() if v[1] == 0] for m, b in blocks.items()}
ndead = sum(len(v) for v in deadblocks.values())
deadlines = sum(se[1] - se[0] + 1 for v in deadblocks.values() for se, _ in v)
print('source blocks (distinct declaration ranges):', nblocks, ' dead:', ndead, ' dead lines (sum of ranges):', deadlines)
if src:
    nl = 0
    for dirpath, _, fs in os.walk(src):
        for f in fs:
            if f.endswith('.lean'):
                nl += sum(1 for _ in open(os.path.join(dirpath, f), encoding='utf8', errors='replace'))
    print('total lines in', src, nl)
top = sorted(((sum(se[1] - se[0] + 1 for se, _ in v), m, len(v)) for m, v in deadblocks.items()), reverse=True)[:25]
print('modules with most dead lines:')
for n, m, c in top: print(f'  {n:6d} lines in {c:4d} blocks: {m}')
