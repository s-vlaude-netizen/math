#!/usr/bin/env python3
"""Second pass over the two exports (python3 -I classify.py A B OUT): for every differing line pair, parse both as JSON and report which keys differ.
Classes: 'name-record' (a name table entry whose string differs), 'binder-name' (lam/forallE/letE identical except the "name" field), 'other'.
Also resolves binder-name ids to strings on both sides (names are in the table before first use)."""
import sys, json, collections
A, B, out = sys.argv[1:4]
names_a = {0: ''}; names_b = {0: ''}
def upd(names, o):
    i = o['in']
    if 'str' in o: names[i] = (names[o['str']['pre']] + '.' if o['str']['pre'] else '') + o['str']['str']
    else: names[i] = (names[o['num']['pre']] + '.' if o['num']['pre'] else '') + str(o['num']['i'])
cls = collections.Counter(); pairs = collections.Counter(); other = []
n = 0
with open(A, 'rb') as fa, open(B, 'rb') as fb:
    for x, y in zip(fa, fb):
        n += 1
        isname = x.startswith(b'{"in":')
        if isname:
            oa = json.loads(x); ob = json.loads(y) if y.startswith(b'{"in":') else None
            upd(names_a, oa)
            if ob is not None: upd(names_b, ob)
        if x == y: continue
        oa = json.loads(x); ob = json.loads(y)
        if 'in' in oa and 'in' in ob:
            cls['name-record'] += 1
            pairs[(names_a[oa['in']], names_b[ob['in']])] += 1
            continue
        done = False
        for k in ('lam', 'forallE', 'letE'):
            if k in oa and k in ob and oa.get('ie') == ob.get('ie'):
                da = dict(oa[k]); db = dict(ob[k]); na, nb = da.pop('name'), db.pop('name')
                if da == db:
                    cls['binder-name (' + k + ')'] += 1
                    pairs[('binder: ' + names_a.get(na, '?'), 'binder: ' + names_b.get(nb, '?'))] += 1
                    done = True
        if not done:
            cls['other'] += 1; other.append((n, x[:200], y[:200]))
with open(out, 'w') as o:
    o.write(f'lines {n}\nclasses: {dict(cls)}\n\n')
    for (a, b), c in pairs.most_common(): o.write(f'{c:5d}  {a}   ->   {b}\n')
    o.write('\nother:\n')
    for t in other[:20]: o.write(repr(t) + '\n')
print('lines', n, dict(cls))
