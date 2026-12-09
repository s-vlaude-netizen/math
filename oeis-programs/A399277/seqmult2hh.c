// A399277: number of distinct multisets of (p(j+1) - p(j)) mod n over the permutations p of an n-set.
// Equivalent formulation used here: a multiset M of n-1 nonzero residues mod n is *realizable* iff its elements can be ordered d_1, ..., d_{n-1}
// so that the n partial sums 0, d_1, d_1+d_2, ..., d_1+...+d_{n-1} are pairwise distinct mod n (the path 0 = p_0, p_1, ..., p_{n-1} visits every residue once).
// a(n) = number of realizable multisets.  Multiplication of all steps by a unit u of Z_n maps realizable multisets to realizable multisets (it permutes the residues),
// so only one representative (lexicographically smallest count vector) per orbit is tested, weighted by the orbit size.
// Usage: ./seqmult n [threads]     prints n, number of multisets, number of orbits, a(n)
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <omp.h>
typedef uint64_t u64; typedef uint32_t u32;
static int n;
static int units[64], nu;
static u64 *reps; static u64 nreps, repcap; static u64 total_vectors;
static int mvec[64];
static int gcdi(int a, int b) { while (b) { int t = a % b; a = b; b = t; } return a; }
// vector packing: counts m[1..n-1] each < 16 (<= n-1 <= 15 -> 4 bits) -> 60 bits
static inline u64 pack(const int *m) { u64 x = 0; for (int i = 1; i < n; i++) x |= (u64)m[i] << (4 * (i - 1)); return x; }
static int uperm[64][64];
static void leaf(void) {
    total_vectors++;
    int stab = 1;
    for (int k = 1; k < nu; k++) {                      // units[0] = 1
        const int *pm = uperm[k];
        // image m'[u*i] = m[i]  <=>  m'[j] = m[ j * u^{-1} ]; compare m' with m lexicographically (index 1..n-1) using the inverse permutation stored in uperm
        int cmp = 0;
        for (int j = 1; j < n; j++) { int a = mvec[pm[j]], b = mvec[j]; if (a != b) { cmp = a < b ? -1 : 1; break; } }
        if (cmp < 0) return;                           // an image is smaller: not the representative
        if (cmp == 0) stab++;
    }
    if (nreps == repcap) { repcap = repcap ? 2 * repcap : (1 << 20); reps = realloc(reps, repcap * sizeof(u64)); }
    // store packed vector and orbit size (|G|/stab) in the top 4 bits? orbit size up to 16 in n=16 (phi(16)=8), up to 32 for larger n: use a separate encoding: top 4 bits = nu/stab (<= 15 for n <= 16: phi <= 12 for n<=16, e.g. n=13: 12)
    reps[nreps++] = pack(mvec) | ((u64)(nu / stab) << 60);
}
static void gen(int i, int left) {                     // choose m[i], i = 1..n-1, sum = n-1
    if (i == n - 1) { mvec[i] = left; leaf(); return; }
    for (int c = 0; c <= left; c++) { mvec[i] = c; gen(i + 1, left - c); }
}
// --- search ---
typedef struct { int r[64]; u64 *memo; u64 salt; int gcdmask_ok; u64 nodes; } ctx_t;
static u64 zr[64][17], zv[64], zp[64];
static u32 cosetmask[64][64];                          // cosetmask[g][c] = residues v with v = c mod g
#define MEMBITS 22

