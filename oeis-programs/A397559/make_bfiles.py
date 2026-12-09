#!/usr/bin/env python3
"""Builds b397559.txt (n = 1..N, number of primitive supports) and b397551.txt (n = 0..N, repeated subset sums) from the sweep logs,
the published values (n <= 88 resp. n <= 56) and a397551_formula.py for n >= 57 with at least one balanced support.
usage: python3 -I make_bfiles.py            (reads published.txt, out_89_110.txt, out_256_111_160.log; writes the b-files and formula_cache.json)"""
import re, json, os, sys, importlib.util
spec = importlib.util.spec_from_file_location('f551', 'a397551_formula.py'); f = importlib.util.module_from_spec(spec); spec.loader.exec_module(f)
pub559 = [int(x) for x in open('published.txt').read().strip().split(',')]
pub551 = [int(x) for x in "0,0,0,0,0,0,0,0,0,0,0,0,1,8,16,0,0,0,0,0,2,0,160,0,16,0,0,0,256,1024,0,320,0,8192,2560,12,0,0,0,0,1040,15360,2560,0,32768,0,524288,524288,4096,0,32768,0,5242880,0,0,0,0".split(',')]
cnt = {n + 1: v for n, v in enumerate(pub559)}
src = {}
for fn in ['out_89_110.txt', 'out_256_111_160.log']:
    for line in open(fn):
        m = re.match(r'n=(\d+) count=(\d+)', line)
        if m:
            n, c = int(m.group(1)), int(m.group(2))
            if n in cnt and n > 88 and cnt[n] != c: print('CONFLICT', n, cnt[n], c)
            cnt[n] = c
N = 0
while (N + 1) in cnt: N += 1
cache = json.load(open('formula_cache.json')) if os.path.exists('formula_cache.json') else {}
val = {}
for n in range(1, N + 1):
    if n < len(pub551) and n <= 56: val[n] = pub551[n]
    if cnt[n] == 0:
        if n > 56: val[n] = 0
        else: assert pub551[n] == 0, n
        continue
    if str(n) not in cache:
        v, st = f.value(n)
        cache[str(n)] = [v, st]
        json.dump(cache, open('formula_cache.json', 'w'))
    v, st = cache[str(n)]
    if n <= 56:
        assert v == pub551[n], ('formula disagrees with published value', n, v, pub551[n])
    else:
        assert st.startswith('exact'), (n, st)
        val[n] = v
val[0] = 0
with open('b397559.txt', 'w') as g:
    for n in range(1, N + 1): g.write('%d %d\n' % (n, cnt[n]))
with open('b397551.txt', 'w') as g:
    for n in range(0, N + 1): g.write('%d %d\n' % (n, val[n]))
print('N =', N)
print('A397559 new terms n=89..%d:' % N, ','.join(str(cnt[n]) for n in range(89, N + 1)))
print('A397551 nonzero new terms:', {n: val[n] for n in range(57, N + 1) if val[n]})
