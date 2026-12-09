// A399277: number of distinct multisets of the consecutive differences (p(j+1) - p(j)) mod n over the permutations p of an n-set.
//
// Reformulation.  Translating p changes no difference, so we may assume p(1) = 0.  A vector m = (m_1, ..., m_{n-1}) with sum n-1
// (m_d = number of differences equal to d mod n) is *realizable* iff the n-1 steps can be ordered d_1, ..., d_{n-1} (d appears m_d times)
// so that the partial sums 0, d_1, d_1+d_2, ..., d_1+...+d_{n-1} are pairwise distinct mod n.  a(n) = number of realizable vectors.
//
// Reductions / pruning (all sound):
//  * multiplication of all steps by a unit u of Z_n maps realizable vectors to realizable vectors (permutes residues), so only a
//    representative (lexicographically smallest image) of each unit orbit is tested; it counts with weight |orbit| = phi(n)/|stabiliser|.
//    (compile with -DNOSYM to test every vector instead: used as a cross-check of the reduction)
//  * the last vertex of the path is e = sum of all steps mod n; e must differ from 0, and it is entered only by the last step.
//  * at every node: each remaining step type d needs at least m_d usable (source, target) pairs; every unvisited vertex needs an incoming
//    step from a possible source; every unvisited vertex except e needs an outgoing step; if all remaining steps are multiples of g, all
//    unvisited vertices must lie in the coset of the current vertex modulo g.
//  * failure memo: hash of (remaining counts, visited set, current vertex).
// Every vector that is found realizable is re-verified from its explicit step order (distinct partial sums, right multiset).
//
// Usage: ./seqmult4 n [threads]      prints   n vectors orbit_representatives realizable_representatives a(n) verification_failures
// Environment: BAD_EVERY=K writes every K-th representative that the search refutes (sum of steps != 0 mod n) to bad_<n>.txt (for cross-checks);
//              BAD_HARD=T additionally writes every refuted representative whose refutation needed at least T search nodes.
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <omp.h>
typedef uint64_t u64; typedef uint32_t u32;
#ifndef MEMBITS
#define MEMBITS 22
#endif
#define MAXN 26
static int n, nu;
static int units_[MAXN];
static int uperm[MAXN][MAXN];                 // uperm[k][j] = j * u_k^{-1} mod n
static u32 FULL;
static u32 cosetmask[MAXN + 1][MAXN];
static unsigned char gtab[MAXN + 1][MAXN];
static u64 zr[MAXN][MAXN + 2], zv[MAXN], zp[MAXN];
static long bad_every = 0, bad_hard = 0;
static FILE *badf = NULL;

typedef struct {
    int r[MAXN];
    u64 *memo;
    u64 nodes, inst_nodes, salt;
    int e;
    int path[MAXN];
    // statistics
    u64 vectors, reps, real_reps, weighted, verify_fail, bad_reps;
} ctx_t;

static int gcdi(int a, int b) { while (b) { int t = a % b; a = b; b = t; } return a; }
static inline u32 rotl_n(u32 x, int d) { return ((x << d) | (x >> (n - d))) & FULL; }
static inline u32 rotr_n(u32 x, int d) { return ((x >> d) | (x << (n - d))) & FULL; }

