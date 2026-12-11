#!/usr/bin/env python3
"""leftover_scan.py TREE MAP [--allow=WORD,WORD...]

A check for after `rename_consts.py`.  Looks in the renamed code (comments blanked, strings kept) for identifiers that still have a component of an old name,
e.g. `latMiddleGram` after `latMiddleGram -> latMiddlePairingMatrix`.  The reference files (.ilean) do not record every use: names inside `aesop (add simp [..])` or
`simp +contextual [..]` lists and named arguments `(haar := ..)` are missed by `rename_consts.py`, and each one such is a compile error later.  Better to see them here.
  TREE   the renamed source tree
  MAP    the same `old<TAB>new` map that `rename_consts.py` used
  --allow=...  components that may remain, e.g. a name that Mathlib also has (`haar` for `MeasureTheory.Measure.haar`); look at those by hand once
Prints, per old component, the number of hits and a few places; exit status 1 if there is any hit that is not allowed."""
import collections, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tokenscore as ts


def blank_comments(s):
    """the text with every comment replaced by spaces (newlines kept, so that line numbers stay right)"""
    out, i, n = [], 0, len(s)
    blank = lambda t: re.sub(r'[^\n]', ' ', t)
    while True:
        m = ts.COMMENTISH.search(s, i)
        if not m:
            out.append(s[i:])
            break
        out.append(s[i:m.start()])
        t = m.group(0)
        if t.startswith('--'):
            out.append(blank(t))
            i = m.end()
        elif t == '/-':
            depth, j = 1, m.end()
            while depth and j < n:
                a, b = s.find('/-', j), s.find('-/', j)
                if b < 0:
                    j = n
                    break
                if 0 <= a < b:
                    depth += 1
                    j = a + 2
                else:
                    depth -= 1
                    j = b + 2
            out.append(blank(s[m.start():j]))
            i = j
        else:
            out.append(t)
            i = m.end()
    return ''.join(out)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    allow = set()
    for a in sys.argv[1:]:
        if a.startswith('--allow='):
            allow |= set(x for x in a[len('--allow='):].split(',') if x)
    if len(args) != 2:
        sys.exit(__doc__)
    tree, mapf = [os.path.expanduser(a) for a in args]
    old = set()
    for ln in open(mapf, encoding='utf-8'):
        ln = ln.rstrip('\n')
        if not ln or ln.startswith('#'):
            continue
        o, n = ln.split('\t')[:2]
        for x, y in zip(o.split('.'), n.split('.')):
            if x != y:
                old.add(x)
    old -= allow
    hits = collections.defaultdict(list)
    files = 0
    for dp, dn, fn in os.walk(tree):
        for f in sorted(fn):
            if not f.endswith('.lean'):
                continue
            files += 1
            path = os.path.join(dp, f)
            masked = blank_comments(open(path, encoding='utf-8').read())
            lines = masked.split('\n')
            for m in ts.TOKEN.finditer(masked):
                if m.lastgroup != 'id':
                    continue
                ln = masked.count('\n', 0, m.start())
                if lines[ln].lstrip().startswith('import '):     # module paths keep their names
                    continue
                for comp in m.group(0).split('.'):
                    if comp in old:
                        hits[comp].append((os.path.relpath(path, tree), ln + 1, lines[ln].strip()[:110]))
                        break
    total = sum(len(v) for v in hits.values())
    print('%d files, %d old components looked for (allowed: %s): %d hits for %d components' % (files, len(old), ','.join(sorted(allow)) or '-', total, len(hits)))
    for comp, v in sorted(hits.items(), key=lambda kv: -len(kv[1])):
        print('  %s: %d' % (comp, len(v)))
        for p, ln, text in v[:3]:
            print('      %s:%d  %s' % (p, ln, text))
    sys.exit(1 if total else 0)


if __name__ == '__main__':
    main()
