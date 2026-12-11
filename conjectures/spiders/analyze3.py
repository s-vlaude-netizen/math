#!/usr/bin/env python3
"""Summarise a scan of 3-leg spiders (JSON lines from probes/spiders/scan3b.py).
usage: analyze3.py data.jsonl
Checks, for every scanned pair (a,b) with a<=b (third leg c in [b, cmax]):
  U  : good_c == all of [b..cmax]            ("universal pair" candidates)
  C1 : S(a,b,b+1) good  (two legs of consecutive length b,b+1, third leg a<=b)
  C2 : S(a,a+1,c) good for all c in [a+1..cmax]
and lists, for a = 1, the good c per b (to test the rule c in {b+1,b+4,2b+8})."""
import sys, json
rows = {}
cmax = None
for line in open(sys.argv[1]):
    r = json.loads(line); rows[(r["a"], r["b"])] = set(r["good_c"]); cmax = r["cmax"]
print(f"pairs scanned: {len(rows)}; max b: {max(b for a, b in rows)}; cmax = {cmax}")
def is_good(x, y, z):
    t = sorted((x, y, z)); r = rows.get((t[0], t[1]))
    return None if (r is None or t[2] > cmax) else (t[2] in r)
def universal(p, q):
    """S(p,q,r) real-rooted for ALL r in 1..cmax (including r < q, read from the other rows)"""
    res = [is_good(p, q, r) for r in range(1, cmax + 1)]
    return None if None in res else all(res)
univ = [(a, b) for (a, b) in sorted(rows) if universal(a, b)]
print("universal (a,b) [all r in 1..cmax]:", univ)
print("not decidable from the rows present (missing rows):", [(a, b) for (a, b) in sorted(rows) if universal(a, b) is None][:10])
c1_fail = [(a, b) for (a, b), cs in sorted(rows.items()) if b + 1 <= cmax and (b + 1) not in cs]
print("C1 violations  S(a,b,b+1) not real-rooted:", c1_fail[:20], "...(count %d)" % len(c1_fail))
c2_fail = [(a, a + 1) for a in range(1, 400) if (a, a + 1) in rows and rows[(a, a + 1)] != set(range(a + 1, cmax + 1))]
print("C2 violations:", c2_fail)
nonuniv = [(a, b) for (a, b) in sorted(rows) if (a, b) not in univ]
print("non-universal pairs with a good c beyond 2b+12 (possible infinite families):",
      [(a, b, max(rows[(a, b)])) for (a, b) in nonuniv if rows[(a, b)] and max(rows[(a, b)]) > 2 * b + 12 and max(rows[(a, b)]) > 0][:40])
print("\na = 1 rows (b: good c):")
for (a, b), cs in sorted(rows.items()):
    if a == 1: print(f"  b={b}: {sorted(cs)}   [rule b+1,b+4,2b+8 -> {[b+1,b+4,2*b+8]}]")
