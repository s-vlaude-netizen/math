// Independent check for A382383, one n at a time.  No translation reduction and no incremental union:
// DP over all subsets of {0..n-1}: B[m][S1] = bitset of reachable S2 = sum of squares (shift-or over the elements 0..n-1).
// Every reachable triple (m,S1,S2), m >= 1, gives Q = m*S2 - S1^2 (variance = Q/m^2); the distinct pairs (m,Q) are written to a
// binary file of uint64 records (Q << 8 | m).  The reduction to distinct *fractions* is done by nvar_check.py (numpy), not here.
// Usage: ./nvar_check n out.bin
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <omp.h>
typedef unsigned long long u64; typedef long long ll;
int main(int argc, char **argv) {
    int n = atoi(argv[1]);
    ll S1MAX = (ll)n * (n - 1) / 2, S2MAX = (ll)(n - 1) * n * (2 * n - 1) / 6;
    size_t WW = (size_t)(S2MAX / 64) + 3;
    // compact layout: for m elements chosen from {0..n-1} the sum S1 lies in [m(m-1)/2, m(2n-m-1)/2]
    ll *roff = malloc(sizeof(ll) * (n + 2)); ll rows = 0;
    for (int m = 0; m <= n; m++) { roff[m] = rows; rows += (ll)m * (n - m) + 1; }
    u64 *B = calloc((size_t)rows * WW, 8);
    if (!B) { fprintf(stderr, "oom (%.2f GB)\n", (double)rows * WW * 8 / 1e9); return 1; }
    #define LO(m) ((ll)(m) * ((m) - 1) / 2)
    #define R(m, s1) (B + ((size_t)(roff[m] + (s1) - LO(m))) * WW)
    R(0, 0)[0] = 1;
    ll s1cur = 0, s2cur = 0;
    for (int x = 0; x < n; x++) {                      // add element x
        ll sh = (ll)x * x; size_t ws = sh >> 6; int bs = sh & 63; size_t wcur = (size_t)(s2cur / 64) + 1;
        for (int m = x; m >= 0; m--) {
            #pragma omp parallel for schedule(static)
            for (ll s1 = LO(m); s1 <= LO(m) + (ll)m * (x - m); s1++) {     // reachable sums of m elements from {0..x-1}
                u64 *src = R(m, s1), *dst = R(m + 1, s1 + x);
                if (bs == 0) for (size_t i = 0; i < wcur; i++) dst[i + ws] |= src[i];
                else for (size_t i = 0; i < wcur; i++) { u64 v = src[i]; dst[i + ws] |= v << bs; dst[i + ws + 1] |= v >> (64 - bs); }
            }
        }
        s1cur += x; s2cur += sh;
    }
    // enumerate: per-m bitmaps of Q
    ll *qw = malloc(sizeof(ll) * (n + 1)); u64 **Qb = malloc(sizeof(u64 *) * (n + 1));
    for (int m = 1; m <= n; m++) { ll qmax = (ll)m * S2MAX + 1; qw[m] = qmax / 64 + 2; Qb[m] = calloc(qw[m], 8); }
    for (int m = 1; m <= n; m++) {
        #pragma omp parallel for schedule(dynamic, 8)
        for (ll s1 = LO(m); s1 <= LO(m) + (ll)m * (n - m); s1++) {
            u64 *row = R(m, s1); ll sq = s1 * s1;
            for (size_t w = 0; w < WW; w++) {
                u64 v = row[w];
                while (v) { int b = __builtin_ctzll(v); v &= v - 1; ll S2 = (ll)(w * 64 + b); ll Q = (ll)m * S2 - sq;
                    if (Q < 0) { fprintf(stderr, "negative Q\n"); exit(3); }
                    __atomic_fetch_or(&Qb[m][Q >> 6], 1ULL << (Q & 63), __ATOMIC_RELAXED); }
            }
        }
    }
    FILE *f = fopen(argv[2], "wb"); ll cnt = 0;
    for (int m = 1; m <= n; m++) for (ll w = 0; w < qw[m]; w++) { u64 v = Qb[m][w]; while (v) { int b = __builtin_ctzll(v); v &= v - 1; u64 rec = ((u64)(w * 64 + b) << 8) | (u64)m; fwrite(&rec, 8, 1, f); cnt++; } }
    fclose(f); printf("n=%d: %lld distinct (m,Q) pairs written\n", n, cnt);
    return 0;
}
