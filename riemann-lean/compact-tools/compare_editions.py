#!/usr/bin/env python3
"""compare_editions.py [--counter COUNT_LINES.py] LABEL=SRCDIR [LABEL=SRCDIR ...]

Measures source trees of the Lean proof of the Riemann hypothesis in one and the same way, for the comparison in RECORD_STATUS.md.
SRCDIR is a folder that holds Main.lean and the files it imports (the `src` folder of an edition).

For every tree it prints, as a markdown table row: the number of .lean files, lines, bytes and non-whitespace characters of the files as they are
(raw, comments included), and, if --counter is given, two more columns made with the scorer of the "Shortest Riemann Hypothesis Proof" challenge
(scripts/count_lines.py in https://github.com/open-challenges/shortest-riemann-hypothesis-proof): its score (lines, a line counting once per 100
characters it uses, comments and blank lines free) and the non-whitespace characters of the text that scorer builds (comments blanked, only the files that
Main.lean reaches, Statements.lean left out).  Only the last column compares editions like for like when some of them still carry comments.

    python3 compare_editions.py --counter PATH/TO/count_lines.py  mine=PATH/TO/src  other=PATH/TO/other/src

Needs Python 3.8 or newer and nothing else.

The characters and lines measured here can be moved by renaming, packing code onto long lines and swapping synonyms (`fun`/`λ`); tokenscore.py measures what these
cannot move (the number of Lean tokens) and splits an edition's lead into text that is gone and text that is spelled shorter."""
import argparse, json, os, subprocess, sys, tempfile


def walk_lean(d):
    for root, dirs, files in os.walk(d):
        dirs[:] = [x for x in dirs if x != '.lake']
        for f in sorted(files):
            if f.endswith('.lean'):
                yield os.path.join(root, f)


def raw(d):
    n = ln = b = w = 0
    for p in walk_lean(d):
        s = open(p, encoding='utf-8').read()
        n += 1; ln += s.count('\n'); b += len(s.encode('utf-8')); w += len(''.join(s.split()))
    return n, ln, b, w


def scored(counter, d):
    with tempfile.TemporaryDirectory() as out:
        r = subprocess.run([sys.executable, counter, d, '--strip-to', out, '--json'], capture_output=True, text=True)
        try:
            score = json.loads(r.stdout)['score']
        except Exception:
            return None, None
        return score, raw(out)[3]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--counter', help="path of the challenge's scripts/count_lines.py")
    ap.add_argument('trees', nargs='+', help='LABEL=SRCDIR')
    a = ap.parse_args()
    if a.counter:
        a.counter = os.path.expanduser(a.counter)
    head = '| edition | .lean files | lines | bytes | non-ws chars (raw) |'
    sep = '|---|---:|---:|---:|---:|'
    if a.counter:
        head += ' challenge score (lines) | non-ws chars, comments blanked |'
        sep += '---:|---:|'
    print(head); print(sep)
    for t in a.trees:
        label, _, d = t.partition('=')
        d = os.path.expanduser(d)
        n, ln, b, w = raw(d)
        row = f'| {label} | {n:,} | {ln:,} | {b:,} | {w:,} |'
        if a.counter:
            sc, w2 = scored(a.counter, d)
            row += f' {sc:,} | {w2:,} |' if sc is not None else ' ? | ? |'
        print(row)


if __name__ == '__main__':
    main()
