#!/usr/bin/env python3
"""Make the `compacter` copy of the GRH compact edition:  python3 -I make_compacter.py SRCROOT DSTROOT REMOVABLE.tsv

SRCROOT  = .../grh-compact          (read only)
DSTROOT  = .../grh-compacter        (created; must not exist or be empty)
REMOVABLE.tsv  = lines  Module \t startLine \t endLine \t names   (dead top-level declarations found by Closure.lean)

Steps per file of SRCROOT/src:
  1. delete the listed dead declarations (line ranges of the ORIGINAL file),
  2. strip comments and blank lines (strip_comments.strip), except in Statements.lean and Main.lean, which are copied verbatim,
Other files copied unchanged: lakefile.toml, lake-manifest.json, lean-toolchain, Challenge.lean, comparator.json, scripts/, LICENSE, NOTICE.
"""
import os, sys, shutil, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import strip_comments

src, dst, rem = sys.argv[1:4]
assert not os.path.exists(dst) or not os.listdir(dst), 'destination not empty'
removals = collections.defaultdict(list)
for l in open(rem, encoding='utf8'):
    if not l.strip(): continue
    m, s, e, names = l.rstrip('\n').split('\t')
    removals[m].append((int(s), int(e), names))

KEEP_VERBATIM = {'Statements.lean', 'Main.lean'}
stat = collections.Counter()
for dp, dn, fs in os.walk(os.path.join(src, 'src')):
    for f in fs:
        if not f.endswith('.lean'): continue
        p = os.path.join(dp, f)
        rel = os.path.relpath(p, os.path.join(src, 'src'))
        mod = rel[:-5].replace(os.sep, '.')
        text = open(p, encoding='utf8').read()
        text_in = text
        lines = text.split('\n')
        n_before = len(lines)
        for s, e, names in sorted(removals.get(mod, []), reverse=True):
            assert 1 <= s <= e <= len(lines), (mod, s, e)
            del lines[s - 1:e]
            stat['removed_decls'] += 1; stat['removed_lines'] += e - s + 1
        text = '\n'.join(lines)
        if rel not in KEEP_VERBATIM:
            text, _ = strip_comments.strip(text)
        q = os.path.join(dst, 'src', rel)
        os.makedirs(os.path.dirname(q), exist_ok=True)
        open(q, 'w', encoding='utf8').write(text)
        stat['files'] += 1
        stat['lines_in'] += text_in.count('\n')
        stat['lines_out'] += text.count('\n')
for name in ('lakefile.toml', 'lake-manifest.json', 'lean-toolchain', 'Challenge.lean', 'comparator.json', 'LICENSE', 'NOTICE'):
    shutil.copy2(os.path.join(src, name), os.path.join(dst, name))
os.makedirs(os.path.join(dst, 'scripts'), exist_ok=True)
for f in os.listdir(os.path.join(src, 'scripts')):
    shutil.copy2(os.path.join(src, 'scripts', f), os.path.join(dst, 'scripts', f))
print(dict(stat))
