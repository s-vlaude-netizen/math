import sys
from spiders import spider_poly, real_rooted
C = int(sys.argv[1]) if len(sys.argv) > 1 else 60
print("3-leg spiders S(a,b,c), a<=b<=c<=%d; for each (a,b): list of c with real-rooted I(S;x) (compressed ranges)" % C)
def ranges(cs):
    out = []; s = None; prev = None
    for c in cs:
        if s is None: s = prev = c
        elif c == prev + 1: prev = c
        else: out.append((s, prev)); s = prev = c
    if s is not None: out.append((s, prev))
    return ' '.join(f"{a}" if a == b else f"{a}-{b}" for a, b in out)
for a in range(1, 13):
    for b in range(a, 25):
        cs = [c for c in range(b, C + 1) if real_rooted(spider_poly((a, b, c)))]
        if cs: print(f"(a,b)=({a},{b}): c in {ranges(cs)}")
