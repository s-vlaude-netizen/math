// A398089, independent second program.  Differences from loesch.c:
//  (1) Lucy stage with two completely multiplicative functions (1 and the character chi_3) instead of the two residue-class counters;
//  (2) the count is organised as  m = h * k^2  with h composed of 3 and primes = 1 (mod 3) only and k composed of primes = 2 (mod 3) only
//      (the unique decomposition of a Loeschian number):  #{m <= X} = sum over such k, k^2 <= X, of  H(X / k^2),
//      H(y) = number of h <= y composed of the primes in P = {3} u {p = 1 mod 3}  (a plain smooth-number recursion, no parity conditions).
// Usage: ./loesch2 n      prints  n  a(n)       ./loesch2 -x X   prints #{1 <= m <= X Loeschian}
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <math.h>
#include <omp.h>
typedef int64_t i64;
static i64 X, sq, Lmax;
static i64 *sa, *sb, *la, *lb;        // A = pi-like counter, B = character sums; small[v], large[i] (v = X/i > sq)
static uint32_t *pr; static i64 np;
static i64 *gpp;                      // gpp[k] = number of P-primes among pr[0..k-1]
static i64 isq(i64 n) { i64 r = (i64)sqrtl((long double)n); while (r * r > n) r--; while ((r + 1) * (r + 1) <= n) r++; return r; }
static inline i64 qdiv(i64 a, i64 d) { return a / d; }
static inline i64 getA(i64 v) { return v <= sq ? sa[v] : la[X / v]; }
static inline i64 getB(i64 v) { return v <= sq ? sb[v] : lb[X / v]; }
static inline i64 GP(i64 v) {         // number of primes <= v that are 3 or = 1 mod 3
    if (v < 3) return 0;
    i64 A = getA(v), B = getB(v);
    return (A - 1 + B) / 2 + 1;       // pi_1(v) = (pi(v) - 1 + B)/2   (the -1 removes the prime 3), plus the prime 3
}
static i64 SH(i64 v, i64 k) {         // number of m, 2 <= m <= v, composed of P-primes only, lpf(m) >= pr[k]
    if (k < np && (i64)pr[k] > v) return 0;
    i64 res = GP(v) - gpp[k < np ? k : np];
    if (k >= np) return res > 0 ? res : 0;
    for (i64 j = k; j < np; j++) {
        i64 p = pr[j];
        if (p * p > v) break;
        if (p % 3 == 2) continue;
        i64 pe = p;
        while (pe <= v / p) { res += SH(v / pe, j + 1) + 1; pe *= p; }
    }
    return res;
}
static i64 total;
static i64 CUT;
static void SHt(i64 v, i64 k);
static i64 SH_par(i64 v, i64 k) {
    if (k < np && (i64)pr[k] > v) return 0;
    i64 res = GP(v) - gpp[k < np ? k : np];
    if (k >= np) return res > 0 ? res : 0;
    for (i64 j = k; j < np; j++) {
        i64 p = pr[j];
        if (p * p > v) break;
        if (p % 3 == 2) continue;
        i64 pe = p;
        while (pe <= v / p) {
            i64 c = v / pe;
            if (c > CUT) {
                #pragma omp task firstprivate(c, j)
                SHt(c, j + 1);
            } else res += SH(c, j + 1);
            res += 1; pe *= p;
        }
    }
    return res;
}
static void SHt(i64 v, i64 k) { i64 r = SH_par(v, k);
    #pragma omp atomic
    total += r; }
