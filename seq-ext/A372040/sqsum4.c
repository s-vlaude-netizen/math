// A372040, version 4: forbidden-set bitset F (as sqsum2) + pairwise compatibility graph on the candidate set + greedy
// colouring bound (Tomita/San Segundo style).  Two free positions u,v are pairwise compatible iff v is not in F | (F >> u).
// A completion by `need` more elements is a clique of size `need` of this graph (necessary condition only; F is updated
// exactly when an element is chosen, so the search itself stays exact).
// Usage: ./sqsum4 n K [R M]   exact existence test of an n-subset of {1..K}; (R,M) = split of the first level.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
typedef uint64_t u64;
#define MAXW 160
#define MAXC 17
typedef struct { u64 w[MAXW]; } bs;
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
static inline void shifted_low(u64 *dst, const bs *g, int u) {      // bit x of dst = bit x+u of g, x < 64*CW
    int ws = u >> 6, b = u & 63;
    for (int i = 0; i < CW; i++) {
        int j = i + ws; u64 t = 0;
        if (j < WW) { t = g->w[j] >> b; if (b && j + 1 < WW) t |= g->w[j + 1] << (64 - b); }
        dst[i] = t;
    }
}
static void dfs(const bs *F, const u64 *cand, int depth) {
    nodes++;
    int need = N - depth;
    int m = 0; int vert[1100]; u64 compv[1100][MAXC];
    for (int i = 0; i < CW; i++) { u64 w = cand[i]; while (w) { int b = __builtin_ctzll(w); w &= w - 1; vert[m++] = i * 64 + b; } }
    if (m < need) return;
    // pairwise compatibility sets
    for (int t = 0; t < m; t++) {
        u64 sh[MAXC]; shifted_low(sh, F, vert[t]);
        for (int i = 0; i < CW; i++) compv[t][i] = cand[i] & ~sh[i];
        compv[t][vert[t] >> 6] &= ~(1ULL << (vert[t] & 63));
    }
    // index of vertex by position
    static __thread int posidx_dummy; (void)posidx_dummy;
    int idxof[1100 > 0 ? 1100 : 1]; // position -> t   (positions <= K)
    for (int t = 0; t < m; t++) idxof[vert[t]] = t;
    // greedy colouring: classes of pairwise incompatible vertices
    int order[1100], colour[1100], no = 0;
    u64 Q[MAXC]; for (int i = 0; i < CW; i++) Q[i] = cand[i];
    int kcol = 0;
    int qleft = m;
    while (qleft > 0) {
        kcol++;
        u64 R[MAXC]; for (int i = 0; i < CW; i++) R[i] = Q[i];
        for (;;) {
            int i = 0; while (i < CW && !R[i]) i++;
            if (i == CW) break;
            int b = __builtin_ctzll(R[i]); int v = i * 64 + b; int t = idxof[v];
            Q[i] &= ~(1ULL << b); R[i] &= ~(1ULL << b); qleft--;
            for (int j = 0; j < CW; j++) R[j] &= ~compv[t][j];
            order[no] = t; colour[no] = kcol; no++;
        }
    }
    if (kcol < need) return;
    // branch in reverse colouring order
    u64 rest[MAXC]; for (int i = 0; i < CW; i++) rest[i] = cand[i];
    int firstlevel_idx = 0;
    for (int o = no - 1; o >= 0; o--) {
        if (colour[o] < need) break;
        int t = order[o]; int y = vert[t];
        rest[y >> 6] &= ~(1ULL << (y & 63));
        if (depth == 0) { if ((firstlevel_idx++ % split_m) != split_r) continue; }
        chosen[depth] = y;
        if (need == 1) { found = 1; return; }
        u64 c2[MAXC]; int cnt = 0;
        for (int j = 0; j < CW; j++) { c2[j] = rest[j] & compv[t][j]; cnt += __builtin_popcountll(c2[j]); }
        if (cnt < need - 1) continue;
        bs G; shr_or(&G, F, y, K * need - K);
        dfs(&G, c2, depth + 1);
        if (found) return;
    }
}
int main(int argc, char **argv) {
    N = atoi(argv[1]); K = atoi(argv[2]);
    if (argc > 4) { split_r = atoi(argv[3]); split_m = atoi(argv[4]); }
    int B0 = K * (1 + N);
    WW = (B0 >> 6) + 2; CW = (K >> 6) + 1;
    if (WW > MAXW || CW > MAXC || K >= 1100) { fprintf(stderr, "K too large\n"); return 1; }
    bs F; memset(&F, 0, sizeof F);
    for (long long s = 1; s * s <= B0; s++) F.w[(s * s) >> 6] |= 1ULL << ((s * s) & 63);
    u64 cand[MAXC]; memset(cand, 0, sizeof cand);
    for (int x = 1; x <= K; x++) if (!((F.w[x >> 6] >> (x & 63)) & 1)) cand[x >> 6] |= 1ULL << (x & 63);
    dfs(&F, cand, 0);
    printf("n=%d K=%d v4 %s nodes=%lld", N, K, found ? "EXISTS" : "none", nodes);
    if (found) { printf(" witness:"); for (int i = 0; i < N; i++) printf(" %d", chosen[i]); }
    printf("\n");
    return 0;
}
