#!/usr/bin/env python3
"""Streaming scan of an NDJSON export (lean4export format 3.x): writes one line `kind<TAB>name` per declared constant
(inductive types, constructors and recursors included, with their own kinds), sorted, and prints record counts.
usage: python3 -I export_names.py EXPORT.ndjson OUT.tsv
Only name records and declaration records are parsed as JSON; the (hundred million) level/expression records are skipped by prefix."""
import sys, json, collections
src, out = sys.argv[1:3]
names = ['']                       # id -> full name, 0 = anonymous
decl = []                          # (kind, name id)
counts = collections.Counter()
KINDS = ('{"axiom"', '{"def"', '{"thm"', '{"opaque"', '{"quot"', '{"inductive"')
with open(src, 'rb') as f:
    for raw in f:
        if raw.startswith(b'{"ie"') or raw.startswith(b'{"il"'):
            counts['expr/level records'] += 1; continue
        line = raw.decode('utf8')
        if line.startswith('{"in"'):
            o = json.loads(line); i = o['in']
            if 'str' in o: pre = o['str']['pre']; s = o['str']['str']; names.append((names[pre] + '.' if pre else '') + s)
            else:          pre = o['num']['pre']; k = o['num']['i'];   names.append((names[pre] + '.' if pre else '') + str(k))
            assert i == len(names) - 1
            counts['name records'] += 1; continue
        if line.startswith('{"meta"'):
            counts['meta'] += 1; print('meta:', line.strip()[:300]); continue
        o = json.loads(line)
        for k in ('axiom', 'def', 'thm', 'opaque', 'quot', 'inductive'):
            if k in o:
                d = o[k]; counts['decl records: ' + k] += 1
                if k == 'inductive':
                    for t in d.get('types', []): decl.append(('inductive', t['name']))
                    for c in d.get('ctors', []): decl.append(('ctor', c['name']))
                    for r in d.get('recs', []): decl.append(('rec', r['name']))
                else:
                    decl.append((k, d['name']))
                break
        else:
            counts['other record'] += 1
rows = sorted(f'{k}\t{names[n]}' for k, n in decl)
with open(out, 'w', encoding='utf8') as g:
    g.write('\n'.join(rows) + '\n')
for k, v in sorted(counts.items()): print(f'{k}: {v}')
print('declared constants:', len(rows))
