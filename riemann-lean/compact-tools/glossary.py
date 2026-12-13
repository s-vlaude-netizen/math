#!/usr/bin/env python3
"""glossary.py SRC OUT.md: a glossary of the declarations whose names still carry a person's name (Bessel, Hecke, Weil, Hodge, Tate, Galois).

For every family the glossary gives a plain reading of what the word stands for here, then lists each definition, structure and class of the family with the first
words of the authors' own doc comment, grouped by module.  The readings only restate those doc comments; the lists are generated, so they cannot drift from the code.
Nothing here is checked by Lean (the source is not changed), so it needs no new kernel check.

  SRC   the source folder (`src`) of the readable edition
  OUT   the markdown file to write"""
import collections, os, re, sys

FAMILIES = [
    ('Bessel', 'Bessel',
     "A *Bessel function* is a bounded measurable function F on a group G₁ that transforms by a character on a unipotent subgroup 𝖴 "
     "(F(ny) = exp(σ(n) − conj σ(n))·F(y), the Whittaker-type condition) and by a unitary representation on a subgroup H = U(κ) (F(hy) = rep(h)·F(y)). "
     "The *Bessel subgroup* S = H𝖴 is the group those two subgroups generate. In plain words: an equivariant test function and the group it is equivariant for; "
     "the `bessel…` measures, graphs, charts and kernels are the integration and bookkeeping built around them."),
    ('Hecke', 'Hecke',
     "(1) A *Hecke operator* is the action of a double coset KgK: the sum of π(h) over the cosets hK inside KgK (`heckeCoset`, `heckeGL`, `heckeSplit`), or more generally "
     "of a function f on G, the operator ∑ f(g)π(g) (`heckeFun`). (2) A *Hecke polynomial* is the polynomial Σ(−1)^j q^{j(j−1)/2} t_j X^{n−j} whose coefficients are these "
     "operators or their eigenvalues t_j (`heckePoly…`). (3) *Hecke eigenvalues* are the scalars by which the operators act on a vector. "
     "Already renamed: Hecke character → idele class character, Hecke algebra → double coset algebra (see `NAMES.md`)."),
    ('Weil', 'Weil',
     "Two unrelated uses. (1) The *Weil representation* (`weilRep`, `pairWeil`, `realWeil`, …) is the oscillator representation of a unitary group, realised on functions "
     "on a space of homomorphisms or on a Fock space; `WeilData` is the data its definition needs. (2) A *Weil pair* (s, m) (`IsWeilPair`) is an element s of the p-adic Galois "
     "group acting on the residue field of the integers of Q̄_p as x ↦ x^(1/p^m), i.e. an element of the Weil group, with m = 0 meaning inertia."),
    ('Hodge', 'Hodge',
     "*Hodge cohomology* of a functor N from k-algebras to abelian groups is Ext^q from (A, M) ↦ N(A ⊕ M) to (A, M) ↦ ⋀_A M (`HodgeH`); `HodgeTest` is such a pair (A, M = A^ι). "
     "A *Hodge–Tate weight* u of a vector y (`HasHodgeTateWeight`) means that the Galois group acts on y through the u-th power of the p-adic cyclotomic character, "
     "(j(g)⊗ρ(g))y = χ(j(g))^(−u)·y; the *Hodge–Tate maps* and `HodgeTatePair` are the comparison maps and test objects built on that."),
    ('Tate', 'Tate',
     "The *Tate module* of the multiplicative group (`tateModule`) is the group of compatible systems of roots of unity, the homomorphisms χ : ℚ → Aˣ with χ(1) = 1; "
     "`tateGen` is a chosen generator. `tateDual` is the twisted dual L^∨(1) = Hom(L, O(1)) on which the Galois group acts through the cyclotomic character "
     "(a Tate twist is already renamed to cyclotomic twist, see `NAMES.md`)."),
    ('Galois', 'Galois',
     "The group of automorphisms of a field extension or of a covering, and its action. `IsGaloisCovering`: a finite group acts on W over c : W → Z with c surjective and points "
     "with the same image identified by the group; `IsProGalois`, `IsLocalGalois`: a profinite group acting as the Galois group of Ω/K, K a local field. "
     "The word is already the functional term, so these names stay."),
]

DECL = re.compile(r'^(?:@\[[^\]]*\]\s*)*(?:(?:private|protected|noncomputable|partial|unsafe)\s+)*'
                  r'(def|abbrev|structure|class|inductive|instance|theorem|lemma)\s+([^\s:({\[]+)', re.M)


def doc_before(text, pos):
    pre = text[:pos].rstrip()
    if not pre.endswith('-/'):
        return ''
    i = pre.rfind('/--')
    return ' '.join(pre[i + 3:-2].split()) if i >= 0 else ''


def first_words(d, n=190):
    if len(d) <= n:
        return d
    cut = d[:n].rsplit(' ', 1)[0]
    return cut + ' …'


def main():
    src, out = sys.argv[1], sys.argv[2]
    by_fam = {f[0]: collections.OrderedDict() for f in FAMILIES}
    count = {f[0]: collections.Counter() for f in FAMILIES}
    for dp, dn, fn in sorted(os.walk(src)):
        dn.sort()
        for f in sorted(fn):
            if not f.endswith('.lean'):
                continue
            path = os.path.join(dp, f)
            mod = os.path.relpath(path, src)[:-5].replace(os.sep, '.')
            text = open(path, encoding='utf-8').read()
            for m in DECL.finditer(text):
                kind, name = m.group(1), m.group(2)
                for key, word, _ in FAMILIES:
                    if re.search(word, name, re.I):
                        count[key][kind] += 1
                        if kind not in ('theorem', 'lemma', 'instance'):
                            by_fam[key].setdefault(mod, []).append((kind, name, doc_before(text, m.start())))
                        break
    lines = ['# Glossary of the names that still carry a name',
             '',
             'Generated by `compact-tools/glossary.py` from the doc comments of `src/`; nothing here is checked by Lean and the source is unchanged. '
             'Families already renamed in this edition (Kummer chart, Gram matrix, Weyl, Artin, Haar, Hecke character, Hecke algebra, Tate twist) are in `NAMES.md`. '
             'The families below stay because the word is the standard name of a precisely defined object, or because the meaning differs from one use to the next; '
             'each gets a plain reading of what it stands for, taken from the authors\' own doc comments, and the list of its definitions.',
             '']
    for key, word, reading in FAMILIES:
        c = count[key]
        total = sum(c.values())
        lines += ['## %s (%d declarations: %s)' % (key, total, ', '.join('%d %s' % (v, k) for k, v in sorted(c.items(), key=lambda kv: -kv[1]))), '', reading, '']
        for mod, items in by_fam[key].items():
            lines.append('**`%s`**' % mod)
            lines.append('')
            for kind, name, d in items:
                lines.append('- `%s` (%s)%s' % (name, kind, ': ' + first_words(d) if d else ''))
            lines.append('')
    open(out, 'w', encoding='utf-8').write('\n'.join(lines).rstrip() + '\n')
    print('wrote', out, sum(len(v) for fam in by_fam.values() for v in fam.values()), 'entries')


if __name__ == '__main__':
    main()
