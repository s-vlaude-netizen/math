#!/usr/bin/env python3
"""usage: rename_docs.py SRC OUT MAP.tsv

Second half of the functional renaming (the first half is rename_consts.py, which rewrites the code from the exact references of a build): the prose in
the comments of an already renamed tree still speaks of the old names, so every backticked identifier in a comment is rewritten as well.

MAP.tsv is the name map of make_name_map.py (old full name <TAB> new full name).  An identifier in a comment is replaced only when it is a whole name or a
dotted tail of a name in the map (`Lift.KummerChart.JumpLattice.forms`, `KummerChart.JumpLattice`, `KummerChart`) and the tail maps to one new tail
only, so references to Mathlib are left alone.  Words in running prose without backticks (a "Hecke character") keep their historical wording: it is
the bridge to the literature.  The code is not touched: per file the token stream outside the comments must stay identical, otherwise the file is copied
unchanged.  Prints the number of identifiers rewritten and the number of files changed."""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tokenscore as ts

COMMENT = re.compile(r'/-.*?-/|(?<![-\w])--[^\n]*', re.S)
SPAN = re.compile(r'`([^`\n]+)`')
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_'.]*")


def build_index(path):
    cand = {}
    for ln in open(path, encoding='utf-8'):
        f = ln.rstrip('\n').split('\t')
        if len(f) < 2 or f[0] == f[1]:
            continue
        o, n = f[0].split('.'), f[1].split('.')
        if len(o) != len(n):
            continue
        for k in range(1, len(o) + 1):
            so, sn = '.'.join(o[-k:]), '.'.join(n[-k:])
            if so != sn:
                cand.setdefault(so, set()).add(sn)
    return {so: next(iter(sn)) for so, sn in cand.items() if len(sn) == 1}


def rewrite_comment(text, index, counter):
    def ident(m):
        t = m.group(0)
        core = t.rstrip('.')
        new = index.get(core)
        if new is None:
            return t
        counter[0] += 1
        return new + t[len(core):]
    return SPAN.sub(lambda s: '`' + IDENT.sub(ident, s.group(1)) + '`', text)


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    src, out, mp = sys.argv[1:]
    index = build_index(mp)
    files = changed = 0
    counter = [0]
    for dp, dn, fn in sorted(os.walk(src)):
        for f in sorted(fn):
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, src)
            q = os.path.join(out, rel)
            os.makedirs(os.path.dirname(q), exist_ok=True)
            t = open(p, encoding='utf-8').read() if f.endswith('.lean') else None
            if t is None:
                open(q, 'wb').write(open(p, 'rb').read())
                continue
            files += 1
            before = counter[0]
            new = COMMENT.sub(lambda m: rewrite_comment(m.group(0), index, counter), t)
            if new != t and ts.tokens(ts.strip_comments(new)) != ts.tokens(ts.strip_comments(t)):
                counter[0] = before
                new = t
            if new != t:
                changed += 1
            open(q, 'w', encoding='utf-8').write(new)
    print('comment identifiers rewritten: %d in %d of %d files (index of %d name tails)' % (counter[0], changed, files, len(index)))


if __name__ == '__main__':
    main()
