// A372040, version 3: sqsum2 plus candidate-set propagation and a k-core bound on the pairwise compatibility graph.
// State: F (forbidden next elements, as in sqsum2) and cand (positions that are still free for the whole subtree).
// Two free positions u,v are pairwise compatible iff v is not in F | (F >> u) (symmetric).  Any completion by `need` more
// elements is a clique of size `need` in this graph, so every member needs >= need-1 neighbours inside cand (k-core pruning).
// Usage: ./sqsum3 n K [R M]    exact existence test (descending choice order); (R,M): first-level split
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
typedef uint64_t u64;
#define MAXW 160
#define MAXC 17            // words for cand (K <= 1087)
typedef struct { u64 w[MAXW]; } bs;
typedef struct { u64 w[MAXC]; } cs;
static int K, N, WW, CW;
static long long nodes = 0;
static int chosen[64];
static int found = 0;
static int split_r = 0, split_m = 1;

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
// bits of (G >> u) restricted to words 0..CW-1 : bit x set iff G has bit x+u
static inline void shifted_low(u64 *dst, const bs *g, int u) {
    int ws = u >> 6, b = u & 63;
    for (int i = 0; i < CW; i++) {
        int j = i + ws;
        u64 t = 0;
        if (j < WW) { t = g->w[j] >> b; if (b && j + 1 < WW) t |= g->w[j + 1] << (64 - b); }
        dst[i] = t;
    }
}
static inline int popc(const u64 *a) { int c = 0; for (int i = 0; i < CW; i++) c += __builtin_popcountll(a[i]); return c; }

// k-core reduction of cand under pairwise compatibility given G; returns remaining size
static int core_reduce(const bs *G, cs *cand, int need) {
    int idx[1100], m = 0;
    for (int i = 0; i < CW; i++) { u64 w = cand->w[i]; while (w) { int b = __builtin_ctzll(w); w &= w - 1; idx[m++] = i * 64 + b; } }
    if (m < need) return m;
    if (need <= 1) return m;
    static __thread u64 comp[1100][MAXC];
    for (int t = 0; t < m; t++) {
        u64 sh[MAXC]; shifted_low(sh, G, idx[t]);
        for (int i = 0; i < CW; i++) comp[t][i] = cand->w[i] & ~sh[i];
        comp[t][idx[t] >> 6] &= ~(1ULL << (idx[t] & 63));
    }
    int changed = 1, size = m;
    while (changed && size >= need) {
        changed = 0;
        for (int t = 0; t < m; t++) {
            int u = idx[t];
            if (!((cand->w[u >> 6] >> (u & 63)) & 1)) continue;
            int deg = 0;
            for (int i = 0; i < CW; i++) deg += __builtin_popcountll(comp[t][i] & cand->w[i]);
            if (deg < need - 1) { cand->w[u >> 6] &= ~(1ULL << (u & 63)); size--; changed = 1; }
        }
    }
    return size;
}

static void dfs(const bs *F, const cs *cand0, int depth) {
    nodes++;
    int need = N - depth;
    // iterate candidates in descending order; after choosing y keep only candidates below y
    cs cand = *cand0;
    for (int i = CW - 1; i >= 0 && !found; i--) {
        while (cand.w[i] && !found) {
            int b = 63 - __builtin_clzll(cand.w[i]);
            int y = i * 64 + b;
            cand.w[i] &= ~(1ULL << b);                     // y removed from cand; remaining cand = candidates below y
            if (depth == 0) { static int idx = 0; if ((idx++ % split_m) != split_r) continue; }
            chosen[depth] = y;
            if (need == 1) { found = 1; return; }
            // quick size bound: need-1 more elements below y
            int rem = popc(cand.w);
            if (rem < need - 1) return;                    // fewer candidates below y than needed: also for all smaller y
            bs G; shr_or(&G, F, y, K * need - K);          // bound for need-1 remaining elements: K*(1+need-1-... ) conservative
            cs c2; for (int j = 0; j < CW; j++) c2.w[j] = cand.w[j];
            // remove candidates forbidden by y
            for (int j = 0; j < CW; j++) c2.w[j] &= ~G.w[j];
            if (popc(c2.w) < need - 1) continue;
            int sz = core_reduce(&G, &c2, need - 1);
            if (sz < need - 1) continue;
            dfs(&G, &c2, depth + 1);
        }
    }
}
int main(int argc, char **argv) {
    N = atoi(argv[1]); K = atoi(argv[2]);
    if (argc > 4) { split_r = atoi(argv[3]); split_m = atoi(argv[4]); }
    int B0 = K * (1 + N);
    WW = (B0 >> 6) + 2; CW = (K >> 6) + 1;
    if (WW > MAXW || CW > MAXC) { fprintf(stderr, "K too large\n"); return 1; }
    bs F; memset(&F, 0, sizeof F);
    for (long long s = 1; s * s <= B0; s++) F.w[(s * s) >> 6] |= 1ULL << ((s * s) & 63);
    cs cand; memset(&cand, 0, sizeof cand);
    for (int x = 1; x <= K; x++) if (!((F.w[x >> 6] >> (x & 63)) & 1)) cand.w[x >> 6] |= 1ULL << (x & 63);
    dfs(&F, &cand, 0);
    printf("n=%d K=%d v3 %s nodes=%lld", N, K, found ? "EXISTS" : "none", nodes);
    if (found) { printf(" witness:"); for (int i = 0; i < N; i++) printf(" %d", chosen[i]); }
    printf("\n");
    return 0;
}
