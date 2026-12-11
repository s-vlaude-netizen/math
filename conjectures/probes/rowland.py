#!/usr/bin/env python3
"""Probe: Rowland-type recurrences  a(n) = a(n-1) + gcd(f(n), a(n-1)).
For each variant (f, a(1)) look at the differences d(n) = gcd(f(n), a(n-1)): which values occur (1, primes, prime powers, ...)."""
import sys, math
from sympy import isprime, factorint

def fam(name):
    if name == 'n':      return lambda n: n
    if name == 'n+1':    return lambda n: n + 1
    if name == '2n':     return lambda n: 2 * n
    if name == '2n+1':   return lambda n: 2 * n + 1
    if name == 'n^2':    return lambda n: n * n
    if name == 'tri':    return lambda n: n * (n + 1) // 2
    if name == 'n!':     return lambda n: math.factorial(n) if n < 30 else None
    raise ValueError

def kind(d):
    if d == 1: return '1'
    f = factorint(d)
    if len(f) == 1:
        p, e = next(iter(f.items()))
        return 'p' if e == 1 else 'pk'
    return 'comp'

def run(fname, a1, N):
    f = fam(fname); a = a1; kinds = {}; primes = []
    for n in range(2, N + 1):
        d = math.gcd(f(n), a)
        k = kind(d); kinds[k] = kinds.get(k, 0) + 1
        if k == 'p' and (not primes or primes[-1] != d) and d not in primes: primes.append(d)
        a += d
    return kinds, primes[:12]

if __name__ == '__main__':
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
    for fname in ['n', 'n+1', '2n', '2n+1', 'n^2', 'tri']:
        for a1 in range(1, 41):
            kinds, primes = run(fname, a1, N)
            if kinds.get('comp', 0) == 0 and kinds.get('pk', 0) == 0:
                print(f"f={fname:5s} a(1)={a1:3d}: only 1 and primes  (count of prime-differences {kinds.get('p',0)}); first primes: {primes}")
