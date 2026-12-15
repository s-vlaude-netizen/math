#!/usr/bin/env python3
"""spec_report.py SRC SPEC_DIR [--top 25]  -- reads spec.tsv and dup_defs.tsv written by Specialise.lean (see specialise.sh) and ranks the candidates.

SRC is the source folder of the project that was scanned (the same tree: line numbers refer to it).  For every pair (B, A) where the statement of B is an instance of the
statement of A (open = free = 0: A's hypotheses are all among B's), B's own proof is redundant if A can be used from B's module (A's module is imported, directly or
not, by B's module, or both are in one module and A comes first).  The saving estimate is the number of tokens of B's proof (the text after the first `:=` of its source range)
minus 8 for the call `:= A ..`.  Duplicate definitions: all members of a group but one, the tokens of the later ones' bodies minus 4."""
import os, re, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clones as cl

src, spec = sys.argv[1], sys.argv[2]
top = int(sys.argv[sys.argv.index('--top') + 1]) if '--top' in sys.argv else 25
IMP = re.compile(r'^import\s+(\S+)', re.M)


def path_of(mod):
    return os.path.join(src, *mod.split('.')) + '.lean'


imports = {}
for p in cl.lean_files(src):
    mod = os.path.relpath(p, src)[:-5].replace(os.sep, '.')
    imports[mod] = [m for m in IMP.findall(open(p, encoding='utf-8').read()) if m.split('.')[0] in ('Lib', 'New', 'Main', 'Statements')]
memo = {}


def reach(m):
    if m in memo:
        return memo[m]
    memo[m] = set()
    r = set()
    for d in imports.get(m, []):
        r.add(d); r |= reach(d)
    memo[m] = r
    return r


texts = {}


def lines_of(mod, a, b):
    if mod not in texts:
        try:
            texts[mod] = cl.strip_comments(open(path_of(mod), encoding='utf-8').read()).split('\n')
        except OSError:
            texts[mod] = []
    return '\n'.join(texts[mod][a - 1:b]) if a > 0 else ''


def proof_tokens(text):
    i = text.find(':=')
    body = text[i + 2:] if i >= 0 else text
    return len(cl.TOK.findall(body)), len(cl.TOK.findall(text))


rows = []
p = os.path.join(spec, 'spec.tsv')
if os.path.exists(p):
    for ln in open(p, encoding='utf-8'):
        f = ln.rstrip('\n').split('\t')
        if len(f) < 12:
            continue
        B, mB, sB, eB, A, mA, sA, eA = f[:8]
        a, o, fr, same = (int(x) for x in f[8:12])
        rows.append(dict(B=B, mB=mB, sB=int(sB), eB=int(eB), A=A, mA=mA, sA=int(sA), eA=int(eA), assigned=a, open=o, free=fr, same=same))
print(f'specialisation pairs: {len(rows)}; with open = free = 0: {sum(1 for r in rows if r["open"] == 0 and r["free"] == 0)}; same statement: {sum(r["same"] for r in rows)}')
good = []
for r in rows:
    if r['open'] or r['free'] or r['sB'] == 0 or r['sA'] == 0:
        continue
    ok = (r['mA'] == r['mB'] and r['sA'] < r['sB']) or (r['mA'] in reach(r['mB']))
    if not ok:
        continue
    pt, tt = proof_tokens(lines_of(r['mB'], r['sB'], r['eB']))
    r['proof_tokens'], r['tokens'] = pt, tt
    good.append(r)
best = {}
for r in good:                                   # per B keep the pair with the shortest A statement (the most general)
    if r['B'] not in best or r['proof_tokens'] > best[r['B']]['proof_tokens']:
        best[r['B']] = r
cand = sorted(best.values(), key=lambda r: -r['proof_tokens'])
sav = sum(max(0, r['proof_tokens'] - 8) for r in cand)
print(f'usable pairs (A importable from B): {len(good)}; distinct B: {len(cand)}; estimated saving if every B became `:= A ..`: {sav} tokens')
for r in cand[:top]:
    print(f"  B {r['B']} ({r['mB']}:{r['sB']}-{r['eB']}, proof {r['proof_tokens']} tokens)  <=  A {r['A']} ({r['mA']}:{r['sA']}-{r['eA']})  open={r['open']} same={r['same']}")
p = os.path.join(spec, 'dup_defs.tsv')
if os.path.exists(p):
    g = collections.defaultdict(list)
    for ln in open(p, encoding='utf-8'):
        f = ln.rstrip('\n').split('\t')
        if len(f) >= 5:
            g[f[0]].append((f[1], f[2], int(f[3]), int(f[4])))
    tot = 0
    print(f'\nduplicate definition groups: {len(g)}')
    for k, mem in sorted(g.items(), key=lambda kv: -len(kv[1]))[:top]:
        toks = [len(cl.TOK.findall(lines_of(m, s, e))) for m, n, s, e in mem]
        tot += sum(toks) - max(toks)
        print('  ' + ' | '.join(f'{n} ({m}:{s}-{e}, {t} tokens)' for (m, n, s, e), t in zip(mem, toks)))
    print(f'  all but the largest member of each group: {tot} tokens')
