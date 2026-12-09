#!/usr/bin/env python3
"""ideas.py REF_SRC OTHER_SRC [--min N] [--out FILE]   every declaration of OTHER that is at least N tokens shorter than REF's, with the edit script (text only)"""
import difflib, os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import declcmp as dc
a = sys.argv[1:]
mn, out = 1, None
if '--min' in a:
    i = a.index('--min'); mn = int(a[i + 1]); del a[i:i + 2]
if '--out' in a:
    i = a.index('--out'); out = a[i + 1]; del a[i:i + 2]
ta, _ = dc.tree(os.path.expanduser(a[0]))
tb, _ = dc.tree(os.path.expanduser(a[1]))
rows = []
for key, la in ta.items():
    lb = tb.get(key)
    if not lb:
        continue
    pool = list(lb)
    rest = []
    for ma, ba in la:
        hit = next((i for i, (_, bb) in enumerate(pool) if bb == ba), None)
        if hit is not None:
            pool.pop(hit)
        else:
            rest.append((ma, ba))
    for ma, ba in rest:
        if not pool:
            break
        j = min(range(len(pool)), key=lambda i: abs(len(pool[i][1]) - len(ba)))
        mb, bb = pool.pop(j)
        d = len(bb) - len(ba)
        if d <= -mn:
            sm = difflib.SequenceMatcher(None, ba, bb, autojunk=False)
            ops = []
            for op, i1, i2, j1, j2 in sm.get_opcodes():
                if op != 'equal':
                    ops.append(f'{op[0]}:{" ".join(ba[i1:i2])[:90]!r}->{" ".join(bb[j1:j2])[:90]!r}')
            rows.append((d, key, ma, mb, ops))
rows.sort()
tot = sum(d for d, *_ in rows)
print(f'{len(rows)} declarations at least {mn} tokens shorter, {tot} tokens in all')
byfile = collections.Counter()
for d, key, ma, mb, ops in rows:
    byfile[ma] += d
if out:
    with open(out, 'w', encoding='utf-8') as f:
        f.write(f'{len(rows)} declarations, {tot} tokens\n')
        for d, key, ma, mb, ops in rows:
            f.write(f'{d:+5d} {key} [{ma}]\n')
            for o in ops[:6]:
                f.write('        ' + o + '\n')
print('top files:', byfile.most_common(8))
