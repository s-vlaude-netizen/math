// Independent check for A360192 (one n at a time); does NOT use the interval/nesting lemma of gridmeans.c.
// Step 1: DP over all n^2 grid points: tab[m][Sx] = bitset over Sy of the attainable (m, Sx, Sy) = (size, sum of x, sum of y) of subsets.
// Step 2: the mean is (Sx/m, Sy/m); a reduced triple (X, Y, m') (gcd(X,Y,m') = 1) occurs iff some multiple (tX, tY, t m') is attained.
//         For each m' a bitmap over (X, Y) is filled from all attained triples (Sx, Sy, m = t m') with t | Sx, t | Sy and gcd(Sx/t, Sy/t, m') = 1;
//         the answer is the total number of set bits.
// Usage: ./gridmeans_check n [threads]
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <omp.h>
typedef long long ll; typedef unsigned long long u64;
static ll gcdll(ll a, ll b) { while (b) { ll t = a % b; a = b; b = t; } return a; }
int main(int argc, char **argv) {
    int n = atoi(argv[1]); if (argc > 2) omp_set_num_threads(atoi(argv[2]));
    ll M = (ll)n * n, SX = (ll)n * M;                      // m <= M, Sx <= n*m <= SX, Sy <= SX
    size_t WY = (size_t)(SX / 64) + 3;
    u64 *tab = calloc((size_t)(M + 1) * (SX + 1) * WY, 8);
    if (!tab) { fprintf(stderr, "out of memory (%.2f GB)\n", (double)(M + 1) * (SX + 1) * WY * 8 / 1e9); return 1; }
    #define ROW(m, sx) (tab + ((size_t)(m) * (SX + 1) + (sx)) * WY)
    ROW(0, 0)[0] = 1;
    ll cur = 0;                                            // number of points added so far
    for (int y = 1; y <= n; y++) for (int x = 1; x <= n; x++) {
        size_t ws = (size_t)y >> 6; int bs = y & 63; ll sxcur = (ll)n * cur; size_t wcur = (size_t)((sxcur) / 64) + 1; if (wcur + ws + 1 > WY) wcur = WY - ws - 1;
        for (ll m = cur; m >= 0; m--) {
            ll sxm = (ll)n * m;
            #pragma omp parallel for schedule(static)
            for (ll sx = 0; sx <= sxm; sx++) {
                u64 *src = ROW(m, sx), *dst = ROW(m + 1, sx + x);
                if (bs == 0) for (size_t i = 0; i < wcur; i++) dst[i + ws] |= src[i];
                else for (size_t i = 0; i < wcur; i++) { u64 v = src[i]; dst[i + ws] |= v << bs; dst[i + ws + 1] |= v >> (64 - bs); }
            }
        }
        cur++;
    }
    ll total = 0;
    for (ll mp = 1; mp <= M; mp++) {
        ll R = (ll)n * mp + 1;                             // X, Y in [0, n*mp]
        u64 *bm = calloc((size_t)((R * R) / 64 + 2), 8);
        int primes[8], np = 0; { ll mm = mp; for (ll p = 2; p * p <= mm; p++) if (mm % p == 0) { primes[np++] = (int)p; while (mm % p == 0) mm /= p; } if (mm > 1) primes[np++] = (int)mm; }
        for (ll t = 1; t * mp <= M; t++) {
            ll m = t * mp;
            ll Xmax = ((ll)n * m) / t;
            #pragma omp parallel for schedule(dynamic, 16)
            for (ll X = 0; X <= Xmax; X++) {
                ll sx = X * t; u64 *row = ROW(m, sx);
                for (size_t w = 0; w < WY; w++) {
                    u64 v = row[w];
                    while (v) {
                        int b = __builtin_ctzll(v); v &= v - 1; ll sy = (ll)w * 64 + b;
                        if (sy % t) continue; ll Y = sy / t;
                        int bad = 0; for (int i = 0; i < np; i++) if (X % primes[i] == 0 && Y % primes[i] == 0) { bad = 1; break; }
                        if (bad) continue;
                        ll idx = X * R + Y; __atomic_fetch_or(&bm[idx >> 6], 1ULL << (idx & 63), __ATOMIC_RELAXED);
                    }
                }
            }
        }
        ll cnt = 0; for (ll i = 0; i < (R * R) / 64 + 2; i++) cnt += __builtin_popcountll(bm[i]);
        total += cnt; free(bm);
    }
    printf("n=%d: %lld distinct means\n", n, total);
    return 0;
}
