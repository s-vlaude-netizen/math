/* Gyarfas Tree Packing Conjecture (Erdos problem 743), finite verification.
   For every collection of trees T_2,...,T_n (T_k a tree on k vertices, all unlabelled isomorphism types) find an edge-disjoint packing into K_n.
   (sum of edges = n(n-1)/2, so a packing is a decomposition of K_n.)
   usage: ./tpc n [part nparts] [sample_file nsample]
   Every packing found is re-verified by an independent routine (edges of K_n covered exactly once, every image a tree of the right shape). */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <time.h>
#include "trees.h"

static int n;
static uint16_t adj[16];
static int choice[16];
static uint64_t nodes, node_limit;
static int abort_flag, rnd_mode;
static uint64_t rng = 88172645463325252ULL;
static inline uint64_t xr(void){ rng ^= rng << 13; rng ^= rng >> 7; rng ^= rng << 17; return rng; }
static signed char sibprev[MAXK + 1][551][MAXK];
static int mp[16][MAXK];

static int pack(int k);

static int embed(int k, int i, uint16_t used){
    if (i == k) return pack(k - 1);
    if (++nodes > node_limit){ abort_flag = 1; return 0; }
    const signed char *par = TREES[k][choice[k]];
    int p = par[i], pv = mp[k][p];
    uint16_t cand = adj[pv] & ~used;
    int sp = sibprev[k][choice[k]][i];
    if (sp >= 0) cand &= (uint16_t)~((2u << mp[k][sp]) - 1u);
    int lst[16], m = 0;
    while (cand){ int w = __builtin_ctz(cand); cand &= cand - 1; lst[m++] = w; }
    if (rnd_mode){ for (int a = m - 1; a > 0; a--){ int b = xr() % (a + 1); int t = lst[a]; lst[a] = lst[b]; lst[b] = t; } }
    for (int a = 0; a < m; a++){
        int w = lst[a];
        mp[k][i] = w;
        adj[pv] &= ~(1u << w); adj[w] &= ~(1u << pv);
        if (embed(k, i + 1, used | (1u << w))) return 1;
        adj[pv] |= (1u << w); adj[w] |= (1u << pv);
        if (abort_flag) return 0;
    }
    return 0;
}

static int pack(int k){
    if (k < 2) return 1;
    if (k == n){                      /* T_n is spanning: all embeddings equivalent, use the identity */
        for (int i = 0; i < n; i++) mp[k][i] = i;
        const signed char *par = TREES[k][choice[k]];
        for (int i = 1; i < n; i++){ int a = i, b = par[i]; adj[a] &= ~(1u << b); adj[b] &= ~(1u << a); }
        if (pack(k - 1)) return 1;
        for (int i = 1; i < n; i++){ int a = i, b = par[i]; adj[a] |= (1u << b); adj[b] |= (1u << a); }
        return 0;
    }
    int lst[16], m = n;
    for (int v = 0; v < n; v++) lst[v] = v;
    if (rnd_mode){ for (int a = m - 1; a > 0; a--){ int b = xr() % (a + 1); int t = lst[a]; lst[a] = lst[b]; lst[b] = t; } }
    for (int a = 0; a < m; a++){
        mp[k][0] = lst[a];
        if (embed(k, 1, 1u << lst[a])) return 1;
        if (abort_flag) return 0;
    }
    return 0;
}

/* independent verification of the packing stored in mp: every edge of K_n exactly once */
static int verify(void){
    static int cover[16][16];
    memset(cover, 0, sizeof cover);
    int total = 0;
    for (int k = 2; k <= n; k++){
        const signed char *par = TREES[k][choice[k]];
        int seen = 0;
        for (int i = 0; i < k; i++){
            if (mp[k][i] < 0 || mp[k][i] >= n) return 0;
            if (seen & (1 << mp[k][i])) return 0;       /* injective */
            seen |= 1 << mp[k][i];
        }
        for (int i = 1; i < k; i++){
            if (par[i] < 0 || par[i] >= i) return 0;
            int a = mp[k][i], b = mp[k][par[i]];
            if (a == b) return 0;
            if (a > b){ int t = a; a = b; b = t; }
            cover[a][b]++; total++;
        }
    }
    if (total != n * (n - 1) / 2) return 0;
    for (int a = 0; a < n; a++) for (int b = a + 1; b < n; b++) if (cover[a][b] != 1) return 0;
    return 1;
}

