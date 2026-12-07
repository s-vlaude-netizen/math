#!/usr/bin/env python3
"""Streaming line-by-line comparison of two export files (python3 -I linediff.py A B OUT_SAMPLES.txt).
Reports: number of lines in each file, number of differing lines, and how many of them differ only in digits (digit runs replaced by '#').
Writes the first 60 differing pairs and, for each distinct normalised 'shape', a count and one example, to OUT_SAMPLES.txt."""
import sys, re, collections
a_path, b_path, out = sys.argv[1:4]
dig = re.compile(rb'\d+')
n = diff = digit_only = 0
samples = []
shapes = collections.Counter(); shape_ex = {}
la = lb = 0
with open(a_path, 'rb') as fa, open(b_path, 'rb') as fb:
    while True:
        x = fa.readline(); y = fb.readline()
        if not x and not y: break
        if not x or not y:
            print('LENGTH MISMATCH at line', n + 1, 'A-ended' if not x else 'B-ended'); break
        n += 1
        if x != y:
            diff += 1
            if dig.sub(b'#', x) == dig.sub(b'#', y):
                digit_only += 1
                # shape of the change: the string literal containing it
                m = re.search(rb'"([^"]*\d[^"]*)"', x)
                shape = dig.sub(b'#', m.group(1))[:60] if m else dig.sub(b'#', x)[:60]
            else:
                shape = b'NON-DIGIT: ' + dig.sub(b'#', x)[:70]
            shapes[shape] += 1
            if shape not in shape_ex: shape_ex[shape] = (n, x[:200], y[:200])
            if len(samples) < 60: samples.append((n, x[:220], y[:220]))
        if n % 20000000 == 0: print('...', n, 'lines,', diff, 'differing', flush=True)
print('lines compared:', n, ' differing lines:', diff, ' of which differ only in digits:', digit_only)
with open(out, 'w') as o:
    o.write(f'lines {n} differing {diff} digit-only {digit_only}\n\n== shapes (count, example line number)\n')
    for s, c in shapes.most_common(80):
        o.write(f'{c:9d}  line {shape_ex[s][0]:>10}  {s.decode(errors="replace")}\n')
    o.write('\n== first differing pairs\n')
    for ln, x, y in samples:
        o.write(f'-- line {ln}\nA: {x.decode(errors="replace")}\nB: {y.decode(errors="replace")}\n')
