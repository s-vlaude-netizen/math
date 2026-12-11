#!/usr/bin/env python3
"""Exact class-multiplication support tables for the symmetric group S_n via the character table
(Murnaghan-Nakayama), plus an independent brute-force table for small n used as a cross-check.

support[A][B] = set of classes K with a_{AB}^K > 0, i.e. the classes met by C_A * C_B.
a_{AB}^K = |A||B|/|G| * sum_chi chi(A) chi(B) chi(K) / chi(1)   (characters of S_n are integers).
Zero/non-zero is decided from the integer S = sum_chi chi(A)chi(B)chi(K) * (L/chi(1)) (L = lcm of degrees)
computed modulo three primes ~2^26 (a non-zero integer vanishes mod all three with probability < 1e-22)."""
import sys, itertools, functools
from math import factorial
import numpy as np

def partitions(n, maxpart=None):
    if maxpart is None: maxpart = n
    if n == 0: yield (); return
    for k in range(min(n, maxpart), 0, -1):
        for rest in partitions(n - k, k):
            yield (k,) + rest

def class_size(n, lam):
    z = 1
    from collections import Counter
    for part, mult in Counter(lam).items():
        z *= part ** mult * factorial(mult)
    return factorial(n) // z

def beta_set(lam, k):
    lam = list(lam) + [0] * (k - len(lam))
    return tuple(sorted((lam[i] + (k - 1 - i)) for i in range(k)))

@functools.lru_cache(maxsize=None)
def mn(beta, mu):
    """character value chi^lambda(mu), lambda given by its beta-set (tuple, ascending), mu a tuple of cycle lengths"""
    if not mu: return 1
    r = mu[0]; rest = mu[1:]
    bs = set(beta); total = 0
    for b in beta:
        nb = b - r
        if nb >= 0 and nb not in bs:
            # sign = (-1)^(number of beads strictly between nb and b)
            cnt = sum(1 for x in beta if nb < x < b)
            newbeta = tuple(sorted((bs - {b}) | {nb}))
            total += (-1) ** cnt * mn(newbeta, rest)
    return total

def char_table(n):
    parts = list(partitions(n))
    k = n  # enough beads
    X = [[mn(beta_set(lam, k), mu) for mu in parts] for lam in parts]
    return parts, X

PRIMES = (67108859, 67108837, 67108819)  # primes just below 2^26

def support_table(n):
    parts, X = char_table(n)
    p = len(parts)
    deg = [X[i][p - 1] if False else X[i][parts.index(tuple([1] * n))] for i in range(p)]  # chi(1)
    Xn = np.array(X, dtype=object)
    sizes = [class_size(n, mu) for mu in parts]
    supp = np.zeros((p, p, p), dtype=bool)
    from math import lcm
    L = 1
    for d in deg: L = lcm(L, d)
    for q in PRIMES:
        Xm = np.array([[x % q for x in row] for row in X], dtype=np.int64)       # [chi][class]
        w = np.array([(L // d) % q for d in deg], dtype=np.int64)               # L/chi(1) mod q
        Xw = (Xm * w[:, None]) % q                                               # [chi][K], includes weight
        for a in range(p):
            for b in range(a, p):
                u = (Xm[:, a] * Xm[:, b]) % q                                    # [chi]
                s = (u[:, None] * Xw) % q                                        # [chi][K]
                S = s.sum(axis=0) % q                                            # [K]
                nz = S != 0
                supp[a, b] |= nz
                supp[b, a] |= nz
    return parts, supp, sizes

def brute_support(n):
    """independent: enumerate the whole group.  For each K (representative k) and each g in S_n: class(g)=A,
    class(g^-1 k)=B  ==> K in A*B."""
    parts = list(partitions(n)); idx = {mu: i for i, mu in enumerate(parts)}
    p = len(parts)
    def ctype(perm):
        seen = [False] * n; ct = []
        for i in range(n):
            if not seen[i]:
                l = 0; j = i
                while not seen[j]: seen[j] = True; j = perm[j]; l += 1
                ct.append(l)
        return tuple(sorted(ct, reverse=True))
    def rep(mu):
        perm = list(range(n)); pos = 0
        for l in mu:
            for t in range(l): perm[pos + t] = pos + (t + 1) % l
            pos += l
        return perm
    supp = np.zeros((p, p, p), dtype=bool)
    reps = [rep(mu) for mu in parts]
    for g in itertools.permutations(range(n)):
        ginv = [0] * n
        for i, x in enumerate(g): ginv[x] = i
        A = idx[ctype(g)]
        for K, k in enumerate(reps):
            h = [ginv[k[i]] for i in range(n)]       # g^-1 * k  (apply k, then g^-1)
            supp[A, idx[ctype(h)], K] = True
    return parts, supp

if __name__ == '__main__':
    n = int(sys.argv[1])
    parts, supp, sizes = support_table(n)
    print("n =", n, " classes:", len(parts))
    if len(sys.argv) > 2 and sys.argv[2] == 'check':
        parts2, supp2 = brute_support(n)
        assert parts2 == parts
        print("brute force table equals character-table table:", bool((supp == supp2).all()))