static void init_sib(void){
    for (int k = 2; k <= MAXK; k++) for (int t = 0; t < NTREES[k]; t++){
        const signed char *par = TREES[k][t];
        int deg[MAXK] = {0};
        for (int i = 1; i < k; i++) deg[par[i]]++;
        for (int i = 0; i < MAXK; i++) sibprev[k][t][i] = -1;
        for (int i = 1; i < k; i++){
            if (deg[i] != 0) continue;              /* only leaves */
            for (int j = i - 1; j >= 1; j--) if (par[j] == par[i] && deg[j] == 0){ sibprev[k][t][i] = j; break; }
        }
    }
}

int main(int argc, char **argv){
    n = atoi(argv[1]);
    int part = argc > 3 ? atoi(argv[2]) : 0, nparts = argc > 3 ? atoi(argv[3]) : 1;
    const char *dumpfile = argc > 5 ? argv[4] : NULL; uint64_t stride = argc > 5 ? strtoull(argv[5], NULL, 10) : 0;
    init_sib();
    uint64_t total = 1;
    for (int k = 2; k <= n; k++) total *= NTREES[k];
    printf("n=%d: %llu collections of trees (T_2..T_n), part %d/%d\n", n, (unsigned long long)total, part, nparts); fflush(stdout);
    uint64_t lo = total / nparts * part, hi = (part == nparts - 1) ? total : total / nparts * (part + 1);
    FILE *sf = (dumpfile && stride) ? fopen(dumpfile, "wb") : NULL;
    uint64_t done = 0, fallback = 0, fail = 0, maxnodes = 0, sumnodes = 0;
    time_t t0 = time(NULL);
    for (uint64_t idx = lo; idx < hi; idx++){
        uint64_t x = idx;
        for (int k = 2; k <= n; k++){ choice[k] = x % NTREES[k]; x /= NTREES[k]; }
        int ok = 0; uint64_t used_nodes = 0;
        for (int attempt = 0; attempt < 6 && !ok; attempt++){
            for (int v = 0; v < n; v++) adj[v] = (uint16_t)(((1u << n) - 1) & ~(1u << v));
            abort_flag = 0; nodes = 0;
            rnd_mode = attempt > 0;
            node_limit = attempt == 5 ? ~0ULL : (uint64_t)3000 << (2 * attempt);
            ok = pack(n);
            used_nodes += nodes;
            if (!ok && !abort_flag) break;          /* exhaustive search finished without packing */
            if (attempt > 0 && ok) fallback++;
        }
        if (ok && !verify()){ printf("VERIFY FAILED at idx %llu\n", (unsigned long long)idx); ok = 0; }
        if (!ok){
            fail++;
            printf("NO PACKING FOUND idx %llu choices:", (unsigned long long)idx);
            for (int k = 2; k <= n; k++) printf(" %d", choice[k]);
            printf("\n"); fflush(stdout);
        } else if (sf && (stride == 1 || ((idx * 0x9E3779B97F4A7C15ULL) >> 20) % stride == 0)){
            /* binary record: idx (8 bytes), then mp[k][0..k-1] for k = 2..n (one byte each) */
            unsigned char rec[8 + 128]; int len = 0;
            for (int b = 0; b < 8; b++) rec[len++] = (unsigned char)(idx >> (8 * b));
            for (int k = 2; k <= n; k++) for (int i = 0; i < k; i++) rec[len++] = (unsigned char)mp[k][i];
            fwrite(rec, 1, len, sf);
        }
        done++; sumnodes += used_nodes; if (used_nodes > maxnodes) maxnodes = used_nodes;
        if (done % 2000000 == 0){ printf("  %llu / %llu done, %.0f s, fallbacks %llu, fails %llu, max nodes %llu, avg nodes %.1f\n", (unsigned long long)done, (unsigned long long)(hi - lo), difftime(time(NULL), t0), (unsigned long long)fallback, (unsigned long long)fail, (unsigned long long)maxnodes, (double)sumnodes / done); fflush(stdout); }
    }
    printf("RESULT n=%d part %d/%d: %llu collections, %llu without packing, %llu needed fallback attempts, max nodes %llu, avg nodes %.1f, %.0f s\n", n, part, nparts, (unsigned long long)done, (unsigned long long)fail, (unsigned long long)fallback, (unsigned long long)maxnodes, (double)sumnodes / (done ? done : 1), difftime(time(NULL), t0));
    if (sf) fclose(sf);
    return fail != 0;
}
