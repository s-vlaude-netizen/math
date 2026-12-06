// A397559: number of inclusion-minimal balanced supports among b_i = binomial(n,i), i = 0..m, m = floor((n-1)/2); 256-bit arithmetic, OpenMP.
// Same algorithm as primrel.c (see there): DFS from the top index down with d = sum_A - sum_B, first chosen index in A, prune |d| > r[k],
// record the support when d = 0 and do not extend.  n <= 250 (values < 2^249).
// Usage: ./primrel256 n [threads] [-v]
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <omp.h>
typedef unsigned __int128 u128; typedef unsigned long long u64;
typedef struct { u128 lo, hi; } i256;                         // two's complement
static inline i256 mk(u128 lo, u128 hi) { i256 r = { lo, hi }; return r; }
static inline i256 add(i256 a, i256 b) { i256 r; r.lo = a.lo + b.lo; r.hi = a.hi + b.hi + (r.lo < a.lo); return r; }
static inline i256 sub(i256 a, i256 b) { i256 r; r.lo = a.lo - b.lo; r.hi = a.hi - b.hi - (a.lo < b.lo); return r; }
static inline int isneg(i256 a) { return (int)(a.hi >> 127); }
static inline i256 neg(i256 a) { return sub(mk(0, 0), a); }
static inline int iszero(i256 a) { return a.lo == 0 && a.hi == 0; }
static inline int gt_abs(i256 d, i256 r) {                    // |d| > r  (r >= 0)
    if (isneg(d)) d = neg(d);
    return d.hi > r.hi || (d.hi == r.hi && d.lo > r.lo);
}
static int n, m; static i256 b[128], r[128];
typedef struct { u128 mask; } sup;
typedef struct { sup *v; size_t n, cap; } svec;
static void svpush(svec *s, u128 mask) { if (s->n == s->cap) { s->cap = s->cap ? 2 * s->cap : 16; s->v = realloc(s->v, s->cap * sizeof(sup)); } s->v[s->n++].mask = mask; }
static void rec(int k, i256 d, u128 mask, int started, svec *out, u64 *nodes) {
    (*nodes)++;
    if (started && iszero(d)) { svpush(out, mask); return; }
    if (k < 0) return;
    if (gt_abs(d, r[k])) return;
    rec(k - 1, d, mask, started, out, nodes);
    u128 bit = (u128)1 << k;
    if (!started) rec(k - 1, b[k], mask | bit, 1, out, nodes);
    else { rec(k - 1, add(d, b[k]), mask | bit, 1, out, nodes); rec(k - 1, sub(d, b[k]), mask | bit, 1, out, nodes); }
}
typedef struct { int k; i256 d; u128 mask; int started; } state;
static state *pl; static size_t npl = 0, pcap = 0;
static void gen(int k, i256 d, u128 mask, int started, int depth) {
    if (started && iszero(d)) { if (npl == pcap) { pcap = pcap ? 2 * pcap : 1024; pl = realloc(pl, pcap * sizeof(state)); } pl[npl++] = (state){ k, d, mask, started }; return; }
    if (k < 0 || gt_abs(d, r[k])) return;
    if (depth == 0) { if (npl == pcap) { pcap = pcap ? 2 * pcap : 1024; pl = realloc(pl, pcap * sizeof(state)); } pl[npl++] = (state){ k, d, mask, started }; return; }
    gen(k - 1, d, mask, started, depth - 1);
    u128 bit = (u128)1 << k;
    if (!started) gen(k - 1, b[k], mask | bit, 1, depth - 1);
    else { gen(k - 1, add(d, b[k]), mask | bit, 1, depth - 1); gen(k - 1, sub(d, b[k]), mask | bit, 1, depth - 1); }
}
static void pr(i256 x) { char s[100]; int l = 0; if (iszero(x)) { printf("0"); return; } if (isneg(x)) { putchar('-'); x = neg(x); } while (!iszero(x)) { // divide by 10
        u128 rem = x.hi % 10; x.hi /= 10; u128 lo = x.lo; // 256-bit by 10: process hi then lo with remainder
        u64 l0 = (u64)lo, l1 = (u64)(lo >> 64); u128 t = (rem << 64) | l1; u64 q1 = (u64)(t / 10); rem = t % 10; t = (rem << 64) | l0; u64 q0 = (u64)(t / 10); rem = t % 10;
        x.lo = ((u128)q1 << 64) | q0; s[l++] = '0' + (int)rem; }
    while (l) putchar(s[--l]); }
int main(int argc, char **argv) {
    n = atoi(argv[1]); int nth = argc > 2 ? atoi(argv[2]) : 2; int verbose = argc > 3;
    omp_set_num_threads(nth);
    m = (n - 1) / 2; if (n < 1 || m > 120) { fprintf(stderr, "n out of range\n"); return 1; }
    // b_i = C(n,i) exactly: b_{i+1} = b_i (n-i)/(i+1) in 256-bit: use binomial via Pascal rows in two u128 limbs (schoolbook)
    // simple approach: compute C(n,i) with u128 pairs by repeated Pascal addition on a row array (n <= 250: n^2/2 additions)
    static i256 row[260]; memset(row, 0, sizeof row); row[0] = mk(1, 0);
    for (int t = 1; t <= n; t++) for (int j = t; j >= 1; j--) row[j] = add(row[j], row[j - 1]);
    for (int i = 0; i <= m; i++) b[i] = row[i];
    r[0] = b[0]; for (int i = 1; i <= m; i++) r[i] = add(r[i - 1], b[i]);
    gen(m, mk(0, 0), 0, 0, 7);
    svec all = { 0, 0, 0 }; u64 nodes = 0;
    #pragma omp parallel
    {
        svec loc = { 0, 0, 0 }; u64 ln = 0;
        #pragma omp for schedule(dynamic, 1)
        for (long t = 0; t < (long)npl; t++) {
            state s = pl[t];
            if (s.started && iszero(s.d)) { svpush(&loc, s.mask); continue; }
            rec(s.k, s.d, s.mask, s.started, &loc, &ln);
        }
        #pragma omp critical
        { for (size_t i = 0; i < loc.n; i++) svpush(&all, loc.v[i].mask); nodes += ln; }
        free(loc.v);
    }
    if (verbose) for (size_t i = 0; i < all.n; i++) {                      // all found supports (balanced, no balanced top-down prefix)
        u128 a = all.v[i].mask; int sz = 0; int dup = 0;
        for (size_t j = 0; j < i; j++) if (all.v[j].mask == a) dup = 1;
        if (dup) continue;
        printf("  FOUND:"); for (int k = 0; k <= m; k++) if ((a >> k) & 1) { printf(" %d", k); sz++; }
        printf("   (size %d, f = %d)\n", sz, m + 1 - sz);
    }
    int cnt = 0;
    for (size_t i = 0; i < all.n; i++) {
        u128 a = all.v[i].mask; int minimal = 1, dup = 0;
        for (size_t j = 0; j < all.n; j++) { u128 c = all.v[j].mask; if (c != a && (c & ~a) == 0) { minimal = 0; break; } }
        for (size_t j = 0; j < i; j++) if (all.v[j].mask == a) dup = 1;
        if (!minimal || dup) continue;
        cnt++;
        if (verbose) {
            int sz = 0; printf("  support:"); for (int k = 0; k <= m; k++) if ((a >> k) & 1) { printf(" %d", k); sz++; }
            printf("   (size %d, f = %d)\n", sz, m + 1 - sz);
        }
    }
    printf("n=%d count=%d (balanced supports found %zu, nodes %llu)\n", n, cnt, all.n, (unsigned long long)nodes);
    return 0;
}
