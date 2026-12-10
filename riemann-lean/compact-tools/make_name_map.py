#!/usr/bin/env python3
"""make_name_map.py GLOSSARY.tsv BUILD SRC OUT_MAP OUT_TABLE

Applies a glossary of functional names to every constant the project declares or mentions (from the .ilean files in BUILD), component by component.
GLOSSARY.tsv has tab-separated lines `kind<TAB>pattern<TAB>replacement<TAB>note`, kind one of
  exclude  a component that matches the regular expression pattern is left alone (names that echo Mathlib's own terms),
  phrase   a regular expression replaced inside a component, before the word rules (for a compound with its own meaning),
  word     a lowercase stem (a camelCase word, such as `gram`) replaced by the lowerCamel text; capitals follow the original (`splitGram` -> `splitPairingMatrix`).
Only constants of the project's own modules (`Lib.*`, `New.*`) are renamed; private names keep their `_private.<module>.0.` prefix.
OUT_MAP: `old<TAB>new` for every changed name (input of rename_consts.py).  OUT_TABLE: the declared ones with file, line, keyword and the first sentence of the doc comment."""
import json, os, re, sys

WORD = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+")


def load_glossary(path):
    ex, ph, wd = [], [], {}
    for ln in open(path, encoding='utf-8'):
        ln = ln.rstrip('\n')
        if not ln or ln.startswith('#'):
            continue
        f = ln.split('\t')
        if f[0] == 'exclude':
            ex.append(re.compile(f[1]))
        elif f[0] == 'phrase':
            ph.append((re.compile(f[1]), f[2]))
        elif f[0] == 'word':
            wd[f[1]] = f[2]
    return ex, ph, wd


def rename_component(c, ex, ph, wd):
    if any(r.search(c) for r in ex):
        return c
    for rx, rep in ph:
        c = rx.sub(rep, c)
    out, pos = [], 0
    for m in WORD.finditer(c):
        w = m.group(0)
        out.append(c[pos:m.start()])
        r = wd.get(w.lower())
        if r and not (len(w) > 1 and w.isupper()):
            at_start = m.start() == 0 or c[m.start() - 1] in '_'
            r = (r[0].upper() if (w[0].isupper() or not at_start) else r[0].lower()) + r[1:]
            out.append(r)
        else:
            out.append(w)
        pos = m.end()
    out.append(c[pos:])
    return ''.join(out)


def rename_name(n, ex, ph, wd):
    cs = n.split('.')
    keep = 0
    if cs[0] == '_private' and '0' in cs:
        keep = cs.index('0') + 1
    return '.'.join(cs[:keep] + [rename_component(c, ex, ph, wd) for c in cs[keep:]])


def main():
    if len(sys.argv) != 6:
        sys.exit(__doc__)
    gl, build, src, out_map, out_table = [os.path.expanduser(a) for a in sys.argv[1:]]
    ex, ph, wd = load_glossary(gl)
    names, declared = set(), {}
    for dp, dn, fn in os.walk(build):
        for f in fn:
            if not f.endswith('.ilean'):
                continue
            d = json.load(open(os.path.join(dp, f), encoding='utf-8'))
            for k, v in d['references'].items():
                c = json.loads(k)
                if 'c' in c and re.match(r'(Lib|New)\.', c['c']['m']):
                    names.add(c['c']['n'])
                    if v.get('definition') and c['c']['m'] == d['module']:
                        declared[c['c']['n']] = (d['module'], v['definition'][0])
    mp = {}
    for n in sorted(names):
        m = rename_name(n, ex, ph, wd)
        if m != n:
            mp[n] = m
    with open(out_map, 'w', encoding='utf-8') as fo:
        for o, n in mp.items():
            fo.write('%s\t%s\n' % (o, n))
    cache = {}
    rows = []
    for o, n in mp.items():
        if o not in declared:
            continue
        mod, l0 = declared[o]
        p = os.path.join(src, *mod.split('.')) + '.lean'
        if p not in cache:
            cache[p] = open(p, encoding='utf-8').read().split('\n')
        ls = cache[p]
        head = ls[l0].strip()[:90] if l0 < len(ls) else ''
        kw = re.search(r'\b(theorem|lemma|def|abbrev|instance|structure|class|inductive|opaque|axiom)\b', head)
        j = l0 - 1
        while j >= 0 and ls[j].strip() and not ls[j].lstrip().startswith('/--') and not ls[j].rstrip().endswith('-/'):
            j -= 1
        doc = ''
        k = l0 - 1
        if k >= 0 and ls[k].rstrip().endswith('-/'):
            s = k
            while s >= 0 and '/--' not in ls[s]:
                s -= 1
            doc = re.sub(r'\s+', ' ', ' '.join(ls[s:k + 1]).replace('/--', '').replace('-/', '')).strip()
            doc = re.split(r'(?<=[.;:])\s', doc)[0][:160]
        rows.append((o, n, kw.group(1) if kw else '', '%s:%d' % (mod.replace('.', '/') + '.lean', l0 + 1), doc))
    with open(out_table, 'w', encoding='utf-8') as fo:
        fo.write('old name\tfunctional name\tkind\tfile:line\tfirst sentence of its doc comment\n')
        for r in sorted(rows, key=lambda r: (r[0].split('.')[-1].lower(), r[0])):
            fo.write('\t'.join(r) + '\n')
    print('%d project names seen, %d renamed (%d of them declared); map %s, table %s' % (len(names), len(mp), len(rows), out_map, out_table))


if __name__ == '__main__':
    main()
