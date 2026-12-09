#!/usr/bin/env python3
"""repeats.py SRCDIR [N] [K]  -- how much of the code is covered by token n-grams (n=N, default 16) that occur at least K (default 3) times?

Token = identifier / numeral / single other non-blank character.  Upper bound for what a macro / auxiliary lemma extraction can save:
only complete syntactic units may be extracted, and every extraction costs a definition.  Prints the fraction of tokens and of non-blank
characters inside such repeated windows (windows may overlap; a covered token counts once).
"""
import os, re, sys
import numpy as np

src = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 16; K = int(sys.argv[3]) if len(sys.argv) > 3 else 3
TOK = re.compile(r"[^\W\d][\w'.!?₀-₉ᵢⱼₖ]*|\d+(?:\.\d+)?|\S", re.U)
ids = {}; stream = []; chars = []; fileend = []
files = []
for dp, _, fs in os.walk(src):
    if '.lake' in dp: continue
    for f in sorted(fs):
        if f.endswith('.lean'): files.append(os.path.join(dp, f))
files.sort()
for p in files:
    for t in TOK.findall(open(p, encoding='utf-8').read()):
        stream.append(ids.setdefault(t, len(ids) + 1)); chars.append(len(t))
    # separator so that windows do not cross files
    stream.append(len(ids) + 10_000_000 + len(fileend)); chars.append(0); fileend.append(len(stream))
a = np.array(stream, dtype=np.uint64); ch = np.array(chars, dtype=np.int64)
print(f'files {len(files)} tokens {len(a)} distinct {len(ids)} nonblank chars {ch.sum()}')
B = np.uint64(0x9E3779B97F4A7C15); m = len(a) - N + 1
h = np.zeros(m, dtype=np.uint64)
for j in range(N): h = h * B + a[j:j + m] + np.uint64(1)
u, inv, cnt = np.unique(h, return_inverse=True, return_counts=True)
rep = cnt[inv] >= K
print(f'windows {m}, in repeated windows (>= {K} occurrences): {rep.sum()} ({100*rep.sum()/m:.2f} %)')
diff = np.zeros(len(a) + 1, dtype=np.int64)
pos = np.nonzero(rep)[0]
np.add.at(diff, pos, 1); np.add.at(diff, pos + N, -1)
cov = np.cumsum(diff[:-1]) > 0
print(f'tokens covered: {cov.sum()} ({100*cov.sum()/len(a):.2f} %), chars covered: {ch[cov].sum()} ({100*ch[cov].sum()/ch.sum():.2f} %)')
# distinct repeated windows and the saving if each distinct window class were extracted once (crude: (k-1) * chars of the window, overlaps ignored)
big = np.nonzero(cnt >= K)[0]
print('distinct repeated windows:', len(big), ' sum over classes of (k-1)*N tokens:', int(((cnt[big] - 1) * N).sum()))
