#!/usr/bin/env python3
"""declcmp.py --base LABEL=SRC OTHER_LABEL=SRC ... [--out FILE]

Declaration by declaration comparison of Lean source trees (text only, no Lean): which declarations of an edition differ from the base edition by more than layout and
spelling of `;`, `lemma`/`theorem`, `λ`/`fun`, `↦`/`=>`, and by how many tokens.  A declaration is a chunk that starts at a command keyword in column 0 (a modifier or an
attribute may come first); its key is the first name after the keyword.  Chunks with the same key are paired by equality first and then by nearest length.
Used to look for content ideas (proof bodies that another edition has shortened), not as a proof of anything."""
import os, re, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tokenscore as ts

DECL = {'theorem', 'lemma', 'def', 'abbrev', 'instance', 'structure', 'class', 'inductive', 'example', 'opaque', 'axiom', 'macro', 'notation', 'syntax', 'alias'}
CUT = {'end', 'namespace', 'section', 'import', 'universe', 'variable', 'attribute', 'export', 'mutual'}
MOD = {'private', 'protected', 'noncomputable', 'partial', 'unsafe', 'nonrec', '@[', 'local', 'scoped'}
SYN = ts.SYNONYM


def chunks(path):
    """list of (key, tuple of tokens) of the declarations of one file; a declaration runs from its keyword (anywhere in a line) to the next declaration keyword"""
    s = ts.strip_comments(open(path, encoding='utf-8').read())
    toks = [SYN.get(m.group(0), m.group(0)) for m in ts.TOKEN.finditer(s) if m.group(0) != ';']
    starts = [i for i, t in enumerate(toks) if t in DECL and t != 'syntax' and (i == 0 or toks[i - 1] != 'deriving')]
    starts.append(len(toks))
    out = []
    for a, b in zip(starts, starts[1:]):
        body = toks[a:b]
        for k, t in enumerate(body):                   # command words end a declaration (a merged edition has the next file's header here)
            if k and t in CUT:
                body = body[:k]
                break
        body = tuple(body)
        nm = body[1] if len(body) > 1 else ''
        if not re.match(r'[^\W\d]', nm) or nm in ('{', '(', '[', ':', 'where', ':=', 'extends'):
            nm = '<anon:%d>' % (hash(body[:14]) % 100000)
        out.append((body[0] + ' ' + nm, body))
    return out


def tree(root):
    res = collections.defaultdict(list)
    files = ts.reachable(root)
    for mod, p in files.items():
        for key, body in chunks(p):
            res[key].append((mod, body))
    return res, len(files)


def main():
    a = sys.argv[1:]
    out = None
    if '--out' in a:
        i = a.index('--out')
        out = a[i + 1]
        del a[i:i + 2]
    assert a[0] == '--base'
    base_l, base_p = a[1].split('=', 1)
    base, nb = tree(base_p)
    nbase = sum(len(v) for v in base.values())
    print(f'{base_l}: {nb} files, {nbase} declarations, {sum(len(b) for v in base.values() for _, b in v)} tokens in declarations')
    rep = []
    for arg in a[2:]:
        lab, p = arg.split('=', 1)
        t, nf = tree(p)
        same = edited = missing = extra = 0
        delta = 0
        items = []
        for key, lst in t.items():
            bl = base.get(key)
            if not bl:
                extra += len(lst)
                continue
            bpool = list(bl)
            rest = []
            for mod, body in lst:
                hit = next((i for i, (_, bb) in enumerate(bpool) if bb == body), None)
                if hit is not None:
                    bpool.pop(hit)
                    same += 1
                else:
                    rest.append((mod, body))
            for mod, body in rest:
                if not bpool:
                    extra += 1
                    continue
                j = min(range(len(bpool)), key=lambda i: abs(len(bpool[i][1]) - len(body)))
                bm, bb = bpool.pop(j)
                edited += 1
                d = len(body) - len(bb)
                delta += d
                items.append((d, key, mod, len(bb), len(body)))
        for key, bl in base.items():
            tl = t.get(key, [])
            if len(tl) < len(bl):
                missing += len(bl) - len(tl)
        items.sort()
        shrink = sum(d for d, *_ in items if d < 0)
        grow = sum(d for d, *_ in items if d > 0)
        print(f'{lab}: {nf} files; declarations: {same} identical, {edited} edited ({shrink} tokens shorter in total, {grow:+d} longer), {extra} not in base, {missing} of base not found')
        rep.append((lab, items))
    if out:
        with open(out, 'w', encoding='utf-8') as f:
            for lab, items in rep:
                f.write(f'== {lab}: {len(items)} edited declarations, by token change\n')
                for d, key, mod, lb, lo in items:
                    f.write(f'{d:+6d}\t{lb}->{lo}\t{key}\t{mod}\n')
        print('details in', out)


if __name__ == '__main__':
    main()
