// res2.c = res.c (the canonical branch's program) with TWO changes that do not touch the algorithm:
//   (a) load balance: the (i, j-block) pairs are flattened into one parallel loop (in res.c, schedule(dynamic,256) over i gives
//       the cases k = 1..5, where |S_k| <= 160, to a single thread, so res.c ran at about 110% CPU on 3 threads);
//   (b) the last n (= NMAX) is only counted, S_NMAX is not collected (it would need 8 bytes per element in memory);
//   plus the automatic pass count for n < NMAX uses 2.0e8 instead of 1.2e8 table slots per pass.
// Everything else (keys, gcd, hash, table, the recursion S_n = {x+y, xy/(x+y)}) is the same code.
// A399054: number of distinct resistances of series-parallel circuits with exactly n resistors, each 1 or 2 ohm.
// S_1 = {1, 2},  S_n = { x + y, x y/(x + y) : x in S_k, y in S_{n-k}, 1 <= k <= n/2 }  (reduced fractions p/q, stored as key = p << 24 | q).
// For the memory: S_n is built in P passes; pass b keeps only the candidates whose hash class (mixing of the key) is b (open-addressing table, lock-free insertion).
// Usage: ./res NMAX [P_for_the_last_n] [threads]     prints  n  |S_n|   for n = 1..NMAX  (earlier n use a pass count chosen automatically)
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <omp.h>
typedef uint64_t u64; typedef uint32_t u32;
static inline u64 gcd64(u64 a, u64 b) {
    if (!a) return b; if (!b) return a;
    int sh = __builtin_ctzll(a | b);
    a >>= __builtin_ctzll(a);
    do { b >>= __builtin_ctzll(b); if (a > b) { u64 t = a; a = b; b = t; } b -= a; } while (b);
    return a << sh;
}
static inline u64 mix(u64 x) { x ^= x >> 33; x *= 0xff51afd7ed558ccdULL; x ^= x >> 33; x *= 0xc4ceb9fe1a85ec53ULL; x ^= x >> 33; return x; }
#define PBITS 24
static inline u64 mk(u64 p, u64 q) { if ((p >> (64 - PBITS)) || (q >> PBITS)) { fprintf(stderr, "key overflow p=%llu q=%llu\n", (unsigned long long)p, (unsigned long long)q); exit(2); } return (p << PBITS) | q; }
int main(int argc, char **argv) {
    int NMAX = atoi(argv[1]); int Plast = argc > 2 ? atoi(argv[2]) : 0; int th = argc > 3 ? atoi(argv[3]) : 1;
    omp_set_num_threads(th);
    u64 *S[64]; u64 cnt[64];
    S[1] = malloc(2 * sizeof(u64)); S[1][0] = mk(1, 1); S[1][1] = mk(2, 1); cnt[1] = 2;
    printf("1 2\n"); fflush(stdout);
    for (int n = 2; n <= NMAX; n++) {
        double t0 = omp_get_wtime();
        double est = 3.9 * (double)cnt[n - 1]; if (n <= 4) est = 40;           // upper estimate of |S_n|
        int P = (n == NMAX && Plast > 0) ? Plast : 1;
        if (!(n == NMAX && Plast > 0)) { while (est / P > 2.0e8) P *= 2; }
        u64 cap = 1024; while ((double)cap < 1.9 * est / P) cap <<= 1;
        u64 mask = cap - 1;
        u64 *tab = calloc(cap, sizeof(u64));
        if (!tab) { fprintf(stderr, "alloc failed (%llu slots)\n", (unsigned long long)cap); return 3; }
        u64 total = 0; u64 *out = NULL; u64 outcap = 0;
        for (int b = 0; b < P; b++) {
            u64 cntb = 0;
            for (int k = 1; k <= n / 2; k++) {
                u64 *A = S[k], *B = S[n - k]; u64 na = cnt[k], nb = cnt[n - k];
                const u64 JB = 16384; u64 nblk = (nb + JB - 1) / JB;
                #pragma omp parallel for schedule(dynamic, 1) reduction(+: cntb)
                for (u64 blk = 0; blk < na * nblk; blk++) {
                    u64 i = blk / nblk, jlo = (blk % nblk) * JB, jhi = jlo + JB < nb ? jlo + JB : nb;
                    u64 p1 = A[i] >> PBITS, q1 = A[i] & ((1ULL << PBITS) - 1);
                    for (u64 j = jlo; j < jhi; j++) {
                        u64 p2 = B[j] >> PBITS, q2 = B[j] & ((1ULL << PBITS) - 1);
                        u64 s = p1 * q2 + p2 * q1;
                        for (int w = 0; w < 2; w++) {
                            u64 a, c;
                            if (w == 0) { a = s; c = q1 * q2; } else { a = p1 * p2; c = s; }
                            u64 g = gcd64(a, c); u64 key = mk(a / g, c / g);
                            u64 h = mix(key);
                            if (P > 1 && (int)((h >> 40) % (u64)P) != b) continue;
                            u64 pos = h & mask;
                            for (;;) {
                                u64 cur = __atomic_load_n(&tab[pos], __ATOMIC_RELAXED);
                                if (cur == key) break;
                                if (cur == 0) {
                                    u64 expect = 0;
                                    if (__atomic_compare_exchange_n(&tab[pos], &expect, key, 0, __ATOMIC_RELAXED, __ATOMIC_RELAXED)) { cntb++; break; }
                                    if (expect == key) break;
                                }
                                pos = (pos + 1) & mask;
                            }
                        }
                    }
                }
            }
            if ((double)cntb > 0.9 * (double)cap) { fprintf(stderr, "table too full\n"); return 4; }
            if (n == NMAX) {                                       // last n: count only, clear the table for the next pass
                total += cntb; memset(tab, 0, cap * sizeof(u64));
                fprintf(stderr, "# n=%d pass %d/%d: %llu new keys, %.1f s\n", n, b + 1, P, (unsigned long long)cntb, omp_get_wtime() - t0);
                continue;
            }
            // collect
            if (total + cntb > outcap) { outcap = (total + cntb) * 1; out = realloc(out, outcap * sizeof(u64)); if (!out) { fprintf(stderr, "alloc out failed\n"); return 3; } }
            u64 t = total;
            for (u64 i = 0; i < cap; i++) if (tab[i]) { out[t++] = tab[i]; tab[i] = 0; }
            if (t - total != cntb) { fprintf(stderr, "internal count mismatch %llu %llu\n", (unsigned long long)(t - total), (unsigned long long)cntb); return 5; }
            total = t;
        }
        free(tab);
        S[n] = out; cnt[n] = total;
        printf("%d %llu\n", n, (unsigned long long)total); fflush(stdout);
        fprintf(stderr, "# n=%d P=%d table=%llu slots, %.1f s\n", n, P, (unsigned long long)cap, omp_get_wtime() - t0);
    }
    return 0;
}
