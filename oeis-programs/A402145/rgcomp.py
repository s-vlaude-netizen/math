#!/usr/bin/env python3
"""A402145: number of integer compositions of n that have 1-based restricted growth and whose reverse also has 1-based restricted growth.
(1-based RGS: a_1 = 1 and a_i <= 1 + max(a_1..a_{i-1}).)

Characterisation used for the polynomial-time count (proved in README.md): a composition (a_1..a_j) qualifies iff its values are exactly {1..M} and
first(1) < first(2) < ... < first(M) and last(1) > last(2) > ... > last(M)   (first/last = positions of the first/last occurrence).
Left to right DP:  phase A (no value closed yet): state mx = current maximum (all of 1..mx have occurred); next part v in 1..mx+1;
the part v = new maximum may be declared the LAST occurrence of the maximum M = mx' (it "closes" M), which moves to phase B with c = M;
phase B: values >= c are closed (they may not occur any more), next part v in 1..c-1; v = c-1 may be declared the last occurrence of c-1 (c -> c-1);
the composition ends exactly when c = 1.
Usage: python3 rgcomp.py N [brute]     prints a(1..N); with 'brute' also compares with direct enumeration of all compositions (N <= 22)."""
import sys

def rg(seq):
    mx = 0
    for v in seq:
        if v > mx + 1: return False
        mx = max(mx, v)
    return seq[0] == 1

def brute(n):
    cnt = 0
    def rec(prefix, rest):
        nonlocal cnt
        if rest == 0:
            if rg(prefix) and rg(prefix[::-1]): cnt += 1
            return
        for v in range(1, rest + 1):
            # forward prefix pruning
            mx = max(prefix) if prefix else 0
            if v > mx + 1: break
            rec(prefix + [v], rest - v)
    rec([], n)
    return cnt

def count(N):
    # A[s][mx], B[s][c]
    Kmax = int((2 * N) ** 0.5) + 3
    A = [[0] * (Kmax + 2) for _ in range(N + 1)]
    B = [[0] * (Kmax + 2) for _ in range(N + 1)]
    A[0][0] = 1
    res = [0] * (N + 1)
    for s in range(N + 1):
        # phase A transitions
        for mx in range(Kmax + 1):
            w = A[s][mx]
            if not w: continue
            for v in range(1, mx + 2):
                t = s + v
                if t > N: break
                m2 = max(mx, v)
                A[t][m2] += w                      # not closing
                if v == m2:                        # v is the maximum: may close it (last occurrence of M = m2)
                    if m2 == 1:
                        res[t] += w                # c becomes ... M = 1 closed -> c = 1 -> composition ends
                    else:
                        B[t][m2] += w
        for c in range(2, Kmax + 2):
            w = B[s][c]
            if not w: continue
            for v in range(1, c):
                t = s + v
                if t > N: break
                B[t][c] += w                       # not closing
                if v == c - 1:                     # last occurrence of c-1
                    if c - 1 == 1: res[t] += w
                    else: B[t][c - 1] += w
    return res

if __name__ == '__main__':
    N = int(sys.argv[1])
    r = count(N)
    print(','.join(str(r[n]) for n in range(1, N + 1)))
    if len(sys.argv) > 2 and sys.argv[2] == 'brute':
        b = [brute(n) for n in range(1, N + 1)]
        print('brute :', ','.join(map(str, b)))
        print('equal:', b == r[1:])
