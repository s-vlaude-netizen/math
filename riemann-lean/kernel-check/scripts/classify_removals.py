#!/usr/bin/env python3
"""usage: python3 -I classify_removals.py SRCROOT REMOVABLE.tsv : first keyword of every block that the closure analysis calls dead (for the notes)."""
import sys, re, collections
src, rem = sys.argv[1:3]
cnt = collections.Counter(); rows = []
for l in open(rem, encoding='utf8'):
    if not l.strip(): continue
    m, s, e, names = l.rstrip('\n').split('\t'); s = int(s); e = int(e)
    text = open(f"{src}/src/{m.replace('.', '/')}.lean", encoding='utf8').read().split('\n')[s-1:e]
    t = '\n'.join(text)
    t = re.sub(r'/-.*?-/', '', t, flags=re.S)           # drop doc comments
    attrs = ' '.join(re.findall(r'@\[[^\]]*\]', t))
    t2 = re.sub(r'@\[[^\]]*\]', '', t).strip()
    t2 = re.sub(r'^(private|protected|noncomputable|unsafe|partial|local|scoped)\s+', '', t2)
    kw = re.match(r'[a-zA-Z_]+', t2)
    kw = kw.group(0) if kw else '?'
    rfl = ':= rfl' in t or 'by rfl' in t
    key = kw + (' [with attribute]' if attrs else '') + (' [:= rfl]' if rfl and kw in ('lemma', 'theorem') else '')
    cnt[key] += 1
for k, v in sorted(cnt.items(), key=lambda kv: -kv[1]): print(f'{v:4d}  {k}')
print('total blocks', sum(cnt.values()))
