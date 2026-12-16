#!/usr/bin/env python3
"""alpoge_diffviews.py - compare two compile passes of the same module closure.

usage: python3 -I alpoge_diffviews.py A_DIR B_DIR [--label-a NAME] [--label-b NAME]

A_DIR and B_DIR are output directories of alpoge_subset_run.py (each holds a
summary.tsv with the columns module, status, seconds, errors, warnings, sorry,
first_error).  The tool prints, over the modules present in both passes:

  * how many modules have the same status / error count / warning count / sorry
    count in both passes, and the list of every module where they differ;
  * modules present in only one pass;
  * the total compile time of each pass (sum of the per-module seconds; this is
    CPU-ish time summed over parallel jobs, not wall-clock time).

It reads only the two summary files, executes nothing and writes nothing.
Exit status 0 if the passes agree on every common module, 1 otherwise.
"""
import os
import sys


def load(d):
    rows = {}
    with open(os.path.join(d, 'summary.tsv'), encoding='utf-8') as f:
        head = f.readline().rstrip('\n').split('\t')
        ix = {h: i for i, h in enumerate(head)}
        for line in f:
            p = line.rstrip('\n').split('\t')
            if len(p) < len(head) - 1:
                continue
            p += [''] * (len(head) - len(p))
            rows[p[ix['module']]] = dict(
                status=p[ix['status']],
                seconds=float(p[ix['seconds']] or 0),
                errors=int(p[ix['errors']] or 0),
                warnings=int(p[ix['warnings']] or 0),
                sorry=int(p[ix['sorry']] or 0),
            )
    return rows


def main(argv):
    args = [a for a in argv if not a.startswith('--')]
    labels = {'--label-a': 'A', '--label-b': 'B'}
    for i, a in enumerate(argv):
        if a in labels and i + 1 < len(argv):
            labels[a] = argv[i + 1]
            args = [x for x in args if x != argv[i + 1]]
    if len(args) != 2:
        sys.exit(__doc__)
    la, lb = labels['--label-a'], labels['--label-b']
    a, b = load(args[0]), load(args[1])
    common = sorted(set(a) & set(b))
    only_a = sorted(set(a) - set(b))
    only_b = sorted(set(b) - set(a))
    keys = ('status', 'errors', 'warnings', 'sorry')
    same = {k: 0 for k in keys}
    diffs = []
    for m in common:
        bad = [k for k in keys if a[m][k] != b[m][k]]
        for k in keys:
            if a[m][k] == b[m][k]:
                same[k] += 1
        if bad:
            diffs.append((m, bad))
    print('modules: %s %d, %s %d, common %d' % (la, len(a), lb, len(b), len(common)))
    for k in keys:
        print('same %-8s %d of %d' % (k, same[k], len(common)))
    for m, bad in diffs:
        print('DIFF', m, ' '.join('%s: %s=%s %s=%s' % (k, la, a[m][k], lb, b[m][k]) for k in bad))
    if only_a:
        print('only in %s: %d (first: %s)' % (la, len(only_a), ' '.join(only_a[:5])))
    if only_b:
        print('only in %s: %d (first: %s)' % (lb, len(only_b), ' '.join(only_b[:5])))
    for lab, rows in ((la, a), (lb, b)):
        tot = sum(r['seconds'] for r in rows.values())
        n_ok = sum(1 for r in rows.values() if r['status'] == 'ok')
        n_err = sum(r['errors'] for r in rows.values())
        n_warn = sum(r['warnings'] for r in rows.values())
        n_sorry = sum(r['sorry'] for r in rows.values())
        print('%s: %d ok, %d errors, %d warnings, %d sorry, summed time %.0f s (%.1f min)'
              % (lab, n_ok, n_err, n_warn, n_sorry, tot, tot / 60))
    ok = not diffs and not only_a and not only_b
    print('RESULT:', 'passes agree on every module' if ok else 'passes differ')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
