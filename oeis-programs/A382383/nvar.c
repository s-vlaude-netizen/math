// A382383: number of distinct variances of nonempty subsets of {1..n}.
// Method.  Variance is translation invariant, so D(n) = D(n-1) u V(n), where D(n) is the set of variances of nonempty subsets of
// {0..n-1} and V(n) is the set of variances of subsets X of {0..n-1} that contain both 0 and n-1 (every other subset of {0..n-1}
// lies in a translate of {0..n-2}).  For X = {0,n-1} u Z, Z a subset of {1..n-2}, the variance is Q/m^2 with
//     m = |Z|+2,  S1 = (n-1) + sum(Z),  S2 = (n-1)^2 + sum of squares of Z,  Q = m*S2 - S1^2  (so variance = Q/m^2).
// The reachable triples (|Z|, sum Z, sum of squares of Z) for Z in {1..j} are kept as bitsets over the sum of squares
// (knapsack-style DP, incremental in j).  For every n the triples are turned into integers Q, which are marked in one
// bitmap per m; new (m,Q) pairs are reduced to a fraction P/d and counted in a hash set.  a(n) = number of distinct fractions.
// Usage: ./nvar N [threads]    prints "n a(n)" for n = 0..N
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <omp.h>
typedef unsigned long long u64; typedef long long ll;

static u64 *HT; static u64 HM; static ll hcount = 0;
static inline u64 hsh(u64 x) { x ^= x >> 33; x *= 0xff51afd7ed558ccdULL; x ^= x >> 33; x *= 0xc4ceb9fe1a85ec53ULL; x ^= x >> 33; return x; }
static int hins(u64 k) {                       // returns 1 if newly inserted (single-threaded use); keys are > 0
    u64 h = hsh(k) & HM;
    while (HT[h]) { if (HT[h] == k) return 0; h = (h + 1) & HM; }
    HT[h] = k; hcount++;
    if ((u64)hcount * 10 > (HM + 1) * 7) { fprintf(stderr, "hash table too full (%lld entries)\n", hcount); exit(4); }
    return 1;
}
static ll gcdll(ll a, ll b) { while (b) { ll t = a % b; a = b; b = t; } return a; }

