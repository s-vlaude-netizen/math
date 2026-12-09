// A398089: number of Loeschian numbers (A003136: x^2 + x*y + y^2, 0 included) that are < 10^n.
// m >= 1 is Loeschian  <=>  every prime q = 2 (mod 3) divides m to an even power.  f(m) = [m Loeschian] is multiplicative:
//   f(3^e) = 1, f(p^e) = 1 (p = 1 mod 3), f(q^e) = [e even] (q = 2 mod 3).
// Count sum_{m <= X} f(m) with the Lucy_Hedgehog sieve (primes <= v in the classes 1, 2 mod 3, for all v = floor(X/i)) and the Min_25 recursion.
// Usage: ./loesch n [threads]        prints  n  a(n)  = 1 (zero) + 1 (m = 1) + S(10^n - 1)
//        ./loesch -x X [threads]     prints the number of Loeschian numbers m with 1 <= m <= X  (for testing)
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <math.h>
#include <time.h>
#include <omp.h>
typedef int64_t i64; typedef uint64_t u64;
static i64 X, sq, Lmax;                     // Lmax = X/(sq+1): large indices i = 1..Lmax have v = X/i > sq
static i64 *s1, *s2, *l1, *l2;              // small[v], v = 0..sq ; large[i], i = 1..Lmax
static uint32_t *pr; static i64 np;         // primes <= sq
static i64 *gpre;                           // gpre[k] = number of "good" primes (3 or = 1 mod 3) among pr[0..k-1]
static i64 isq(i64 n) { i64 r = (i64)sqrtl((long double)n); while (r * r > n) r--; while ((r + 1) * (r + 1) <= n) r++; return r; }
static inline i64 qdiv(i64 a, i64 d) {      // floor(a/d) via double with correction (a < 2^62)
    i64 q = (i64)((double)a / (double)d);
    while (q * d > a) q--;
    while ((q + 1) * d <= a) q++;
    return q;
}
static inline i64 G(i64 v) {                // number of primes q <= v with f(q) = 1: 3 and the primes = 1 mod 3
    if (v < 3) return 0;
    return 1 + (v <= sq ? s1[v] : l1[qdiv(X, v)]);
}
static inline int good(i64 p, int e) { return (p % 3 != 2) || (e % 2 == 0); }
static i64 S(i64 v, i64 k) {                // sum of f(m) over 2 <= m <= v with lpf(m) >= pr[k]  (k = np: no primes left)
    i64 pk = (k < np) ? pr[k] : (i64)sq + 1;
    if (k < np && pk > v) return 0;
    i64 res = G(v) - gpre[k < np ? k : np];
    if (k >= np) { // primes above sq: only primes themselves (p^2 > X)
        return res > 0 ? res : 0;
    }
    for (i64 j = k; j < np; j++) {
        i64 p = pr[j];
        if (p * p > v) break;
        i64 pe = p; int e = 1;
        while (pe <= v / p) {               // p^(e+1) <= v
            if (good(p, e)) res += S(v / pe, j + 1);
            if (good(p, e + 1)) res += 1;
            pe *= p; e++;
        }
    }
    return res;
}
static i64 CUT;
static i64 total_par;
static void S_task(i64 v, i64 k);
static i64 S_par(i64 v, i64 k) {            // like S but spawns tasks for big children; returns the part computed inline
    i64 pk = (k < np) ? pr[k] : (i64)sq + 1;
    if (k < np && pk > v) return 0;
    i64 res = G(v) - gpre[k < np ? k : np];
    if (k >= np) return res > 0 ? res : 0;
    for (i64 j = k; j < np; j++) {
        i64 p = pr[j];
        if (p * p > v) break;
        i64 pe = p; int e = 1;
        while (pe <= v / p) {
            i64 c = v / pe;
            if (good(p, e)) {
                if (c > CUT) {
                    #pragma omp task firstprivate(c, j)
                    S_task(c, j + 1);
                } else res += S(c, j + 1);
            }
            if (good(p, e + 1)) res += 1;
            pe *= p; e++;
        }
    }
    return res;
}
static void S_task(i64 v, i64 k) {
    i64 r = S_par(v, k);
    #pragma omp atomic
    total_par += r;
}
static i64 count_loeschian(i64 Xin, int threads) {  // number of m with 1 <= m <= X, m Loeschian
    X = Xin; sq = isq(X); Lmax = X / (sq + 1);
    // primes up to sq
    char *comp = calloc(sq + 2, 1);
    for (i64 i = 2; i * i <= sq; i++) if (!comp[i]) for (i64 j = i * i; j <= sq; j += i) comp[j] = 1;
    np = 0; for (i64 i = 2; i <= sq; i++) if (!comp[i]) np++;
    pr = malloc(sizeof(uint32_t) * (np + 1)); gpre = malloc(sizeof(i64) * (np + 2));
    { i64 t = 0; for (i64 i = 2; i <= sq; i++) if (!comp[i]) pr[t++] = (uint32_t)i; }
    free(comp);
    gpre[0] = 0; for (i64 k = 0; k < np; k++) gpre[k + 1] = gpre[k] + (pr[k] % 3 != 2);
    s1 = malloc(sizeof(i64) * (sq + 2)); s2 = malloc(sizeof(i64) * (sq + 2));
    l1 = malloc(sizeof(i64) * (Lmax + 2)); l2 = malloc(sizeof(i64) * (Lmax + 2));
    for (i64 v = 0; v <= sq; v++) { s1[v] = v >= 1 ? (v + 2) / 3 - 1 : 0; s2[v] = (v + 1) / 3; }
    for (i64 i = 1; i <= Lmax; i++) { i64 v = X / i; l1[i] = (v + 2) / 3 - 1; l2[i] = (v + 1) / 3; }
    double t0 = omp_get_wtime();
    for (i64 k = 0; k < np; k++) {
        i64 p = pr[k];
        if (p == 3) continue;
        if (p * p > X) break;
        i64 c1 = s1[p - 1], c2 = s2[p - 1];
        i64 ilim = X / (p * p); if (ilim > Lmax) ilim = Lmax;
        int same = (p % 3 == 1);
        for (i64 i = 1; i <= ilim; i++) {
            i64 d = i * p, a1, a2;
            if (d <= Lmax) { a1 = l1[d]; a2 = l2[d]; } else { i64 w = qdiv(X, d); a1 = s1[w]; a2 = s2[w]; }
            if (same) { l1[i] -= a1 - c1; l2[i] -= a2 - c2; } else { l1[i] -= a2 - c2; l2[i] -= a1 - c1; }
        }
        i64 qmax = sq / p;
        for (i64 q = qmax; q >= p; q--) {
            i64 a1 = s1[q], a2 = s2[q];
            i64 hi = q * p + p - 1; if (hi > sq) hi = sq;
            i64 d1, d2;
            if (same) { d1 = a1 - c1; d2 = a2 - c2; } else { d1 = a2 - c2; d2 = a1 - c1; }
            for (i64 v = hi; v >= q * p; v--) { s1[v] -= d1; s2[v] -= d2; }
        }
    }
    double t1 = omp_get_wtime();
    fprintf(stderr, "# X=%lld sq=%lld primes=%lld Lucy %.1fs  pi(X)=%lld\n", (long long)X, (long long)sq, (long long)np, t1 - t0,
            (long long)((X <= sq ? s1[X] + s2[X] : l1[1] + l2[1]) + (X >= 3 ? 1 : 0)));
    fprintf(stderr, "# pi1(X)=%lld pi2(X)=%lld\n", (long long)(X <= sq ? s1[X] : l1[1]), (long long)(X <= sq ? s2[X] : l2[1]));
    i64 res;
    if (threads > 1) {
        omp_set_num_threads(threads);
        CUT = X / 4096; if (CUT < 1000) CUT = 1000;
        total_par = 0;
        i64 inl = 0;
        #pragma omp parallel
        {
            #pragma omp single
            { inl = S_par(X, 0); }
        }
        res = inl + total_par;
    } else res = S(X, 0);
    double t2 = omp_get_wtime();
    fprintf(stderr, "# Min_25 %.1fs\n", t2 - t1);
    free(s1); free(s2); free(l1); free(l2); free(pr); free(gpre);
    return 1 + res;      // + 1 for m = 1
}
int main(int argc, char **argv) {
    if (argc < 2) { fprintf(stderr, "usage: loesch n [threads] | loesch -x X [threads]\n"); return 1; }
    if (!strcmp(argv[1], "-x")) {
        i64 Xv = atoll(argv[2]); int th = argc > 3 ? atoi(argv[3]) : 1;
        printf("%lld\n", (long long)count_loeschian(Xv, th)); return 0;
    }
    int n = atoi(argv[1]); int th = argc > 2 ? atoi(argv[2]) : 1;
    i64 Xv = 1; for (int i = 0; i < n; i++) Xv *= 10;
    Xv -= 1;                                    // numbers < 10^n
    i64 c = (Xv >= 1) ? count_loeschian(Xv, th) : 0;
    printf("%d %lld\n", n, (long long)(1 + c));  // + 1 for 0
    return 0;
}