#ifndef MEMO_AFTER
#define MEMO_AFTER 48
#endif
#ifndef ORDER
#define ORDER 1
#endif
static int dfs(ctx_t *x, int c, u32 V, int rem, u64 H) {
    x->nodes++; x->inst_nodes++;
    if (rem == 0) return 1;
    u64 slot = (H * 0x9E3779B97F4A7C15ULL) >> (64 - MEMBITS);
    int use_memo = x->inst_nodes > MEMO_AFTER && rem > 2;
    if (use_memo && x->memo[slot] == H) return 0;
    u32 U = FULL & ~V;
    u32 eb = 1u << x->e;
    u32 Src = (U & ~eb) | (1u << c), in_cover = 0, out_cover = 0;
    int g = n;
    for (int d = 1; d < n; d++) {
        int rd = x->r[d];
        if (!rd) continue;
        g = gtab[g][d];
        u32 a = rotl_n(Src, d);
        if (__builtin_popcount(a & U) < rd) goto fail;
        in_cover |= a;
        out_cover |= rotr_n(U, d);
    }
    if ((U & ~in_cover) || !((out_cover >> c) & 1) || (U & ~out_cover & ~eb)) goto fail;
    if (g > 1 && (U & ~cosetmask[g][c % g])) goto fail;
    {
        int ord[MAXN], no = 0;
        for (int d = 1; d < n; d++) {
            int rd = x->r[d];
            if (!rd) continue;
            int t = c + d; if (t >= n) t -= n;
            if ((V >> t) & 1) continue;
            if (t == x->e && rem > 1) continue;
#if ORDER == 1
            int j = no - 1;                              // insertion by decreasing remaining count
            while (j >= 0 && x->r[ord[j]] < rd) { ord[j + 1] = ord[j]; j--; }
            ord[j + 1] = d; no++;
#else
            ord[no++] = d;
#endif
        }
        for (int i = 0; i < no; i++) {
            int d = ord[i];
            int t = c + d; if (t >= n) t -= n;
            int old = x->r[d];
            u64 H2 = H ^ zr[d][old] ^ zr[d][old - 1] ^ zv[t] ^ zp[c] ^ zp[t];
            x->r[d] = old - 1;
            x->path[n - 1 - rem] = d;
            int ok = dfs(x, t, V | (1u << t), rem - 1, H2);
            x->r[d] = old;
            if (ok) return 1;
        }
    }
fail:
    if (use_memo) x->memo[slot] = H;
    return 0;
}

static int verify(const int *m, const int *path) {
    int pos = 0, cnt[MAXN] = {0};
    u32 seen = 1;
    for (int i = 0; i < n - 1; i++) {
        int d = path[i];
        if (d < 1 || d >= n) return 0;
        pos = (pos + d) % n;
        if ((seen >> pos) & 1) return 0;
        seen |= 1u << pos;
        cnt[d]++;
    }
    for (int d = 1; d < n; d++) if (cnt[d] != m[d]) return 0;
    return 1;
}

static void leaf(ctx_t *x, const int *m) {          // m[1..n-1]
    x->vectors++;
    int stab = 1;
#ifndef NOSYM
    for (int k = 1; k < nu; k++) {                  // units_[0] = 1
        const int *pm = uperm[k];
        int cmp = 0;
        for (int j = 1; j < n; j++) { int a = m[pm[j]], b = m[j]; if (a != b) { cmp = a < b ? -1 : 1; break; } }
        if (cmp < 0) return;                        // a smaller image exists: not the representative
        if (cmp == 0) stab++;
    }
#endif
    x->reps++;
    int orbit = nu / stab;
#ifdef NOSYM
    orbit = 1;
#endif
    int sm = 0;
    for (int i = 1; i < n; i++) sm += i * m[i];
    x->e = sm % n;
    if (x->e == 0) { x->bad_reps++; return; }          // sum of the steps = p_last - p_first != 0 mod n
    for (int i = 1; i < n; i++) x->r[i] = m[i];
    x->inst_nodes = 0;
    u64 H = zv[0] ^ zp[0] ^ (++x->salt * 0xD6E8FEB86659FD93ULL + 0x1234567ULL);
    for (int i = 1; i < n; i++) H ^= zr[i][x->r[i]];
    int ok = dfs(x, 0, 1u, n - 1, H);
    if (ok) {
        if (!verify(m, x->path)) x->verify_fail++;
        x->real_reps++; x->weighted += orbit;
    } else {
        x->bad_reps++;
        if ((bad_every && x->bad_reps % bad_every == 0) || (bad_hard && (long)x->inst_nodes >= bad_hard)) {
#pragma omp critical
            { for (int i = 1; i < n; i++) fprintf(badf, "%d ", m[i]); fprintf(badf, "\n"); }
        }
    }
}

static void gen_rec(ctx_t *x, int *m, int i, int left) {
    if (i == n - 1) { m[i] = left; leaf(x, m); return; }
    for (int c = 0; c <= left; c++) { m[i] = c; gen_rec(x, m, i + 1, left - c); }
}

