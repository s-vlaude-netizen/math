#!/usr/bin/env python3
"""showdiff.py KEYREGEX SRC_A SRC_B [--max N]   token-level diff of the declarations whose key matches, between two trees (A = reference, B = other)"""
import difflib, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import declcmp as dc
a = sys.argv[1:]
mx = 6
if '--max' in a:
    i = a.index('--max'); mx = int(a[i + 1]); del a[i:i + 2]
pat, pa, pb = a[0], os.path.expanduser(a[1]), os.path.expanduser(a[2])
ta, _ = dc.tree(pa)
tb, _ = dc.tree(pb)
shown = 0
for key in sorted(ta):
    if not re.search(pat, key) or key not in tb:
        continue
    for (ma, ba), (mb, bb) in zip(ta[key], tb[key]):
        if ba == bb:
            continue
        print(f'##### {key}   A: {ma} ({len(ba)} tokens)   B: {mb} ({len(bb)} tokens)')
        sm = difflib.SequenceMatcher(None, ba, bb, autojunk=False)
        for op, i1, i2, j1, j2 in sm.get_opcodes():
            if op == 'equal':
                continue
            ctx = ' '.join(ba[max(0, i1 - 4):i1])
            print(f'  [{op}] ...{ctx} | A: {" ".join(ba[i1:i2])!r}  ->  B: {" ".join(bb[j1:j2])!r}')
        shown += 1
        if shown >= mx:
            sys.exit(0)
