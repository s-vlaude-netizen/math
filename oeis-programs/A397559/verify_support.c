// Exact verification (128-bit integers, meet in the middle) that a set S of indices is a minimal balanced support for binomial(n, i):
//   (a) S is balanced:  sum_{i in S} e_i C(n,i) = 0 for some e in {-1,+1}^S;
//   (b) no proper subset is balanced: for every j in S, the elements S \ {j} admit no relation sum e_i C(n,i) = 0 with e in {-1,0,1}^(S\{j}), e != 0.
// Usage: ./verify_support n i1 i2 ... ik        (n <= 130 so that all C(n,i), i <= n/2, and all sums of at most 40 of them fit in 128 bits)
// Prints "n=.. S=...: balanced partition A=.. B=.., minimal" or the reason for failure.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef __int128 i128; typedef unsigned __int128 u128;
static int cmp128(const void *a, const void *b) { i128 x = *(const i128 *)a, y = *(const i128 *)b; return (x > y) - (x < y); }
static i128 binom(int n, int k) { i128 r = 1; for (int i = 1; i <= k; i++) { r = r * (n - k + i) / i; } return r; }   // exact: r*(n-k+i) is divisible by i at each step
static void p128(i128 x) { char buf[64]; int p = 63; buf[p] = 0; int neg = x < 0; if (neg) x = -x; if (x == 0) buf[--p] = '0'; while (x > 0) { buf[--p] = '0' + (int)(x % 10); x /= 10; } if (neg) buf[--p] = '-'; printf("%s", buf + p); }
// all signed sums sum e_i v_i, e in {-1,0,1}^m (3^m values), sorted
static i128 *signed_sums(const i128 *v, int m, size_t *cnt) {
    size_t N = 1; for (int i = 0; i < m; i++) N *= 3;
    i128 *a = malloc(sizeof(i128) * N); size_t c = 1; a[0] = 0;
    for (int i = 0; i < m; i++) { for (size_t t = 0; t < c; t++) { a[c + t] = a[t] + v[i]; a[2 * c + t] = a[t] - v[i]; } c *= 3; }
    qsort(a, N, sizeof(i128), cmp128); *cnt = N; return a;
}
// number of nonzero e in {-1,0,1}^m with sum e_i v_i = 0
static unsigned long long relations(const i128 *v, int m) {
    if (m == 0) return 0;
    int h = m / 2; size_t nl, nr;
    i128 *L = signed_sums(v, h, &nl), *R = signed_sums(v + h, m - h, &nr);
    // count pairs with L = R (R's set of sums is symmetric under negation, so -L matches iff L matches)
    unsigned long long pairs = 0; size_t i = 0, j = 0;
    while (i < nl && j < nr) {
        if (L[i] < R[j]) i++; else if (L[i] > R[j]) j++;
        else { i128 x = L[i]; unsigned long long ci = 0, cj = 0; while (i < nl && L[i] == x) { i++; ci++; } while (j < nr && R[j] == x) { j++; cj++; } pairs += ci * cj; }
    }
    free(L); free(R);
    return pairs - 1;                       // minus the trivial relation e = 0
}
int main(int argc, char **argv) {
    int n = atoi(argv[1]), k = argc - 2; int S[64]; i128 v[64];
    if (n > 130) { fprintf(stderr, "n too large for 128 bits\n"); return 2; }
    for (int i = 0; i < k; i++) { S[i] = atoi(argv[2 + i]); v[i] = binom(n, S[i]); }
    // (a) balanced with all signs +-1: meet in the middle over 2^(k/2) sign patterns
    int h = k / 2, r = k - h; size_t nl = (size_t)1 << h, nr = (size_t)1 << r;
    i128 *L = malloc(sizeof(i128) * nl), *R = malloc(sizeof(i128) * nr);
    for (size_t m = 0; m < nl; m++) { i128 s = 0; for (int i = 0; i < h; i++) s += (m >> i & 1) ? v[i] : -v[i]; L[m] = s; }
    for (size_t m = 0; m < nr; m++) { i128 s = 0; for (int i = 0; i < r; i++) s += (m >> i & 1) ? v[h + i] : -v[h + i]; R[m] = s; }
    long long fl = -1, fr = -1;
    // find a partition: sort indices by value via simple O(nl*log) approach: sort copies with index
    typedef struct { i128 s; size_t m; } ent;
    ent *El = malloc(sizeof(ent) * nl), *Er = malloc(sizeof(ent) * nr);
    for (size_t m = 0; m < nl; m++) { El[m].s = L[m]; El[m].m = m; }
    for (size_t m = 0; m < nr; m++) { Er[m].s = -R[m]; Er[m].m = m; }
    int ce(const void *a, const void *b) { i128 x = ((const ent *)a)->s, y = ((const ent *)b)->s; return (x > y) - (x < y); }
    qsort(El, nl, sizeof(ent), ce); qsort(Er, nr, sizeof(ent), ce);
    { size_t i = 0, j = 0; while (i < nl && j < nr) { if (El[i].s < Er[j].s) i++; else if (El[i].s > Er[j].s) j++; else { fl = El[i].m; fr = Er[j].m; break; } } }
    if (fl < 0) { printf("n=%d: NOT BALANCED (no sign pattern with sum 0)\n", n); return 1; }
    // (b) minimality
    for (int j = 0; j < k; j++) {
        i128 rest[64]; int m = 0; for (int i = 0; i < k; i++) if (i != j) rest[m++] = v[i];
        unsigned long long rel = relations(rest, m);
        if (rel) { printf("n=%d: NOT MINIMAL: without index %d there are %llu nonzero relations\n", n, S[j], rel); return 1; }
    }
    printf("n=%d S=", n); for (int i = 0; i < k; i++) printf("%d ", S[i]);
    printf(": balanced, A ="); for (int i = 0; i < k; i++) { int sign = (i < h) ? (fl >> i & 1) : (fr >> (i - h) & 1); if (sign) printf(" %d", S[i]); }
    printf(" ; B ="); for (int i = 0; i < k; i++) { int sign = (i < h) ? (fl >> i & 1) : (fr >> (i - h) & 1); if (!sign) printf(" %d", S[i]); }
    printf(" ; minimal (all %d subsets without one element have no relation)\n", k);
    return 0;
}
