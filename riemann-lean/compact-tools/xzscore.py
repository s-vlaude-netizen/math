#!/usr/bin/env python3
"""xzscore.py [--reference LABEL] LABEL=SRCDIR [LABEL=SRCDIR ...]

A size measure that a respelling of the text can hardly move: the xz-compressed size of the files `Main.lean` reaches (as in tokenscore.py), with comments
removed and every run of white space written as one space, so that layout does not count.  A compressor learns that one character always stands for `by simp [`,
so replacing a frequent word by a character, or merging tokens into a keyword, saves almost nothing; shortening names does save some (a name costs fewer
literal bytes), which is why the measure is reported next to the token score and not instead of it.  The tables that a respelling needs are part of the text,
so their cost is counted too."""
import argparse, lzma, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tokenscore as ts


def measure(root):
    parts = []
    for mod, p in sorted(ts.reachable(root).items()):
        s = ts.strip_comments(open(p, encoding='utf-8').read())
        parts.append(re.sub(r'\s+', ' ', s).strip())
    data = '\n'.join(parts).encode('utf-8')
    return len(parts), len(data), len(lzma.compress(data, preset=9 | lzma.PRESET_EXTREME))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--reference', default=None)
    ap.add_argument('editions', nargs='+', help='LABEL=SRCDIR')
    a = ap.parse_args()
    rows = []
    for e in a.editions:
        label, _, path = e.partition('=')
        rows.append((label,) + measure(path))
    ref = next((r for r in rows if r[0] == a.reference), rows[0])
    print('| edition | files | text, white space normalised (bytes) | xz (bytes) | xz against `%s` |' % ref[0])
    print('|---|---:|---:|---:|---:|')
    for label, files, size, xz in rows:
        print('| %s | %d | %s | %s | %+.2f %% |' % (label, files, format(size, ','), format(xz, ','), 100.0 * (xz - ref[3]) / ref[3]))


if __name__ == '__main__':
    main()
