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
emit = sys.argv[sys.argv.index('--emit') + 1] if '--emit' in sys.argv else None
max_open = int(sys.argv[sys.argv.index('--max-open') + 1]) if '--max-open' in sys.argv else 2; max_free = int(sys.argv[sys.argv.index('--max-free') + 1]) if '--max-free' in sys.argv else 1; min_proof = int(sys.argv[sys.argv.index('--min-proof') + 1]) if '--min-proof' in sys.argv else 25; keep_mention = '--keep-mention' in sys.argv
stats = collections.Counter()
cand = []
for r in rows:
    if r['free'] > max_free or r['open'] > max_open or r['sB'] == 0 or r['sA'] == 0:
        stats['too many open hypotheses / free arguments, or no source range'] += 1; continue
    if not ((r['mA'] == r['mB'] and r['sA'] < r['sB']) or (r['mA'] in reach(r['mB']))):
        stats['A is not available in B\'s module'] += 1; continue
    tb = lines_of(r['mB'], r['sB'], r['eB'])
    short = r['A'].split('.')[-1]
    if not keep_mention and re.search(r'(?<![\w.])(?:[\w.]*\.)?' + re.escape(short) + r'(?![\w])', tb):
        stats['B already mentions A'] += 1; continue
    pt, tt = proof_tokens(tb)
    if pt < min_proof:
        stats['B\'s proof is shorter than the minimum'] += 1; continue
    r['proof_tokens'], r['tokens'] = pt, tt
    cand.append(r)
cand.sort(key=lambda r: -r['proof_tokens'])
print('dropped: ' + '; '.join(f'{k}: {v}' for k, v in stats.items()))
print(f'candidates (A available, B does not mention A, B proof >= 25 tokens, open <= 2, free <= 1): {len(cand)}; upper bound if each B proof became `A ..`: {sum(max(0, r["proof_tokens"] - 8) for r in cand)} tokens')
for r in cand[:top]:
    print(f"  B {r['B']} ({r['mB']}:{r['sB']}-{r['eB']}, proof {r['proof_tokens']} tokens)  <=  A {r['A']} ({r['mA']}:{r['sA']}-{r['eA']})  open={r['open']} free={r['free']}")
if emit:                                   # the format of FuzzyMatch.lean's fuzzy_match.tsv that golf.py's `lib` variants read
    with open(emit, 'w', encoding='utf-8') as fh:
        by = collections.defaultdict(list)
        for r in cand:
            by[(r['mB'], r['B'], r['sB'], r['eB'], r['proof_tokens'])].append(r['A'])
        for (m, b, s0, e0, pt), As in by.items():
            fh.write(f"{m}\t{b}\t{s0}\t{e0}\t{pt}\t0\t{' '.join(As)}\n")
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
