#!/usr/bin/env python3
"""alpoge_rename.py - print a Lean source file with numbered atoms (w123456 / v123456) replaced by proposed names.
Read-only: it prints to stdout and never writes the source. Names files are tab separated:
    atom  <TAB>  name  [<TAB>  scope]          (lines starting with # are ignored)
scope = comma separated module names (e.g. P.M22562,P.M84431); empty = valid everywhere. Atoms are reused for unrelated
things in different modules, so only names recovered from the authors' bridge files (names_certain.tsv) are global.
usage: python3 -I alpoge_rename.py [--module P.Mxxxxx] NAMES.tsv [NAMES2.tsv ...] -- FILE
"""
import os, re, sys
a = sys.argv[1:]
module = None
if a and a[0] == '--module':
    module = a[1]; a = a[2:]
i = a.index('--'); name_files, path = a[:i], a[i + 1]
if module is None:
    rel = os.path.relpath(path, os.path.dirname(os.path.dirname(path)))
    module = rel[:-5].replace('/', '.')
names = {}
for nf in name_files:
    for ln in open(nf, encoding='utf-8'):
        if ln.startswith('#') or not ln.strip():
            continue
        c = ln.rstrip('\n').split('\t')
        if len(c) >= 2 and c[1]:
            scope = [m for m in (c[2].split(',') if len(c) > 2 else []) if m]
            if not scope or module in scope:
                names[c[0]] = c[1]
text = open(path, encoding='utf-8', errors='replace').read()
sys.stdout.write(re.sub(r'\b[wv]\d{6}\b', lambda m: names.get(m.group(0), m.group(0)), text))