#ifndef ORDER
#define ORDER 0
#endif
#ifndef PRUNE
#define PRUNE 1
#endif
static u32 FULL;
static inline u32 rotl_n(u32 x, int d) { return ((x << d) | (x >> (n - d))) & FULL; }
static inline u32 rotr_n(u32 x, int d) { return ((x >> d) | (x << (n - d))) & FULL; }
static int dfs(ctx_t *x, int c, u32 V, int rem, u64 H) {
    x->nodes++;
    if (rem == 0) return 1;
    u64 slot = (H * 0x9E3779B97F4A7C15ULL) >> (64 - MEMBITS);
    if (x->memo[slot] == H) return 0;
    u32 U = FULL & ~V;
    int g = n;
    for (int d = 1; d < n; d++) if (x->r[d]) g = gcdi(g, d);
    if (g > 1 && (U & ~cosetmask[g][c % g])) { x->memo[slot] = H; return 0; }
#if PRUNE
    {
        u32 Uc = U | (1u << c), in_cover = 0, out_cover = 0;
        for (int d = 1; d < n; d++) {
            int rd = x->r[d];
            if (!rd) continue;
            u32 a = rotl_n(Uc, d);
            if (__builtin_popcount(a & U) < rd) { x->memo[slot] = H; return 0; }
            in_cover |= a;
            out_cover |= rotr_n(U, d);
        }
        if ((U & ~in_cover) || !((out_cover >> c) & 1) || __builtin_popcount(U & ~out_cover) > 1) { x->memo[slot] = H; return 0; }
    }
#endif
    int ord[32], no = 0;
    for (int d = 1; d < n; d++) if (x->r[d]) {
        int t = c + d; if (t >= n) t -= n;
        if (V >> t & 1) continue;
        ord[no++] = d;
    }
#if ORDER == 1   /* most abundant step first */
    for (int i = 1; i < no; i++) { int v = ord[i], j = i - 1; while (j >= 0 && x->r[ord[j]] < x->r[v]) { ord[j+1] = ord[j]; j--; } ord[j+1] = v; }
#elif ORDER == 2 /* rarest step first */
    for (int i = 1; i < no; i++) { int v = ord[i], j = i - 1; while (j >= 0 && x->r[ord[j]] > x->r[v]) { ord[j+1] = ord[j]; j--; } ord[j+1] = v; }
#elif ORDER == 3 /* Warnsdorff: target with fewest onward options first */
    {
        int key[32];
        for (int i = 0; i < no; i++) {
            int d = ord[i], t = c + d; if (t >= n) t -= n;
            u32 U2 = U & ~(1u << t); int cnt = 0;
            for (int e = 1; e < n; e++) { int re = x->r[e] - (e == d); if (re > 0) { int w = t + e; if (w >= n) w -= n; cnt += (U2 >> w) & 1; } }
            key[i] = cnt;
        }
        for (int i = 1; i < no; i++) { int v = ord[i], kv = key[i], j = i - 1; while (j >= 0 && key[j] > kv) { ord[j+1] = ord[j]; key[j+1] = key[j]; j--; } ord[j+1] = v; key[j+1] = kv; }
    }
#endif
    for (int i = 0; i < no; i++) {
        int d = ord[i];
        int t = c + d; if (t >= n) t -= n;
        int old = x->r[d];
        u64 H2 = H ^ zr[d][old] ^ zr[d][old - 1] ^ zv[t] ^ zp[c] ^ zp[t];
        x->r[d] = old - 1;
        int ok = dfs(x, t, V | (1u << t), rem - 1, H2);
        x->r[d] = old;
        if (ok) return 1;
    }
    x->memo[slot] = H;
    return 0;
}
int main(int argc, char **argv) {
    n = atoi(argv[1]); int th = argc > 2 ? atoi(argv[2]) : 1; omp_set_num_threads(th);
    if (n < 2 || n > 20) return 1;
    nu = 0; for (int u = 1; u < n; u++) if (gcdi(u, n) == 1) units[nu++] = u;
    if (n == 2) { units[0] = 1; nu = 1; }
    for (int k = 0; k < nu; k++) {                      // uperm[k][j] = j * u^{-1} mod n  (so that m'[j] = m[uperm[j]])
        int u = units[k], inv = 1; for (int v = 1; v < n; v++) if ((u * v) % n == 1 % n) inv = v;
        for (int j = 1; j < n; j++) uperm[k][j] = (j * inv) % n;
    }
    for (int g = 1; g <= n; g++) if (n % g == 0) for (int c = 0; c < g; c++) { u32 m = 0; for (int v = 0; v < n; v++) if (v % g == c) m |= 1u << v; cosetmask[g][c] = m; }
    FULL = (n == 32) ? 0xffffffffu : ((1u << n) - 1);
    gen(1, n - 1);
    fprintf(stderr, "# n=%d vectors=%llu orbit representatives=%llu\n", n, (unsigned long long)total_vectors, (unsigned long long)nreps);
    u64 s = 0x123456789abcdefULL; for (int i = 0; i < 64; i++) { for (int j = 0; j < 17; j++) { s ^= s << 13; s ^= s >> 7; s ^= s << 17; zr[i][j] = s; } s ^= s << 13; s ^= s >> 7; s ^= s << 17; zv[i] = s; s ^= s << 13; s ^= s >> 7; s ^= s << 17; zp[i] = s; }
    u64 count = 0, nreal = 0;
    #pragma omp parallel
    {
        ctx_t x; x.memo = calloc((size_t)1 << MEMBITS, sizeof(u64));
        u64 lcount = 0, lreal = 0, nodes_ok = 0, nodes_bad = 0, maxbad = 0; u64 hist_bad[40] = {0}, hist_ok[40] = {0}, nh_bad[40] = {0}, nh_ok[40] = {0};
        #pragma omp for schedule(dynamic, 256)
        for (u64 k = 0; k < nreps; k++) {
            u64 pv = reps[k]; int orbit = (int)(pv >> 60); pv &= ((u64)1 << 60) - 1;
            for (int i = 1; i < n; i++) x.r[i] = (int)((pv >> (4 * (i - 1))) & 15);
            // initial hash: V = {0}, position 0, counts; salt per instance (so that the memo table never has to be cleared)
            u64 H = zv[0] ^ zp[0] ^ (k * 0xD6E8FEB86659FD93ULL + 0x1234567ULL);
            for (int i = 1; i < n; i++) H ^= zr[i][x.r[i]];
            x.nodes = 0;
            int ok = dfs(&x, 0, 1u, n - 1, H);
            { int b = 0; u64 q = x.nodes; while (q > 1) { q >>= 1; b++; } if (ok) { hist_ok[b]++; nh_ok[b] += x.nodes; } else { hist_bad[b]++; nh_bad[b] += x.nodes; } }
            if (!ok && x.nodes > 30000) { char buf[400]; int p = 0; for (int i = 1; i < n; i++) if (x.r[i]) p += sprintf(buf + p, "%d^%d ", i, x.r[i]); 
#pragma omp critical
 fprintf(stderr, "HARD %llu : %s\n", (unsigned long long)x.nodes, buf); }
            if (ok) nodes_ok += x.nodes; else { nodes_bad += x.nodes; if (x.nodes > maxbad) maxbad = x.nodes; }
            if (ok) { lcount += orbit; lreal++; }
        }
        #pragma omp critical
        fprintf(stderr, "# thread nodes_ok=%llu nodes_bad=%llu maxbad=%llu\n", (unsigned long long)nodes_ok, (unsigned long long)nodes_bad, (unsigned long long)maxbad);
        #pragma omp critical
        { for (int b = 0; b < 40; b++) if (hist_ok[b] || hist_bad[b]) fprintf(stderr, "# 2^%d: ok %llu (nodes %llu) bad %llu (nodes %llu)\n", b, (unsigned long long)hist_ok[b], (unsigned long long)nh_ok[b], (unsigned long long)hist_bad[b], (unsigned long long)nh_bad[b]); }
        #pragma omp atomic
        count += lcount;
        #pragma omp atomic
        nreal += lreal;
        free(x.memo);
    }
    printf("%d %llu %llu %llu\n", n, (unsigned long long)total_vectors, (unsigned long long)nreal, (unsigned long long)count);
    return 0;
}
