#!/usr/bin/env python3
"""alpoge_names.py - recover the CERTAIN part of the numbered-name dictionary from the authors' own bridge files.

Each Statements/*Proved*.lean file proves by `rfl` that a readable statement definition equals a numbered one:
    @Stmt.Arithmetic.Hyperbolic.HyperbolicFinite = @_root_.w439130.w772194.w536342
The readable name has exactly one more component than the numbered one (the statement's own namespace), and the
remaining components line up one by one. Collecting those alignments gives atom -> original component, and a
component is accepted only if every anchor agrees on it.

usage:  python3 -I alpoge_names.py INDEX_DIR OUT_DIR
  INDEX_DIR  output of alpoge_index.py (needs rosetta.tsv and atoms_top.tsv)
writes OUT_DIR/names_certain.tsv (atom, name, empty scope, anchors, occurrences), rosetta_pairs.tsv (numbered full name, readable full name),
       and prints a summary
"""
import collections, csv, os, re, sys

ATOM = re.compile(r'^[wv]\d{6}$')


def read_tsv(p):
    return list(csv.reader(open(p, encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE))[1:]


def main():
    idx, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    ros = read_tsv(os.path.join(idx, 'rosetta.tsv'))
    occ = {}
    tot_known = 0
    for r in read_tsv(os.path.join(idx, 'atoms_top.tsv')):
        occ[r[1]] = int(r[2])
    pairs = sorted({(r[3], r[2]) for r in ros})                  # (numbered, readable)
    al = collections.defaultdict(collections.Counter)
    bad = 0
    for nb, rd in pairs:
        N, R = nb.split('.'), rd.split('.')
        if len(R) != len(N) + 1:
            bad += 1
            continue
        for a, c in zip(N, R[1:]):
            if ATOM.match(a):
                al[a][c] += 1
    with open(os.path.join(out, 'rosetta_pairs.tsv'), 'w', encoding='utf-8') as f:
        f.write('numbered\treadable\n')
        for nb, rd in pairs:
            f.write('%s\t%s\n' % (nb, rd))
    acc = {a: c.most_common(1)[0][0] for a, c in al.items() if len(c) == 1}
    amb = {a: dict(c) for a, c in al.items() if len(c) > 1}
    with open(os.path.join(out, 'names_certain.tsv'), 'w', encoding='utf-8') as f:
        f.write('# atom\tname\tscope(empty = valid everywhere)\tanchors\toccurrences(unique files, all projects; "<" = outside the 30000 most used)\n')
        for a, c in sorted(acc.items(), key=lambda kv: -occ.get(kv[0], 0)):
            f.write('%s\t%s\t\t%d\t%s\n' % (a, c, sum(al[a].values()), occ.get(a, '<' )))
    covered = sum(occ.get(a, 0) for a in acc)
    print('pairs: %d (length mismatch: %d) | atoms accepted: %d | ambiguous: %d %s' % (len(pairs), bad, len(acc), len(amb), amb))
    print('occurrences of accepted atoms among the top-30000 table: %d' % covered)


if __name__ == '__main__':
    main()
