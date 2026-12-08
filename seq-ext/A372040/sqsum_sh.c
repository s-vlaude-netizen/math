// sqsum_sh.c = sqsum.c (canonical branch, oeis-programs/A372040) plus a first-level shard filter (3 added lines, marked 'added').
// A372040: smallest k such that {1..k} has an n-element subset with no nonempty sub-subset summing to a perfect square.
// DFS over subsets with candidate filtering; exact. Usage: ./sqsum n K  -> prints whether an n-subset of {1..K} exists (and one witness), node count.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
typedef uint64_t u64;
#define MAXW 128            // up to 8192 bits
static int W, K, N;
static u64 SQ[MAXW];
static long long nodes = 0;
static int chosen[64];
static int found = 0;
static int split_r = 0, split_m = 1; static long idx0 = 0;     // shard filter (added): only first-level choices with index % M == R

static inline int fits(const u64 *S, int x, u64 *T) {
    // T = S | (S << x) | {x}; return 1 if (T & SQ) == 0
    int ws = x >> 6, bs = x & 63;
    for (int i = 0; i < W; i++) {
        u64 v = S[i];
        int j = i - ws;
        if (j >= 0) {
            v |= S[j] << bs;
            if (bs && j >= 1) v |= S[j - 1] >> (64 - bs);
        }
        T[i] = v;
    }
    T[ws] |= (u64)1 << bs;
    for (int i = 0; i < W; i++) if (T[i] & SQ[i]) return 0;
    return 1;
}

static void dfs(const u64 *S, const int *cand, int nc, int depth) {
    nodes++;
    if (depth == N) { found = 1; return; }
    if (depth + nc < N) return;
    u64 T[MAXW];
    int *nc2 = malloc(sizeof(int) * (nc + 1));
    for (int i = 0; i < nc && !found; i++) {
        if (depth + (nc - i) < N) break;
        int x = cand[i];
        if (!fits(S, x, T)) continue;
        if (depth == 0) { if ((idx0++ % split_m) != split_r) continue; }   // added: shard filter
        chosen[depth] = x;
        // new candidates: those after i that still fit with T
        int m = 0;
        u64 U[MAXW];
        for (int j = i + 1; j < nc; j++) if (fits(T, cand[j], U)) nc2[m++] = cand[j];
        dfs(T, nc2, m, depth + 1);
    }
    free(nc2);
}

int main(int argc, char **argv) {
    N = atoi(argv[1]); K = atoi(argv[2]);
    int maxsum = 0; // upper bound on the total sum of any N-subset of 1..K
    for (int i = 0; i < N; i++) maxsum += K - i;
    W = (maxsum + 64) / 64 + 1;
    if (W > MAXW) { fprintf(stderr, "W too big\n"); return 1; }
    memset(SQ, 0, sizeof SQ);
    for (long long s = 1; s * s <= (long long)W * 64 - 1; s++) SQ[(s * s) >> 6] |= (u64)1 << ((s * s) & 63);
    int *cand = malloc(sizeof(int) * K);
    int nc = 0;
    u64 S[MAXW]; memset(S, 0, sizeof S);
    u64 T[MAXW];
    // order of candidates: descending (large elements first) if argv[3] == "d"
    int desc = (argc > 3 && argv[3][0] == 'd');
    if (argc > 5) { split_r = atoi(argv[4]); split_m = atoi(argv[5]); }      // added: ./sqsum_sh n K a|d R M
    for (int i = 0; i < K; i++) { int x = desc ? K - i : i + 1; if (fits(S, x, T)) cand[nc++] = x; }
    dfs(S, cand, nc, 0);
    printf("n=%d K=%d %s nodes=%lld", N, K, found ? "EXISTS" : "none", nodes);
    if (found) { printf(" witness:"); for (int i = 0; i < N; i++) printf(" %d", chosen[i]); }
    printf("\n");
    return 0;
}