// enumerate k (all prime factors = 2 mod 3), k <= kmax, calling cnt(X / k^2)
static i64 *klist; static i64 nk, kcap;
static void gen_k(i64 k, i64 start) {
    if (nk == kcap) { kcap = kcap ? 2 * kcap : 1 << 20; klist = realloc(klist, kcap * sizeof(i64)); }
    klist[nk++] = k;
    for (i64 j = start; j < np; j++) {
        i64 p = pr[j];
        if (p % 3 != 2) continue;
        if (k * p > sq) break;                     // k <= sq  <=>  k^2 <= X  (sq = floor(sqrt X))
        gen_k(k * p, j);                            // non-decreasing primes: k = product with repetition allowed
    }
}
static i64 count(i64 Xin, int threads) {
    X = Xin; sq = isq(X); Lmax = X / (sq + 1);
    char *comp = calloc(sq + 2, 1);
    for (i64 i = 2; i * i <= sq; i++) if (!comp[i]) for (i64 j = i * i; j <= sq; j += i) comp[j] = 1;
    np = 0; for (i64 i = 2; i <= sq; i++) if (!comp[i]) np++;
    pr = malloc(sizeof(uint32_t) * (np + 1)); gpp = malloc(sizeof(i64) * (np + 2));
    { i64 t = 0; for (i64 i = 2; i <= sq; i++) if (!comp[i]) pr[t++] = (uint32_t)i; }
    free(comp);
    gpp[0] = 0; for (i64 k = 0; k < np; k++) gpp[k + 1] = gpp[k] + (pr[k] % 3 != 2);
    sa = malloc(sizeof(i64) * (sq + 2)); sb = malloc(sizeof(i64) * (sq + 2)); la = malloc(sizeof(i64) * (Lmax + 2)); lb = malloc(sizeof(i64) * (Lmax + 2));
    #define BINIT(v) ((((v) + 2) / 3 - 1) - (((v) + 1) / 3))      /* sum of chi(m), 2 <= m <= v : (#m=1 mod 3, m>=2) - (#m=2 mod 3) */
    for (i64 v = 0; v <= sq; v++) { sa[v] = v >= 1 ? v - 1 : 0; sb[v] = v >= 1 ? BINIT(v) : 0; }
    for (i64 i = 1; i <= Lmax; i++) { i64 v = X / i; la[i] = v - 1; lb[i] = BINIT(v); }
    double t0 = omp_get_wtime();
    for (i64 k = 0; k < np; k++) {
        i64 p = pr[k]; if (p * p > X) break;
        int chi = (p % 3 == 1) ? 1 : (p % 3 == 2 ? -1 : 0);
        i64 ca = sa[p - 1], cb = sb[p - 1];
        i64 ilim = X / (p * p); if (ilim > Lmax) ilim = Lmax;
        for (i64 i = 1; i <= ilim; i++) {
            i64 d = i * p, a, b;
            if (d <= Lmax) { a = la[d]; b = lb[d]; } else { i64 w = X / d; a = sa[w]; b = sb[w]; }
            la[i] -= a - ca; lb[i] -= chi * (b - cb);
        }
        for (i64 v = sq; v >= p * p; v--) { i64 w = v / p; sa[v] -= sa[w] - ca; sb[v] -= chi * (sb[w] - cb); }
    }
    double t1 = omp_get_wtime();
    fprintf(stderr, "# X=%lld Lucy(chars) %.1fs pi(X)=%lld\n", (long long)X, t1 - t0, (long long)getA(X));
    fprintf(stderr, "# pi1(X)=%lld\n", (long long)((getA(X) - 1 + getB(X)) / 2));
    nk = 0; kcap = 0; klist = NULL; gen_k(1, 0);
    i64 res = 0;
    if (threads > 1) {
        omp_set_num_threads(threads);
        CUT = X / 2048; if (CUT < 1000) CUT = 1000;
        total = 0;
        #pragma omp parallel
        {
            #pragma omp single
            {
                // k = 1 (the big tree) with tasks; the other k in a dynamic loop afterwards
                i64 r1 = SH_par(X, 0);
                #pragma omp atomic
                total += r1;
            }
        }
        res = total + 1;                             // + 1 for h = 1 (m = k^2 with k = 1): m = 1
        i64 rest = 0;
        #pragma omp parallel for schedule(dynamic, 16) reduction(+: rest)
        for (i64 t = 1; t < nk; t++) { i64 y = X / (klist[t] * klist[t]); rest += 1 + SH(y, 0); }
        res += rest;
    } else {
        for (i64 t = 0; t < nk; t++) { i64 y = X / (klist[t] * klist[t]); res += 1 + SH(y, 0); }
    }
    fprintf(stderr, "# k-list %lld, DFS %.1fs\n", (long long)nk, omp_get_wtime() - t1);
    free(sa); free(sb); free(la); free(lb); free(pr); free(gpp); free(klist);
    return res;
}
int main(int argc, char **argv) {
    if (argc < 2) return 1;
    if (!strcmp(argv[1], "-x")) { printf("%lld\n", (long long)count(atoll(argv[2]), argc > 3 ? atoi(argv[3]) : 1)); return 0; }
    int n = atoi(argv[1]); int th = argc > 2 ? atoi(argv[2]) : 1;
    i64 Xv = 1; for (int i = 0; i < n; i++) Xv *= 10; Xv -= 1;
    i64 c = Xv >= 1 ? count(Xv, th) : 0;
    printf("%d %lld\n", n, (long long)(1 + c));
    return 0;
}
