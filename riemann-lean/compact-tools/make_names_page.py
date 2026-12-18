#!/usr/bin/env python3
"""make_names_page.py GLOSSARY.tsv BUILD SRC NAMES.table.tsv OUT.md [--round1=NAMES1.table.tsv]

Writes the alias page of the readable edition: every renamed declaration with its old (eponymous) and its new (functional) name, where it is declared in the renamed tree
and the first sentence of its doc comment, grouped by the glossary family that renamed it.
  GLOSSARY.tsv       the rules that were applied (`maps/functional_glossary.tsv`)
  BUILD              the build folder of the RENAMED tree (its .ilean files give the declaration lines)
  SRC                the renamed source tree
  NAMES.table.tsv    `names.table.tsv` of make_name_map.py (old name, new name, ...; its file and line columns refer to the old tree and are not used)
Also counts, from the same build, the declarations that still carry an eponym (the families left open on purpose).
With --round1 the page covers two rounds: NAMES.table.tsv is then the table of the second round (its "old name" is the name after the first round), NAMES1.table.tsv that of the first round
(original name -> first-round name).  A declaration renamed in both rounds is listed once, with its original name and the round column `1+2`; the families of the second round are added."""
import collections, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

FAMILIES = [      # (label, regex on the old name, the functional word, what it means)
    ('Hecke character', r'[Hh]ecke[Cc]har', 'idele class character', 'a continuous circle-valued character of the ideles that is trivial on the principal ideles'),
    ('Hecke algebra', r'[Hh]eckeAlgebra', 'double coset algebra', 'the algebra of double coset operators'),
    ('Tate twist and lattice', r'[Tt]ate(Twist|Lattice)', 'cyclotomic twist, cyclotomic lattice', 'the twist by powers of the cyclotomic character; the lattice O(1) on which the Galois group acts through it'),
    ('Weyl element (swap)', r'floorWeyl|weyl(Elem|Ratio|Law|On)', 'swap element', 'exchanges the isotropic vectors with their duals on the first hyperbolic pairs'),
    ('Weyl representation', r'[Ww]eylRep|weyl(Gram|GramOver|NormSq|Gauge|Eval|Kernel|DimensionPoly)|conjWeylMatrix', 'highest-weight representation', 'the representation of GL_n on the Schur module of a weight, and what is built from it'),
    ('Kummer chart', r'[Kk]ummer[_]?[Cc]hart', 'root tower chart', 'a chart adapted to the tower of p-power roots of an element'),
    ('Kummer sequence', r'kummerSeq', 'n-th power sequence', 'the exact sequence of the n-th power map on the multiplicative group'),
    ('Gram matrix', r'[Gg]ram', 'pairing matrix', 'the matrix of the values of a pairing (inner product, hermitian form) on a basis'),
    ('Artin map', r'[Aa]rtin', 'reciprocity map', 'the map of class field theory from ideles (or ideals) to the Galois group'),
    ('Haar measure', r'[Hh]aar', 'invariant measure', 'the translation-invariant measure on a locally compact group'),
]
FAMILIES2 = [      # families of the second round (version 2); matched on the ORIGINAL name, after those above
    ('Hecke operator (round 2)', r'[Hh]ecke', 'double coset operator; idele class character', 'the operator that a double coset KgK defines (the sum of the action over the cosets in it), with its polynomial, eigenvalues and sizes; where the authors mean the character, idele class character'),
    ('Weil representation (round 2)', r'[Ww]eil', 'oscillator representation; Frobenius power pair', 'the oscillator representation of a unitary group and its data (the Weil representation); a "Weil pair" (s, m) is renamed after what it is, a pair that makes s act as the m-th power of Frobenius'),
    ('Tate module (round 2)', r'[Tt]ate(Module|Gen|Action|Dual)|[Tt]ate_twist', 'roots-of-unity module; cyclotomic dual', 'the Tate module of the multiplicative group, i.e. compatible systems of roots of unity, and what is built on it'),
    ('Hodge (round 2)', r'[Hh]odge', 'cyclotomic weight; t-adic filtration; exterior cohomology', 'Hodge-Tate weights (named after the cyclotomic character), the filtration by powers of t, the cohomology of exterior powers, ...'),
    ('Bessel (round 2)', r'[Bb]essel', 'equivariant function; level unipotent; frame ...', 'the functions that transform by a character on a unipotent subgroup and by a representation on a stabiliser (equivariant functions), the unipotent subgroups, measures, graphs and frames around them; names whose meaning the doc comments do not settle are left open'),
]
OPEN = ['Kummer', 'Bessel', 'Weil', 'Hecke', 'Tate', 'Haar', 'Artin', 'Gram', 'Weyl', 'Schur', 'Whittaker', 'Eisenstein', 'Fourier', 'Selberg', 'Hodge', 'Galois', 'Iwasawa', 'Langlands',
        'Eichler', 'Shimura', 'Kisin', 'Wach', 'Frobenius', 'Dirichlet', 'Euler', 'Jacobi', 'Mellin', 'Fontaine', 'Tamagawa', 'Poincare', 'Cartan', 'Bruhat', 'Hilbert', 'Siegel']


