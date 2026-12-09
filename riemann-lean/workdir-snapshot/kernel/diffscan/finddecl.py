#!/usr/bin/env python3
"""python3 -I finddecl.py A B OUT : lockstep scan of two export files (same number of lines). For every line pair that differs and is a
lam/forallE record identical except for the binder-name id, remember it; the next declaration record (thm/def/opaque/axiom) in A is
reported with the binder names on both sides. Output: one line per difference: line number, binder A -> binder B, declaration name in A and in B."""
import sys, json, re, collections
A, B, out = sys.argv[1:4]
names_a = {0: ''}; names_b = {0: ''}
def upd(names, o):
    i = o['in']
    if 'str' in o: names[i] = (names[o['str']['pre']] + '.' if o['str']['pre'] else '') + o['str']['str']
    else: names[i] = (names[o['num']['pre']] + '.' if o['num']['pre'] else '') + str(o['num']['i'])
nm = re.compile(rb'"name":(\d+)')
pend = []; res = []; n = 0
decl_prefix = (b'{"thm":', b'{"def":', b'{"opaque":', b'{"axiom":')
with open(A, 'rb') as fa, open(B, 'rb') as fb:
    for x, y in zip(fa, fb):
        n += 1
        if x.startswith(b'{"in":'):
            upd(names_a, json.loads(x))
            if y.startswith(b'{"in":'): upd(names_b, json.loads(y))
            if x != y: pass
            continue
        if x != y:
            oa = json.loads(x); ob = json.loads(y)
            for k in ('lam', 'forallE'):
                if k in oa and k in ob:
                    da = dict(oa[k]); db = dict(ob[k]); na, nb = da.pop('name'), db.pop('name')
                    if da == db: pend.append((n, names_a.get(na, '?'), names_b.get(nb, '?')))
            continue
        if pend and x.startswith(decl_prefix):
            ma = nm.search(x)
            da = names_a.get(int(ma.group(1)), '?') if ma else '?'
            mb = nm.search(y); db = names_b.get(int(mb.group(1)), '?') if mb else '?'
            for (ln, ba, bb) in pend: res.append((ln, ba, bb, da, db))
            pend = []
        if n % 20000000 == 0: print('...', n, flush=True)
# a declaration record may itself differ (not expected); flush leftovers
for (ln, ba, bb) in pend: res.append((ln, ba, bb, '(no declaration after)', ''))
with open(out, 'w') as o:
    for r in res: o.write('%d\t%s -> %s\t%s\t%s\n' % r)
c = collections.Counter(r[3] for r in res)
print('differences:', len(res), ' distinct declarations:', len(c))
for d, k in c.most_common(): print(k, d)