// prefix tasks
static int K;
static int *tasks; static long ntasks, taskcap;
static void gen_prefix(int *m, int i, int left) {
    if (i > K) {
        if (ntasks == taskcap) { taskcap = taskcap ? 2 * taskcap : 1024; tasks = realloc(tasks, taskcap * K * sizeof(int)); }
        memcpy(tasks + ntasks * K, m + 1, K * sizeof(int)); ntasks++; return;
    }
    for (int c = 0; c <= left; c++) { m[i] = c; gen_prefix(m, i + 1, left - c); }
}

int main(int argc, char **argv) {
    if (argc < 2) { fprintf(stderr, "usage: %s n [threads]\n", argv[0]); return 1; }
    n = atoi(argv[1]); int th = argc > 2 ? atoi(argv[2]) : 1;
    omp_set_num_threads(th);
    if (n < 3 || n > MAXN - 1) return 1;
    if (getenv("BAD_EVERY") || getenv("BAD_HARD")) { if (getenv("BAD_EVERY")) bad_every = atol(getenv("BAD_EVERY")); if (getenv("BAD_HARD")) bad_hard = atol(getenv("BAD_HARD")); char fn[64]; sprintf(fn, "bad_%d.txt", n); badf = fopen(fn, "w"); }
    nu = 0; for (int u = 1; u < n; u++) if (gcdi(u, n) == 1) units_[nu++] = u;
    for (int k = 0; k < nu; k++) {
        int u = units_[k], inv = 1; for (int v = 1; v < n; v++) if ((u * v) % n == 1) inv = v;
        for (int j = 1; j < n; j++) uperm[k][j] = (j * inv) % n;
    }
    FULL = (1u << n) - 1;
    for (int a = 1; a <= n; a++) for (int d = 0; d < n; d++) gtab[a][d] = gcdi(a, d);
    for (int g = 1; g <= n; g++) if (n % g == 0) for (int c = 0; c < g; c++) { u32 mk = 0; for (int v = 0; v < n; v++) if (v % g == c) mk |= 1u << v; cosetmask[g][c] = mk; }
    u64 s = 0x123456789abcdefULL;
    for (int i = 0; i < MAXN; i++) {
        for (int j = 0; j < MAXN + 2; j++) { s ^= s << 13; s ^= s >> 7; s ^= s << 17; zr[i][j] = s; }
        s ^= s << 13; s ^= s >> 7; s ^= s << 17; zv[i] = s;
        s ^= s << 13; s ^= s >> 7; s ^= s << 17; zp[i] = s;
    }
    K = n - 2 < 4 ? n - 2 : 4;
    { int m[MAXN] = {0}; gen_prefix(m, 1, n - 1); }
    fprintf(stderr, "# n=%d units=%d prefix tasks=%ld\n", n, nu, ntasks);
    u64 vectors = 0, reps = 0, real_reps = 0, weighted = 0, vfail = 0, bad = 0, nodes = 0;
    #pragma omp parallel
    {
        ctx_t *x = calloc(1, sizeof(ctx_t));
        x->memo = calloc((size_t)1 << MEMBITS, sizeof(u64));
        x->salt = (u64)omp_get_thread_num() << 40;
        #pragma omp for schedule(dynamic, 1)
        for (long t = 0; t < ntasks; t++) {
            int m[MAXN] = {0}; int left = n - 1;
            for (int i = 0; i < K; i++) { m[i + 1] = tasks[t * K + i]; left -= m[i + 1]; }
            if (K == n - 2) { m[n - 1] = left; leaf(x, m); }
            else gen_rec(x, m, K + 1, left);
        }
        #pragma omp critical
        { vectors += x->vectors; reps += x->reps; real_reps += x->real_reps; weighted += x->weighted; vfail += x->verify_fail; bad += x->bad_reps; nodes += x->nodes; }
        free(x->memo); free(x);
    }
    printf("%d vectors=%llu reps=%llu realizable_reps=%llu a(n)=%llu bad_reps=%llu verify_failures=%llu nodes=%llu\n", n,
           (unsigned long long)vectors, (unsigned long long)reps, (unsigned long long)real_reps, (unsigned long long)weighted,
           (unsigned long long)bad, (unsigned long long)vfail, (unsigned long long)nodes);
    if (badf) fclose(badf);
    return 0;
}
