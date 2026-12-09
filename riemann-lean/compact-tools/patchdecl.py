#!/usr/bin/env python3
"""patchdecl.py OURS.lean THEIRS.lean NAME [NAME ...] [--write OUT]

Adopt another edition's version of some declarations: for each NAME (the name as written after the keyword, e.g. `Data.remainder_eq`) the declaration is located in both files,
the two token sequences are compared (raw tokens, `;` included, no synonyms), and every differing stretch of OURS is replaced by the text of THEIRS for that stretch, with
THEIRS's own line breaks; the indentation of the lines after the first is shifted by the column difference between the two starting points, so that a tactic block keeps its
alignment.  The rest of OURS is not touched.  Prints the replaced stretches and the token and character change; with --write the result goes to OUT (default: print only).
The result must be compiled (the isolated compile of `golf.py`) before it is believed: this tool only edits text, and a difference that the token diff pairs up
in an odd way (a kept token inside a replaced stretch) can still need a hand-made layout; round 3 of the record staged its three adoptions that way."""
import difflib, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hoist, tokenscore as ts

DECL = hoist.DECL | {'structure', 'class', 'inductive', 'example', 'opaque'}
CUT = {'end', 'namespace', 'section', 'import', 'universe', 'variable', 'attribute', 'export', 'mutual'}


def blank_comments(s):
    """the text with every comment replaced by blanks of the same length (newlines kept), so that offsets stay those of the original"""
    out, i, n = [], 0, len(s)
    blank = lambda seg: ''.join(c if c in '\n' else ' ' for c in seg)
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


def col(text, pos):
    """column of offset `pos` in its line"""
    return pos - (text.rfind('\n', 0, pos) + 1)


def reindent(seg, shift):
    """the lines of `seg` after the first, indented `shift` columns more (less if negative); blank lines are kept"""
    if shift == 0 or '\n' not in seg:
        return seg
    out = []
    for k, l in enumerate(seg.split('\n')):
        if k == 0 or not l.strip():
            out.append(l)
        else:
            out.append(' ' * max(0, len(l) - len(l.lstrip(' ')) + shift) + l.lstrip(' '))
    return '\n'.join(out)


def locate(text, toks, name):
    """(first token index, end token index) of the declaration `name`"""
    starts = [i for i, t in enumerate(toks) if t.t in DECL and (i == 0 or toks[i - 1].t != 'deriving')]
    for k, i in enumerate(starts):
        if i + 1 < len(toks) and toks[i + 1].t == name:
            j = starts[k + 1] if k + 1 < len(starts) else len(toks)
            for q in range(i + 1, j):
                if toks[q].t in CUT:
                    j = q
                    break
            # trailing modifiers/attributes of the next command do not belong to this one
            while j > i + 1 and toks[j - 1].t in hoist.MODS:
                j -= 1
            return i, j
    return None


def patch(ours, theirs, name):
    to, tt = hoist.lex(ours), hoist.lex(theirs)
    a, b = locate(ours, to, name), locate(theirs, tt, name)
    if not a or not b:
        raise SystemExit(f'{name}: not found (ours {a}, theirs {b})')
    ro, rt = to[a[0]:a[1]], tt[b[0]:b[1]]
    sm = difflib.SequenceMatcher(None, [t.t for t in ro], [t.t for t in rt], autojunk=False)
    edits = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == 'equal':
            continue
        if i1 < i2:
            s, e = ro[i1].s, ro[i2 - 1].e
        else:
            s = e = ro[i1].s if i1 < len(ro) else ro[-1].e
        shift = (col(ours, ro[i1].s) - col(theirs, rt[j1].s)) if j1 < j2 and i1 < len(ro) else 0
        new = reindent(theirs[rt[j1].s:rt[j2 - 1].e], shift) if j1 < j2 else ''
        if i1 == i2:                                   # insertion: keep the neighbours apart, with THEIRS's line break if it has one
            sep = theirs[rt[j2 - 1].e:rt[j2].s] if j2 < len(rt) else ' '
            if '\n' in sep:
                new = new + '\n' + ' ' * max(0, len(sep.rsplit('\n', 1)[1]) + shift)
            else:
                new = new + ' '
        elif j1 == j2:                                 # deletion: also take the blank before it, unless the kept text on both sides would run together
            if not (e < len(ours) and (ours[e].isalnum() or ours[e] in "_'.")):
                while s > 0 and ours[s - 1] in ' \t':
                    s -= 1
        edits.append((s, e, new, ' '.join(t.t for t in ro[i1:i2]), ' '.join(t.t for t in rt[j1:j2])))
    return edits


def main():
    a = sys.argv[1:]
    out = None
    if '--write' in a:
        i = a.index('--write')
        out = a[i + 1]
        del a[i:i + 2]
    ours = blank_comments(open(a[0], encoding='utf-8').read())
    theirs = blank_comments(open(a[1], encoding='utf-8').read())
    names = a[2:]
    text = ours
    all_edits = []
    for nm in names:
        for e in patch(ours, theirs, nm):
            all_edits.append(e)
    for s, e, new, old_t, new_t in all_edits:
        print(f'  [{s}:{e}] {old_t[:90]!r}  ->  {new_t[:90]!r}')
    for s, e, new, *_ in sorted(all_edits, reverse=True):
        text = text[:s] + new + text[e:]
    n0, n1 = len(hoist.lex(ours)), len(hoist.lex(text))
    c0, c1 = len(''.join(ours.split())), len(''.join(text.split()))
    print(f'tokens {n0} -> {n1} ({n1 - n0:+d}), non-whitespace characters {c0} -> {c1} ({c1 - c0:+d}), {len(all_edits)} replaced stretches')
    if out:
        open(out, 'w', encoding='utf-8').write(text)
        print('written to', out)


if __name__ == '__main__':
    main()
