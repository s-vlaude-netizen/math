// A401472 (Erdos problem 795): helper for a CEGAR search.  A set D of integers >= 2 is "dissociated" if all 2^|D| subset products are distinct.
// Usage: ./circ SEED RESTARTS e1 ... ek
//   prints "OK" if {e1..ek} is dissociated, otherwise up to RESTARTS minimal dependent subsets (circuits), one per line: "C a b c ..."
//   (a circuit = dependent set all of whose proper subsets are dissociated; found by finding two equal subset products, cancelling the common
//   part and then greedily deleting elements in a random order).  Collisions are detected with two 61-bit modular hashes of the products and
//   then verified exactly (exponent vectors), so a printed circuit is a true multiplicative relation prod(B) = prod(C), B, C disjoint.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
typedef uint64_t u64; typedef unsigned __int128 u128;
static const u64 P1 = (1ULL << 61) - 1, P2 = 2305843009213693921ULL;   // P2 = 2^61 - 31 (prime)
static inline u64 mulmod(u64 a, u64 b, u64 p) { return (u64)(((u128)a * b) % p); }
typedef struct { u64 h1, h2; unsigned m; } ent;
static int cmpent(const void *a, const void *b) { const ent *x = a, *y = b; if (x->h1 != y->h1) return x->h1 < y->h1 ? -1 : 1; if (x->h2 != y->h2) return x->h2 < y->h2 ? -1 : 1; return 0; }
static int NP = 0, pr[64];
static void expvec(int x, int *e) { for (int i = 0; i < NP; i++) { e[i] = 0; while (x % pr[i] == 0) { x /= pr[i]; e[i]++; } } }
static int exact_equal(const int *d, int k, unsigned m1, unsigned m2) {      // prod over m1 == prod over m2 ?
    int e1[64] = {0}, e2[64] = {0}, t[64];
    for (int i = 0; i < k; i++) { expvec(d[i], t); for (int j = 0; j < NP; j++) { if (m1 >> i & 1) e1[j] += t[j]; if (m2 >> i & 1) e2[j] += t[j]; } }
    return memcmp(e1, e2, sizeof(int) * NP) == 0;
}
// returns 1 and sets (m1,m2) if the set d[0..k-1] has two different subsets with equal products
static ent *buf = NULL; static size_t bufcap = 0;
static int find_collision(const int *d, int k, unsigned *m1, unsigned *m2) {
    size_t N = (size_t)1 << k;
    if (bufcap < N) { buf = realloc(buf, N * sizeof(ent)); bufcap = N; }
    buf[0].h1 = 1; buf[0].h2 = 1; buf[0].m = 0;
    for (int i = 0; i < k; i++) { size_t base = (size_t)1 << i; for (size_t m = 0; m < base; m++) { buf[base + m].h1 = mulmod(buf[m].h1, d[i], P1); buf[base + m].h2 = mulmod(buf[m].h2, d[i], P2); buf[base + m].m = (unsigned)(base + m); } }
    qsort(buf, N, sizeof(ent), cmpent);
    for (size_t i = 1; i < N; i++) if (buf[i].h1 == buf[i - 1].h1 && buf[i].h2 == buf[i - 1].h2) {
        if (exact_equal(d, k, buf[i].m, buf[i - 1].m)) { *m1 = buf[i - 1].m; *m2 = buf[i].m; return 1; }
    }
    return 0;
}
static unsigned *cpair = NULL; static size_t ncp = 0;
// after find_collision has sorted buf: collect verified collision pairs (adjacent equal keys) up to cap; returns count
static size_t collect_collisions(const int *d, int k, size_t N, size_t cap) {
    if (!cpair) cpair = malloc(sizeof(unsigned) * 2 * 200000);
    ncp = 0;
    for (size_t i = 1; i < N && ncp < cap; i++) if (buf[i].h1 == buf[i - 1].h1 && buf[i].h2 == buf[i - 1].h2) {
        if (exact_equal(d, k, buf[i].m, buf[i - 1].m)) { cpair[2 * ncp] = buf[i - 1].m; cpair[2 * ncp + 1] = buf[i].m; ncp++; }
    }
    return ncp;
}
static u64 rs;
static u64 rnd(void) { rs ^= rs << 13; rs ^= rs >> 7; rs ^= rs << 17; return rs; }
int main(int argc, char **argv) {
    rs = strtoull(argv[1], 0, 10) * 0x9E3779B97F4A7C15ULL + 88172645463325252ULL; int restarts = atoi(argv[2]);
    int k = argc - 3, a[40];
    if (k > 30) { fprintf(stderr, "too many elements\n"); return 1; }
    int mx = 0; for (int i = 0; i < k; i++) { a[i] = atoi(argv[3 + i]); if (a[i] > mx) mx = a[i]; }
    for (int p = 2; p <= mx; p++) { int ok = 1; for (int q = 2; q * q <= p; q++) if (p % q == 0) { ok = 0; break; } if (ok) pr[NP++] = p; }
    unsigned m1, m2;
    if (!find_collision(a, k, &m1, &m2)) { printf("OK\n"); return 0; }
    // all (up to a cap) verified collisions of the full set, then random picks, each reduced to a circuit by greedy deletion
    size_t ncol = collect_collisions(a, k, (size_t)1 << k, 20000);
    unsigned *pairs = malloc(sizeof(unsigned) * 2 * ncol); memcpy(pairs, cpair, sizeof(unsigned) * 2 * ncol);
    static unsigned long long printed[4096]; int nprinted = 0;
    for (int r = 0; r < restarts; r++) {
        size_t pi = (r == 0) ? 0 : rnd() % ncol;
        m1 = pairs[2 * pi]; m2 = pairs[2 * pi + 1];
        unsigned B = m1 & ~m2, C = m2 & ~m1, D = B | C;
        int d[40], dk = 0; for (int i = 0; i < k; i++) if (D >> i & 1) d[dk++] = a[i];
        int ord[40]; for (int i = 0; i < dk; i++) ord[i] = i;
        for (int i = dk - 1; i > 0; i--) { int j = rnd() % (i + 1); int t = ord[i]; ord[i] = ord[j]; ord[j] = t; }
        int alive[40]; for (int i = 0; i < dk; i++) alive[i] = 1;
        for (int ii = 0; ii < dk; ii++) {
            int e = ord[ii]; int t[40], tk = 0; for (int i = 0; i < dk; i++) if (alive[i] && i != e) t[tk++] = d[i];
            unsigned x, y; if (find_collision(t, tk, &x, &y)) alive[e] = 0;
        }
        int c[40], ck = 0; for (int i = 0; i < dk; i++) if (alive[i]) c[ck++] = d[i];
        for (int i = 0; i < ck; i++) for (int j = i + 1; j < ck; j++) if (c[j] < c[i]) { int t = c[i]; c[i] = c[j]; c[j] = t; }
        // dedupe by a 64-bit fingerprint of the sorted element list
        unsigned long long fp = 1469598103934665603ULL; for (int i = 0; i < ck; i++) { fp ^= (unsigned long long)c[i]; fp *= 1099511628211ULL; }
        int dup = 0; for (int i = 0; i < nprinted; i++) if (printed[i] == fp) dup = 1;
        if (dup) continue;
        if (nprinted < 4096) printed[nprinted++] = fp;
        printf("C"); for (int i = 0; i < ck; i++) printf(" %d", c[i]); printf("\n");
    }
    return 0;
}
