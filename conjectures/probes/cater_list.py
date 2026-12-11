import sys
from cater_rr import *
n = int(sys.argv[1])
rows = []
for v in compositions_vectors(n):
    c = cat_poly(list(v))
    if newton_ok(c) and exact_rr(c): rows.append(v)
big = [v for v in rows if max(v) >= 3]
print(f"n={n}: real-rooted={len(rows)}; with an entry>=3: {len(big)}")
for v in big: print("  ", v)
zero_runs = {}
for v in rows:
    # longest interior zero run
    best = cur = 0
    for t in v[1:-1]:
        cur = cur + 1 if t == 0 else 0; best = max(best, cur)
    zero_runs[best] = zero_runs.get(best, 0) + 1
print("   by longest interior zero-run:", dict(sorted(zero_runs.items())))
