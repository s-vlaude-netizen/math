// A372040, fast version.  Smallest k such that {1..k} has an n-element subset with no nonempty subset summing to a perfect square.
// State F = set of "forbidden next elements" = { q - s : q a positive square, s in S0 (all subset sums incl. 0), q > s }.
// Adding y (y not in F) gives F' = F | (F >> y).  Entries above K*(1+remaining) can never fall into [1,K] again and are dropped.
// Usage: ./sqsum2 n K [asc|desc] [R M]   exact existence test of an n-subset of {1..K}; (R,M) = only first-level choices with index%M==R.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
typedef uint64_t u64;
#define MAXW 160
typedef struct { u64 w[MAXW]; } bs;
static int K, N, desc, WW;
static long long nodes = 0;
static int chosen[64];
static int found = 0;
static int split_r = 0, split_m = 1;

static inline int test(const bs *f, int x) { return (f->w[x >> 6] >> (x & 63)) & 1; }
// out = (f | (f >> y)) truncated to bits <= bound
static inline void shr_or(bs *out, const bs *f, int y, int bound) {
    int ws = y >> 6, b = y & 63;
    int nw = (bound >> 6) + 1; if (nw > WW) nw = WW;
    for (int i = 0; i < nw; i++) {
        u64 v = f->w[i];
        int j = i + ws;
        if (j < WW) {
            u64 t = f->w[j] >> b;
            if (b && j + 1 < WW) t |= f->w[j + 1] << (64 - b);
            v |= t;
        }
        out->w[i] = v;
    }
    int lastbits = bound & 63;
    if (lastbits < 63) out->w[nw - 1] &= (2ULL << lastbits) - 1;
    for (int i = nw; i < WW; i++) out->w[i] = 0;
}
static inline int free_count(const bs *f, int lo, int hi) {
    if (lo > hi) return 0;
    int c = 0;
    for (int i = lo >> 6; i <= (hi >> 6); i++) {
        u64 m = ~f->w[i];
        if (i == (lo >> 6)) m &= ~0ULL << (lo & 63);
        if (i == (hi >> 6)) { int b = hi & 63; if (b < 63) m &= (1ULL << (b + 1)) - 1; }
        c += __builtin_popcountll(m);
    }
    return c;
}
static void dfs_asc(const bs *F, int last, int depth) {
    nodes++;
    if (depth == N) { found = 1; return; }
    int need = N - depth, idx = 0;
    int bound = K * (1 + need - 1);                 // after choosing y, need-1 elements remain
    for (int y = last + 1; y <= K && !found; y++) {
        if (test(F, y)) continue;
        if (K - y + 1 < need) break;
        if (depth == 0) { if ((idx++ % split_m) != split_r) continue; }
        bs G; shr_or(&G, F, y, bound);
        if (need > 1 && free_count(&G, y + 1, K) < need - 1) continue;
        chosen[depth] = y;
        dfs_asc(&G, y, depth + 1);
    }
}
static void dfs_desc(const bs *F, int last, int depth) {
    nodes++;
    if (depth == N) { found = 1; return; }
    int need = N - depth, idx = 0;
    int bound = K * (1 + need - 1);
    for (int y = last - 1; y >= 1 && !found; y--) {
        if (test(F, y)) continue;
        if (y < need) break;
        if (depth == 0) { if ((idx++ % split_m) != split_r) continue; }
        bs G; shr_or(&G, F, y, bound);
        if (need > 1 && free_count(&G, 1, y - 1) < need - 1) continue;
        chosen[depth] = y;
        dfs_desc(&G, y, depth + 1);
    }
}
int main(int argc, char **argv) {
    N = atoi(argv[1]); K = atoi(argv[2]);
    desc = (argc > 3 && argv[3][0] == 'd');
    if (argc > 5) { split_r = atoi(argv[4]); split_m = atoi(argv[5]); }
    int B0 = K * (1 + N);
    WW = (B0 >> 6) + 2;
    if (WW > MAXW) { fprintf(stderr, "K*N too large\n"); return 1; }
    bs F; memset(&F, 0, sizeof F);
    for (long long s = 1; s * s <= B0; s++) F.w[(s * s) >> 6] |= 1ULL << ((s * s) & 63);
    if (desc) dfs_desc(&F, K + 1, 0); else dfs_asc(&F, 0, 0);
    printf("n=%d K=%d %s %s nodes=%lld", N, K, desc ? "desc" : "asc", found ? "EXISTS" : "none", nodes);
    if (found) { printf(" witness:"); for (int i = 0; i < N; i++) printf(" %d", chosen[i]); }
    printf("\n");
    return 0;
}
