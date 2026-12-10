#!/usr/bin/env python3
"""readability.py [--reference LABEL] LABEL=SRCDIR ...   (markdown table on stdout)

How readable is a Lean source tree?  Simple counts that a person (or a model) can check, not a verdict.  Files are the ones `Main` reaches, like in
tokenscore.py and xzscore.py.  Per tree:
  - documentation: share of declarations with a doc comment directly in front, share of files with a module doc, doc characters per 100 code characters;
  - size of the pieces: declaration length in code lines (median, 90th percentile, longest), share of declarations over 40 code lines;
  - layout: mean width of a code line, share of code lines over 100 characters (a packed layout shows up here);
  - names: mean length of declared names, share of declarations whose name contains a mathematician's surname (list from analysis/naming/name_census.py).
A declaration is theorem, lemma, def, abbrev, instance, structure, class, inductive, opaque or axiom; comments are blanked before anything is counted
except the documentation figures."""
import argparse, os, re, statistics, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tokenscore as ts
import restore_docs as rd

EPONYMS = set("""
riemann dirichlet hecke tate weil dedekind hadamard euler gauss gaussian mellin fourier hurwitz selberg artin
galois langlands jacobi poisson cauchy hilbert lebesgue schwartz bruhat haar pontryagin frobenius chebotarev
minkowski kronecker weierstrass liouville stirling legendre hankel laplace plancherel parseval weyl siegel
iwasawa brauer landau kummer hasse grothendieck ostrowski cartan bernoulli chebyshev tchebychev mertens perron
phragmen lindelof hardy littlewood vinogradov noether lipschitz banach hausdorff borel baire cantor bolzano
heine holder riesz fubini tonelli fatou lagrange newton leibniz taylor laurent gram schmidt hensel ramanujan
bessel eisenstein lucas fermat wilson mobius bertrand stieltjes abel tamagawa tannaka shimura taniyama gelfand
kolmogorov carleson bochner paley wiener tauber hermite hermitian euclid euclidean zorn cohen jensen rouche
blaschke nevanlinna ahlfors montel caratheodory dirac heaviside maass petersson kloosterman lerch bohr
mollerup wielandt mordell faltings baker roth thue bombieri korobov montgomery odlyzko turan polya lehmer
""".split())
WORD = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+")


def pctl(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))] if xs else 0


def measure(root):
    files = decls = documented = with_mod = 0
    code_lines = wide = width_sum = 0
    doc_chars = code_chars = 0
    lengths, names = [], []
    for mod, path in sorted(ts.reachable(root).items()):
        text = open(path, encoding='utf-8').read()
        files += 1
        if '/-!' in text:
            with_mod += 1
        for m in rd.DOC.finditer(text):
            doc_chars += len(m.group(0))
        for m in re.finditer(r'/-!.*?-/', text, re.S):
            doc_chars += len(m.group(0))
        masked = rd.mask(text)
        lines = masked.split('\n')
        offs, pos = [], 0
        for ln in lines:
            offs.append(pos)
            pos += len(ln) + 1
        ends = {m.end(): m.start() for m in rd.ANY_COMMENT.finditer(text)}
        ds = rd.declarations(text)
        for k, (i, kind, name) in enumerate(ds):
            decls += 1
            j = i
            while j > 0 and re.fullmatch(r'\s*(?:@\[[^\n]*\]|(?:private|protected|noncomputable|unsafe|partial|nonrec))\s*', lines[j - 1]):
                j -= 1
            s0 = ends.get(len(text[:offs[j]].rstrip()))
            if s0 is not None and text.startswith('/--', s0):
                documented += 1
            nxt = ds[k + 1][0] if k + 1 < len(ds) else len(lines)
            lengths.append(sum(1 for ln in lines[i:nxt] if ln.strip()))
            if name:
                names.append(name)
        for ln in lines:
            if ln.strip() and not ln.strip().startswith('--'):
                code_lines += 1
                width_sum += len(ln)
                code_chars += len(ln.strip())
                if len(ln) > 100:
                    wide += 1
    epo = sum(1 for n in names if any(w.lower() in EPONYMS for w in WORD.findall(n)))
    return dict(files=files, decls=decls,
                doc_cov=100 * documented / max(decls, 1), mod_cov=100 * with_mod / max(files, 1), doc_per100=100 * doc_chars / max(code_chars, 1),
                len_med=statistics.median(lengths) if lengths else 0, len_p90=pctl(lengths, 0.9), len_max=max(lengths or [0]),
                over40=100 * sum(1 for x in lengths if x > 40) / max(decls, 1),
                width=width_sum / max(code_lines, 1), wide=100 * wide / max(code_lines, 1),
                name_len=sum(map(len, names)) / max(len(names), 1), eponym=100 * epo / max(len(names), 1))


COLS = [('files', 'files', '%d'), ('decls', 'declarations', '%d'), ('doc_cov', 'with doc comment %', '%.1f'), ('mod_cov', 'files with module doc %', '%.1f'),
        ('doc_per100', 'doc chars per 100 code chars', '%.1f'), ('len_med', 'decl length median', '%d'), ('len_p90', 'decl length p90', '%d'),
        ('len_max', 'longest decl', '%d'), ('over40', 'decls over 40 lines %', '%.1f'), ('width', 'mean line width', '%.1f'),
        ('wide', 'lines over 100 chars %', '%.1f'), ('name_len', 'mean name length', '%.1f'), ('eponym', 'names with a surname %', '%.1f')]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('trees', nargs='+')
    a = ap.parse_args()
    rows = []
    for t in a.trees:
        label, _, root = t.partition('=')
        rows.append((label, measure(root)))
    print('| edition | ' + ' | '.join(c[1] for c in COLS) + ' |')
    print('|---|' + '---:|' * len(COLS))
    for label, r in rows:
        print('| %s | ' % label + ' | '.join(fmt % r[k] for k, _, fmt in COLS) + ' |')


if __name__ == '__main__':
    main()