def doc_sentence(ls, l0):
    k = l0 - 1
    while k >= 0 and ls[k].lstrip().startswith(('@[', 'private ', 'protected ', 'noncomputable ')) and '-/' not in ls[k]:
        k -= 1
    if k < 0 or not ls[k].rstrip().endswith('-/'):
        return ''
    s = k
    while s >= 0 and '/--' not in ls[s]:
        s -= 1
    if s < 0:
        return ''
    doc = re.sub(r'\s+', ' ', ' '.join(ls[s:k + 1]).replace('/--', '').replace('-/', '')).strip()
    return re.split(r'(?<=[.;:])\s', doc)[0][:170]


def cell(t):
    return t.replace('|', '\\|').replace('\n', ' ')


def main():
    r1 = [a[9:] for a in sys.argv[1:] if a.startswith('--round1=')]
    argv = [a for a in sys.argv[1:] if not a.startswith('--round1=')]
    if len(argv) != 5:
        sys.exit(__doc__)
    gl, build, src, table, out = [os.path.expanduser(a) for a in argv]
    families = FAMILIES + (FAMILIES2 if r1 else [])
    declared, allnames = {}, set()
    for dp, dn, fn in os.walk(build):
        for f in fn:
            if not f.endswith('.ilean'):
                continue
            d = json.load(open(os.path.join(dp, f), encoding='utf-8'))
            for k, v in d['references'].items():
                c = json.loads(k)
                if 'c' in c and c['c']['m'] == d['module'] and v.get('definition') and re.match(r'(Lib|New)\.', d['module']):
                    declared[c['c']['n']] = (d['module'], v['definition'][0])
                    allnames.add(c['c']['n'])
    rows = []
    rounds = {}                                  # new name -> '1', '2' or '1+2'
    if r1:
        first = {}                               # first-round name -> (original name, kind)
        for ln in list(open(os.path.expanduser(r1[0]), encoding='utf-8'))[1:]:
            f = ln.rstrip('\n').split('\t')
            first[f[1]] = (f[0], f[2])
        final = dict(first)
        for k in final:
            rounds[k] = '1'
        for ln in list(open(table, encoding='utf-8'))[1:]:
            f = ln.rstrip('\n').split('\t')
            orig, kind0 = first.get(f[0], (f[0], f[2]))
            final.pop(f[0], None)
            final[f[1]] = (orig, f[2] or kind0)
            rounds[f[1]] = '1+2' if f[0] in first else '2'
            rounds.pop(f[0], None) if f[0] != f[1] else None
        rows = [(orig, new, kind) for new, (orig, kind) in final.items()]
    else:
        for ln in list(open(table, encoding='utf-8'))[1:]:
            f = ln.rstrip('\n').split('\t')
            rows.append((f[0], f[1], f[2]))
    cache = {}
    fam_rows = collections.defaultdict(list)
    missing = 0
    notfound = []
    for old, new, kind in rows:
        if new not in declared:
            missing += 1
            notfound.append((old, new))
            continue
        mod, l0 = declared[new]
        p = os.path.join(src, *mod.split('.')) + '.lean'
        if p not in cache:
            cache[p] = open(p, encoding='utf-8').read().split('\n')
        ls = cache[p]
        fam = next((lab for lab, rx, _, _ in families if re.search(rx, old)), 'other')
        fam_rows[fam].append((new, old, kind, '%s:%d' % (mod.replace('.', '/') + '.lean', l0 + 1), doc_sentence(ls, l0), rounds.get(new, '')))
    total = sum(len(v) for v in fam_rows.values())
    o = []
    o.append('# Functional names in the readable edition\n')
    rules = '`maps/functional_glossary.tsv`' if not r1 else '`maps/functional_glossary.tsv` (round 1, version 1) and `maps/functional_glossary_v2.tsv` with `maps/rename_fixups_v2.tsv` (round 2, version 2)'
    o.append('Mathematics names its objects after the people who found them, which says who, and not what.  In this edition the declarations of the proof that carry such a name are renamed after what they do'
             ' (rules: %s of the tools repository; the rename is exact, made with the compiler\'s own reference files, see `notes/NAMING.md`).  The proof is the same: only names changed%s.'
             '  Names that echo a Mathlib term (`IsHaarMeasure`, `HaarChar`, ...) keep it, so that a lemma about Mathlib\'s notion still says so.\n' % (rules, '' if not r1 else ' (and, in two places, how a proof is laid out or stated so that it does not depend on the order of names, see `README.md`)'))
    if r1:
        cnt_r = collections.Counter(v[5] for vs in fam_rows.values() for v in vs)
        o.append('%d renamed declarations in %d families: %d in round 1 only, %d in round 2 only, %d in both (listed once, with their original name).  The column `round` says which.  Each row: the new name, the original name, where it is declared, the first sentence of its doc comment (the authors\' own).\n'
                 % (total, len([1 for v in fam_rows.values() if v]), cnt_r['1'], cnt_r['2'], cnt_r['1+2']))
    else:
        o.append('%d renamed declarations in %d families.  Each row: the new name, the old name, where it is declared, the first sentence of its doc comment (the authors\' own).\n' % (total, len([1 for v in fam_rows.values() if v])))
    o.append('| eponym | functional word | what it means | declarations |\n|---|---|---|---|')
    for lab, rx, new, mean in families:
        o.append('| %s | %s | %s | %d |' % (lab, new, cell(mean), len(fam_rows.get(lab, []))))
    if fam_rows.get('other'):
        o.append('| other | | names renamed through a component of another declaration | %d |' % len(fam_rows['other']))
    o.append('')
    for lab in [x[0] for x in families] + ['other']:
        v = sorted(fam_rows.get(lab, []))
        if not v:
            continue
        o.append('\n## %s (%d)\n' % (lab, len(v)))
        if r1:
            o.append('| functional name | original name | round | kind | declared in | doc comment |\n|---|---|---|---|---|---|')
            for new, old, kind, pos, doc, rd in v:
                o.append('| `%s` | `%s` | %s | %s | `%s` | %s |' % (new, old, rd, kind, pos, cell(doc)))
        else:
            o.append('| functional name | old name | kind | declared in | doc comment |\n|---|---|---|---|---|')
            for new, old, kind, pos, doc, rd in v:
                o.append('| `%s` | `%s` | %s | `%s` | %s |' % (new, old, kind, pos, cell(doc)))
    if notfound:
        o.append('\nRenamed, but with no declaration line of its own in the reference files (a field, an instance or a generated name): ' + ', '.join('`%s` to `%s`' % x for x in notfound) + '.')
    # families left open: declarations of the renamed tree that still contain an eponym
    cnt = collections.Counter()
    for n in allnames:
        ws = set(w.lower() for w in re.findall(r'[A-Z]?[a-z]+|[A-Z]+(?![a-z])', n))      # the words of the name: camelCase and snake_case parts (so `rotate` is not Tate)
        for e in OPEN:
            if e.lower() in ws:
                cnt[e] += 1
    o.append('\n## Eponyms that are still in names (left open on purpose)\n')
    o.append('Declarations of the project whose full name still contains the word.  A word can have several meanings in the authors\' text (a "Weil pair" is an element of the Weil group, not the Weil representation),'
             ' so each family needs its own reading before it is renamed; this list is the to-do list.\n')
    o.append('| word | declarations |\n|---|---|')
    for e, n in cnt.most_common():
        o.append('| %s | %d |' % (e, n))
    open(out, 'w', encoding='utf-8').write('\n'.join(o) + '\n')
    print('%d rows written (%d without a declaration in the renamed tree), %d families, %d declared names, open eponyms counted: %s' % (total, missing, len([1 for v in fam_rows.values() if v]), len(allnames), dict(cnt.most_common(6))))


if __name__ == '__main__':
    main()
