#!/usr/bin/env python3
"""haveapply.py HITS.tsv [--dry] [--only FILE ...]

Applies the HIT lines of a havescan.py result file to the files they name (in place): the block of the `have ... := by <block>` step is replaced by
`have ... := t` where `Try this: exact t` was Lean's suggestion (a suggestion that is not an `exact` stays a tactic: `:= by <suggestion>`).
The file must be the one that was scanned (the line numbers come from the scan).  Edits of one file are made from the bottom up.
Prints, per edit, the non-whitespace characters saved; the result still has to be compiled (havescan.py does not know whether the term elaborates
in the real file, although Lean accepted it in the scratch copy).  Needs havescan.py next to this script.
"""
import argparse, importlib.util, os, sys, collections

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('havescan', os.path.join(HERE, 'havescan.py'))
hs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('hits')
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--only', nargs='*', default=None)
    ap.add_argument('--min-saved', type=int, default=20)
    a = ap.parse_args()
    per = collections.defaultdict(list)
    for l in open(a.hits, encoding='utf-8'):
        f = l.rstrip('\n').split('\t')
        if len(f) >= 5 and f[3] == 'HIT':
            per[f[0]].append((int(f[1]), f[4]))
    total = 0
    for path, hits in per.items():
        if a.only is not None and path not in a.only:
            continue
        lines = open(path, encoding='utf-8').read().split('\n')
        tail_nl = lines and lines[-1] == ''
        if tail_nl:
            lines.pop()
        cands = {c['have'] + 1: c for c in hs.candidates(lines, 1)}
        for have_line, sug in sorted(hits, reverse=True):
            c = cands.get(have_line)
            if c is None:
                print(f'SKIP {path}:{have_line}: no have block there (file changed since the scan?)')
                continue
            t = sug[len('exact '):] if sug.startswith('exact ') else None
            head = c['head']
            if t is not None:
                new = head[:-len(':= by')] + ':= ' + t
            else:
                new = head + ' ' + sug
            old_txt = '\n'.join(lines[c['b0']:c['b1']])
            saved = hs.nonws(old_txt) - hs.nonws(new)
            if saved < a.min_saved:
                print(f'SKIP {path}:{have_line}: saves only {saved}')
                continue
            print(f'{"WOULD " if a.dry else ""}EDIT {path}:{have_line}: {saved:+d} characters   {new.strip()[:150]}')
            total += saved
            if not a.dry:
                lines[c['b0']:c['b1']] = [new]
        if not a.dry:
            open(path, 'w', encoding='utf-8').write('\n'.join(lines) + ('\n' if tail_nl else ''))
    print(f'total saved: {total}')


if __name__ == '__main__':
    main()
