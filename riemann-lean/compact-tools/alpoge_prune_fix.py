#!/usr/bin/env python3
"""alpoge_prune_fix.py - after a compile pass of a pruned tree: say which removed declarations or modules have to come back.

usage: python3 -I alpoge_prune_fix.py PASS_OUT CONES.tsv ORIG_SRC DROPPED.txt KEEP.txt KEEP_MODULES.txt

PASS_OUT       out folder of alpoge_subset_run.py for the pruned tree (summary.tsv, logs/)
CONES.tsv      output of AlpogeCones.lean;  ORIG_SRC the unpruned source tree;  DROPPED.txt the dropped modules written by alpoge_prune.py
KEEP.txt / KEEP_MODULES.txt   appended to (declaration names / module names that must stay)

For every module with status FAIL it reads the error messages: an unknown identifier or constant that is (the last component of) a removed declaration
brings that declaration back; an error of any other kind brings back the dropped modules the module imported in the original tree (they may carry
notation, syntax or instances that the text needs).  Prints what it added and the failures it could not explain.  Exit code 0 if it added nothing.
"""
import os, re, sys, collections
out, cones, orig_src, dropped_f, keep_f, keepm_f = sys.argv[1:7]
D = collections.defaultdict(list)           # last component -> full names
Dmod = {}
for l in open(cones, encoding='utf-8'):
    f = l.rstrip('\n').split('\t')
    if f[0] == 'D' and f[6] == '0':
        D[f[1].split('.')[-1]].append(f[1]); Dmod[f[1]] = f[2]
dropped = {x.strip() for x in open(dropped_f) if x.strip()} if os.path.exists(dropped_f) else set()
keep = {x.strip() for x in open(keep_f) if x.strip()} if os.path.exists(keep_f) else set()
keepm = {x.strip() for x in open(keepm_f) if x.strip()} if os.path.exists(keepm_f) else set()
IMP = re.compile(r'^(?:(?:public|meta)\s+)*import\s+(?:all\s+)?(\S+)\s*$', re.M)
UNK = re.compile(r"(?:[Uu]nknown (?:identifier|constant|namespace)|unknown (?:identifier|constant|namespace))\s*[`']([^`']+)[`']")
fails = []
for l in open(os.path.join(out, 'summary.tsv'), encoding='utf-8'):
    f = l.rstrip('\n').split('\t')
    if len(f) > 1 and f[1] in ('FAIL', 'TIMEOUT'): fails.append(f[0])
add_k = set(); add_m = set(); unexplained = []
for m in fails:
    log = open(os.path.join(out, 'logs', m + '.log'), encoding='utf-8', errors='replace').read()
    names = set(UNK.findall(log)); found = False
    for x in names:
        for cand in D.get(x.split('.')[-1], []):
            if cand not in keep: add_k.add(cand); found = True
    other = [ln for ln in log.split('\n') if ': error' in ln and not UNK.search(ln)]
    if not found:
        p = os.path.join(orig_src, *m.split('.')) + '.lean'
        imps = IMP.findall(open(p, encoding='utf-8').read()) if os.path.exists(p) else []
        dm = [x for x in imps if x in dropped and x not in keepm]
        if dm: add_m.update(dm)
        else: unexplained.append(m)
for m in sorted(add_k): print('keep declaration', m, '(' + Dmod.get(m, '?') + ')')
for m in sorted(add_m): print('keep module', m)
for m in unexplained: print('UNEXPLAINED', m)
if add_k: open(keep_f, 'a').write('\n'.join(sorted(add_k)) + '\n')
if add_m: open(keepm_f, 'a').write('\n'.join(sorted(add_m)) + '\n')
print('failures %d; declarations added %d; modules added %d; unexplained %d' % (len(fails), len(add_k), len(add_m), len(unexplained)))
sys.exit(0 if not (add_k or add_m) else 1)