int main(int argc, char **argv) {
    int N = atoi(argv[1]); double t0 = omp_get_wtime();
    if (N > 900) { fprintf(stderr, "N too large for the 20-bit denominator field\n"); return 1; }
    if (argc > 2) omp_set_num_threads(atoi(argv[2]));
    if (N < 1) { printf("0 0\n"); return 0; }
    int J = N - 2; if (J < 0) J = 0;
    // layout of the DP table: rows (mp, s1) with mp in 0..J and s1 in [lo(mp), hi(mp)], lo = mp(mp+1)/2, hi = mp(2J-mp+1)/2
    ll *rowoff = malloc(sizeof(ll) * (J + 2)); ll tot = 0;
    for (int mp = 0; mp <= J; mp++) { rowoff[mp] = tot; tot += (ll)mp * (J - mp) + 1; }
    ll S2MAX = (ll)J * (J + 1) * (2 * J + 1) / 6;
    size_t WW = (size_t)(S2MAX / 64) + 3;
    u64 *B = calloc((size_t)tot * WW, sizeof(u64));
    if (!B) { fprintf(stderr, "out of memory (%.2f GB)\n", (double)tot * WW * 8 / 1e9); return 1; }
    fprintf(stderr, "DP table %.2f GB\n", (double)tot * WW * 8 / 1e9);
    #define ROW(mp, s1) (B + ((size_t)(rowoff[mp] + ((s1) - (ll)(mp) * ((mp) + 1) / 2)) * WW))
    // per-m bitmaps of seen Q and temporary bitmaps for the current n
    int M = N; ll *qwords = malloc(sizeof(ll) * (M + 1));
    u64 **seen = malloc(sizeof(u64 *) * (M + 1)), **tmp = malloc(sizeof(u64 *) * (M + 1));
    for (int m = 1; m <= M; m++) {
        ll qmax = (ll)m * m * (N - 1) * (N - 1) / 4 + 2;
        qwords[m] = qmax / 64 + 2; seen[m] = calloc(qwords[m], 8); tmp[m] = calloc(qwords[m], 8);
    }
    // hash table sized for the expected number of distinct variances (about 3.6e6 * (N/64)^6 for N >= 64), load factor <= ~0.45
    double aest = 3.6e6 * __builtin_pow((double)N / 64.0, 6.0); if (aest < 1e6) aest = 1e6;
    u64 hs = 1 << 22; while ((double)hs < 2.2 * aest) hs <<= 1; HM = hs - 1; HT = calloc(hs, 8);
    if (!HT) { fprintf(stderr, "hash table allocation failed\n"); return 1; }
    fprintf(stderr, "hash table %llu slots (%.2f GB)\n", hs, hs * 8.0 / 1e9);
    // the single variance 0 (singletons): key (num=0, den=1)
    hins((0ULL << 20) | 1);
    printf("0 0\n1 1\n"); fflush(stdout);
    ROW(0, 0)[0] = 1;                               // empty Z: (0,0,0)
    int curj = 0;                                    // elements 1..curj have been added to the DP
    for (int n = 2; n <= N; n++) {
        int j = n - 2;
        while (curj < j) {                           // add element e = curj+1
            int e = ++curj; ll sh = (ll)e * e; size_t ws = sh >> 6; int bs = sh & 63;
            ll S2prev = (ll)(e - 1) * e * (2 * e - 1) / 6; size_t wprev = (size_t)(S2prev / 64) + 1;
            for (int mp = e - 1; mp >= 0; mp--) {
                ll lo = (ll)mp * (mp + 1) / 2, hi = (ll)mp * (2 * (e - 1) - mp + 1) / 2;   // reachable s1 with elements 1..e-1
                #pragma omp parallel for schedule(static)
                for (ll s1 = lo; s1 <= hi; s1++) {
                    u64 *src = ROW(mp, s1), *dst = ROW(mp + 1, s1 + e);
                    if (bs == 0) for (size_t i = 0; i < wprev; i++) dst[i + ws] |= src[i];
                    else for (size_t i = 0; i < wprev; i++) { u64 v = src[i]; dst[i + ws] |= v << bs; dst[i + ws + 1] |= v >> (64 - bs); }
                }
            }
        }
        // enumerate V(n)
        ll S2cur = (ll)j * (j + 1) * (2 * j + 1) / 6; size_t wcur = (size_t)(S2cur / 64) + 1;
        ll base1 = n - 1, base2 = (ll)(n - 1) * (n - 1);
        for (int mp = 0; mp <= j; mp++) {
            int m = mp + 2; ll lo = (ll)mp * (mp + 1) / 2, hi = (ll)mp * (2 * j - mp + 1) / 2;
            u64 *tm = tmp[m];
            #pragma omp parallel for schedule(dynamic, 8)
            for (ll s1 = lo; s1 <= hi; s1++) {
                u64 *row = ROW(mp, s1); ll S1 = s1 + base1; ll S1sq = S1 * S1;
                for (size_t w = 0; w < wcur; w++) {
                    u64 x = row[w];
                    while (x) {
                        int b = __builtin_ctzll(x); x &= x - 1;
                        ll S2 = (ll)(w * 64 + b) + base2; ll Q = (ll)m * S2 - S1sq;
                        __atomic_fetch_or(&tm[Q >> 6], 1ULL << (Q & 63), __ATOMIC_RELAXED);
                    }
                }
            }
        }
        // m = 1 and singletons give variance 0 (already counted); process new (m,Q)
        ll newvals = 0;
        for (int m = 2; m <= n; m++) {
            for (ll w = 0; w < qwords[m]; w++) {
                u64 nw = tmp[m][w] & ~seen[m][w];
                while (nw) {
                    int b = __builtin_ctzll(nw); nw &= nw - 1; ll Q = w * 64 + b;
                    ll den = (ll)m * m; ll g = gcdll(Q, den);          // Q = 0 -> g = den
                    u64 key = ((u64)(Q / g) << 20) | (u64)(den / g);
                    newvals += hins(key);
                }
                seen[m][w] |= tmp[m][w]; tmp[m][w] = 0;
            }
        }
        printf("%d %lld\n", n, hcount); fflush(stdout);
        fprintf(stderr, "n=%d done, %.1f s elapsed, new fractions %lld\n", n, omp_get_wtime() - t0, newvals);
    }
    return 0;
}
