#!/usr/bin/env python3
"""alpoge_prune_fix.py - after a compile pass of a pruned tree: say which removed declarations or modules have to come back.

usage: python3 -I alpoge_prune_fix.py PASS_OUT CONES.tsv ORIG_SRC DROPPED.txt KEEP.txt KEEP_MODULES.txt

PASS_OUT       out folder of alpoge_subset_run.py for the pruned tree (summary.tsv, logs/)
CONES.tsv      output of AlpogeCones.lean;  ORIG_SRC the unpruned source tree;  DROPPED.txt the dropped modules written by alpoge_prune.py
KEEP.txt / KEEP_MODULES.txt   appended to (declaration names / module names that must stay)

For every module with status FAIL it reads the error messages, in this order, until something is found:
  0. "The environment does not contain `NAME`" (invalid field / projection notation) where NAME is the full name of a removed declaration
     (private declarations count only for their own module and are matched without the `_private.<Module>.0.` prefix): it comes back;
  1. an unknown identifier, constant or namespace that is (the last component of) the name of a removed declaration: that declaration comes back;
  2. numbered ids (wNNNNNN, vNNNNNN) written in the error messages that are names of removed declarations: those come back;
  3. the dropped modules the failing module imported in the original tree: they come back whole (they may carry notation, syntax or instances);
  4. every removed declaration of the failing module itself.
Prints what it added.  Exit code 0 if it added nothing.
"""
import os, re, sys, collections
out, cones, orig_src, dropped_f, keep_f, keepm_f = sys.argv[1:7]
PRIV = re.compile(r'^_private\.[A-Za-z0-9_.]+?\.0\.')       # _private.<Module>.0.   (a private name is visible in its own module only)
D = collections.defaultdict(list)           # last component -> full names
Dstrip = collections.defaultdict(list)      # full name without the private prefix -> full names
Dmod = {}; Dby_mod = collections.defaultdict(list)
for l in open(cones, encoding='utf-8'):
    f = l.rstrip('\n').split('\t')
    if f[0] == 'D' and f[6] == '0':
        D[f[1].split('.')[-1]].append(f[1]); Dmod[f[1]] = f[2]; Dby_mod[f[2]].append(f[1])
        Dstrip[PRIV.sub('', f[1])].append(f[1])
def visible(c, m): return not c.startswith('_private.') or Dmod[c] == m
def rd(p): return {x.strip() for x in open(p) if x.strip()} if os.path.exists(p) else set()
dropped = rd(dropped_f); keep = rd(keep_f); keepm = rd(keepm_f)
IMP = re.compile(r'^(?:(?:public|meta)\s+)*import\s+(?:all\s+)?(\S+)\s*$', re.M)
DNC = re.compile(r"environment does not contain\s*`([^`]+)`")
UNK = re.compile(r"[Uu]nknown (?:identifier|constant|namespace)\s*(?:`([^`]+)`|'([^']+)')")
ID = re.compile(r'\b[wv]\d{6}\b')
fails = []
for l in open(os.path.join(out, 'summary.tsv'), encoding='utf-8'):
    f = l.rstrip('\n').split('\t')
    if len(f) > 1 and f[1] in ('FAIL', 'TIMEOUT'): fails.append(f[0])
add_k = set(); add_m = set(); how = collections.Counter()
for m in fails:
    log = open(os.path.join(out, 'logs', m + '.log'), encoding='utf-8', errors='replace').read()
    full = {c for x in DNC.findall(log) for c in Dstrip.get(x, []) if c not in keep and visible(c, m)}
    if full: add_k |= full; how['field of a removed declaration'] += 1; continue
    names = {a or b for a, b in UNK.findall(log)}
    got = {c for x in names for c in D.get(x.split('.')[-1], []) if c not in keep and visible(c, m)}
    if got: add_k |= got; how['unknown name'] += 1; continue
    ids = set(ID.findall(log))
    got = {c for x in ids for c in D.get(x, []) if c not in keep and visible(c, m)}
    if got: add_k |= got; how['id in message'] += 1; continue
    p = os.path.join(orig_src, *m.split('.')) + '.lean'
    imps = IMP.findall(open(p, encoding='utf-8').read()) if os.path.exists(p) else []
    dm = {x for x in imps if x in dropped and x not in keepm}
    if dm: add_m |= dm; how['dropped import'] += 1; continue
    got = {c for c in Dby_mod.get(m, []) if c not in keep}
    if got: add_k |= got; how['own declarations'] += 1; continue
    how['UNEXPLAINED ' + m] += 1
for m in sorted(add_k): print('keep declaration', m, '(' + Dmod.get(m, '?') + ')')
for m in sorted(add_m): print('keep module', m)
if add_k: open(keep_f, 'a').write('\n'.join(sorted(add_k)) + '\n')
if add_m: open(keepm_f, 'a').write('\n'.join(sorted(add_m)) + '\n')
print('failures %d; declarations added %d; modules added %d; ways: %s' % (len(fails), len(add_k), len(add_m), dict(how)))
sys.exit(0 if not (add_k or add_m) else 1)
