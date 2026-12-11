import sys, math, pickle
from load_oeis import load_terms, load_names
seqs = load_terms(minlen=30); names = load_names()
print("sequences with >= 30 terms:", len(seqs), flush=True)

def is_mult(t, off):
    """terms t[i] <-> n = i + off.  multiplicative on the available range (needs a(1)=1)."""
    L = len(t)
    def a(n):
        return t[n - off]
    if off > 1 or off + L - 1 < 30: return False
    if a(1) != 1: return False
    top = off + L - 1
    # require checks on a decent range
    checks = 0
    for m in range(2, top + 1):
        for n in range(m + 1, top // m + 1):
            if math.gcd(m, n) == 1 and m * n <= top:
                if m < off or n < off or m * n < off: continue
                if a(m * n) != a(m) * a(n): return False
                checks += 1
    return checks >= 40

hits = []
for aid, t in seqs.items():
    for off in (1, 0):
        tt = t if off == 1 else t       # alignment: off=1 means t[0] is n=1 ; off=0 means t[0] is n=0
        if off == 0:
            # a(0) is free; multiplicativity on n>=1 : use t[1:] with offset 1
            tt = t[1:]
            if len(tt) < 30: continue
        if is_mult(tt, 1):
            hits.append((aid, off)); break
print("multiplicative (alignment n>=1) sequences:", len(hits))
pickle.dump(hits, open('/tmp/claude-0/s/631182517182/scratchpad/mult_hits.pkl', 'wb'))
# drop the obviously trivial ones: constants / powers / very small values
def trivial(t):
    return len(set(t[:30])) <= 2
rows = [(aid, off) for aid, off in hits if not trivial(seqs[aid])]
print("non-trivial hits:", len(rows))
import re
kw = re.compile(r'multiplicative|totient|sigma|divisor|Moebius|Mobius|Liouville|Dirichlet|unitary|phi\(|sum of the .* divisors|number of divisors|squarefree|abelian groups|characteristic function|powers of|Jordan|Dedekind|n\^|\(n\)|Kronecker|Legendre|Ramanujan|coefficients? of|Expansion|expansion', re.I)
rest = [(aid, off) for aid, off in rows if not kw.search(names.get(aid, ''))]
print("after dropping names with obvious number-theory keywords:", len(rest))
for aid, off in rest[:150]:
    print(f"A{aid:06d}", seqs[aid][:12], names.get(aid, '')[:110])
