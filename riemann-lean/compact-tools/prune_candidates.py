#!/usr/bin/env python3
"""prune_candidates.py USED_TSV SRCDIR [--git REPO REV]  -- estimate what unused `attribute [local simp] ...` items and unused `open` namespaces cost.

USED_TSV is written by UsedComps.lean (one line per module: olean path, name components referenced, namespace prefixes referenced).
A name is a pruning candidate if the module's declarations never refer to a constant whose name has that last component (attribute items) or
that namespace as a prefix (open lines).  Only candidates: the real test is a compile plus OleanDiff."""
import os, re, sys, subprocess, collections

used = {}
for l in open(sys.argv[1], encoding='utf-8'):
    p = l.rstrip('\n').split('\t')
    if len(p) < 3: continue
    rel = p[0].split('/lib/lean/')[1][:-6]
    used[rel] = (set(p[1].split()), set(p[2].split()))
src = sys.argv[2]
git = None
if '--git' in sys.argv:
    i = sys.argv.index('--git'); git = (sys.argv[i + 1], sys.argv[i + 2])

def read(rel):
    if git:
        return subprocess.run(['git', '-C', git[0], 'show', f'{git[1]}:src/{rel}.lean'], capture_output=True, text=True).stdout
    return open(os.path.join(src, rel + '.lean'), encoding='utf-8').read()

ATTR = re.compile(r"(?ms)^attribute\s*\[([^\]]*)\]\s*((?:[^\n]*\n)(?:[ \t]+[^\n]*\n)*)")
tot_items = tot_cand = chars_items = chars_cand = 0
open_names = open_cand = open_chars = open_cand_chars = 0
cand_lines = []
for rel in sorted(used):
    if rel not in used: continue
    comps, prefs = used[rel]
    text = read(rel)
    for m in ATTR.finditer(text):
        spec = m.group(1)
        if 'local' not in spec and 'simp' not in spec: continue
        if '-' in spec: continue
        items = m.group(2).split()
        for it in items:
            if it in ('←',): continue
            name = it.lstrip('←').strip()
            tot_items += 1; chars_items += len(it) + 1
            last = name.split('.')[-1]
            if last not in comps:
                tot_cand += 1; chars_cand += len(it) + 1
                cand_lines.append((rel, name))
    for m in re.finditer(r'(?m)^open\b([^\n]*)', text):
        words = [w for w in m.group(1).split() if w not in ('scoped', 'in')]
        if any(w in ('hiding', 'renaming') or w.startswith('(') for w in words): continue
        for w in words:
            open_names += 1; open_chars += len(w) + 1
            if w not in prefs:
                open_cand += 1; open_cand_chars += len(w) + 1
print(f'attribute items: {tot_items} ({chars_items} chars); not referenced by the module: {tot_cand} ({chars_cand} chars)')
print(f'opened namespaces: {open_names} ({open_chars} chars); never a prefix of a referenced constant: {open_cand} ({open_cand_chars} chars)')
c = collections.Counter(r for r, _ in cand_lines)
print('files with attribute candidates:', len(c))
