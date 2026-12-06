// A403256: number of permutations p of [n] such that the sums i+p(i) are pairwise distinct and the products i*p(i) are pairwise distinct.
// Version 3 (bulk finish of the last two rows): exact DFS over rows 1..n (bitmasks for used values / sums / products), using the symmetry p -> p^{-1} (it preserves both
// conditions).  Let c = p(1) and d = p^{-1}(1) (the row holding the value 1); inversion swaps c and d.  So
//     total = 2 * #{valid p : c < d} + #{valid p : c = d}.
// c < d is enforced by forbidding the value 1 in rows 2..c;  c = d means p(1) = p(c)... i.e. p(c) = 1 (c = 1: p(1) = 1).
// Tasks (c, mode, values of rows 2..PREF) are distributed over OpenMP threads and over CHUNKS (task index % CHUNKS == CHUNK) so that a long
// run can be split into restartable pieces.
// Usage: ./permsp3 n [PREF=4] [CHUNK=0 CHUNKS=1] [nosym]    (nosym: plain count, no inversion symmetry, for cross-checks)
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <omp.h>
typedef uint64_t u64;
#define MAXN 24
#define PW 12
static int n, PREF = 4;
typedef struct { u64 val; u64 sum; u64 prod[PW]; } state;
typedef struct { int c, mode; int v[8]; } task;     // mode 0 = "c<d" (weight 2), 1 = "c=d" (weight 1), 2 = plain (weight 1)
static task *tl; static long nt = 0, tcap = 0;

static inline u64 rowcand(const state *s, int i, int c, int mode) {
    u64 cand = ~s->val & (((u64)1 << (n + 1)) - 2) & ~(s->sum >> i);
    if (mode != 2 && i >= 2) {
        if (i < c) cand &= ~(u64)2;                                   // value 1 not allowed in rows 2..c-1
        else if (i == c) cand = (mode == 0) ? (cand & ~(u64)2) : (cand & (u64)2);   // row c: lt -> not 1, eq -> must be 1
    }
    return cand;
}
static inline void put(state *s, int i, int v) { int pr = i * v; s->val |= (u64)1 << v; s->sum |= (u64)1 << (i + v); s->prod[pr >> 6] |= (u64)1 << (pr & 63); }
static inline void del(state *s, int i, int v) { int pr = i * v; s->val &= ~((u64)1 << v); s->sum &= ~((u64)1 << (i + v)); s->prod[pr >> 6] &= ~((u64)1 << (pr & 63)); }
static inline int pfree(const state *s, int i, int v) { int pr = i * v; return !((s->prod[pr >> 6] >> (pr & 63)) & 1); }

static inline int okpair(const state *s, int i, int v) { return !((s->sum >> (i + v)) & 1) && pfree(s, i, v); }
static u64 dfs(state *s, int i, int c, int mode) {         // rows i..n remain
    if (i == n - 1 && n >= 4) {
        // bulk finish of the last two rows i = n-1 and n: exactly two values x < y are still unused
        u64 fv = ~s->val & (((u64)1 << (n + 1)) - 2);
        int x = __builtin_ctzll(fv); fv &= fv - 1; int y = __builtin_ctzll(fv);
        u64 cnt = 0;
        // value 1 restrictions of the symmetric modes: rows 2..c-1 may not take 1; row c takes 1 (eq) or not (lt)
        for (int sw = 0; sw < 2; sw++) {
            int a = sw ? y : x, b = sw ? x : y;          // row n-1 -> a, row n -> b
            if (mode != 2) {
                if ((n - 1) >= 2) { if (n - 1 < c && a == 1) continue; if (n - 1 == c) { if (mode == 0 && a == 1) continue; if (mode == 1 && a != 1) continue; } }
                if (n >= 2) { if (n < c && b == 1) continue; if (n == c) { if (mode == 0 && b == 1) continue; if (mode == 1 && b != 1) continue; } }
            }
            int s1 = n - 1 + a, s2 = n + b, p1 = (n - 1) * a, p2 = n * b;
            if (s1 == s2 || p1 == p2) continue;
            if (!okpair(s, n - 1, a) || !okpair(s, n, b)) continue;
            cnt++;
        }
        return cnt;
    }
    u64 cand = rowcand(s, i, c, mode), cnt = 0;
    while (cand) {
        int v = __builtin_ctzll(cand); cand &= cand - 1;
        if (!pfree(s, i, v)) continue;
        if (i == n) { cnt++; continue; }
        put(s, i, v); cnt += dfs(s, i + 1, c, mode); del(s, i, v);
    }
    return cnt;
}
static void addtask(int c, int mode, const int *v) {
    if (nt == tcap) { tcap = tcap ? tcap * 2 : 4096; tl = realloc(tl, tcap * sizeof(task)); }
    tl[nt].c = c; tl[nt].mode = mode; memcpy(tl[nt].v, v, sizeof(int) * 8); nt++;
}
static void gen(state *s, int i, int c, int mode, int *vs) {   // rows 2..PREF (vs[i] = value of row i)
    if (i > PREF) { addtask(c, mode, vs); return; }
    u64 cand = rowcand(s, i, c, mode);
    while (cand) {
        int v = __builtin_ctzll(cand); cand &= cand - 1;
        if (!pfree(s, i, v)) continue;
        put(s, i, v); vs[i] = v; gen(s, i + 1, c, mode, vs); del(s, i, v);
    }
}
int main(int argc, char **argv) {
    n = atoi(argv[1]);
    if (argc > 2) PREF = atoi(argv[2]);
    int chunk = 0, chunks = 1, nosym = 0;
    if (argc > 4) { chunk = atoi(argv[3]); chunks = atoi(argv[4]); }
    if (argc > 5) nosym = 1;
    if (n > MAXN || n * n >= 64 * PW || PREF < 1 || PREF > 7) { fprintf(stderr, "bad parameters\n"); return 1; }
    if (PREF > n) PREF = n;
    int vs[8]; memset(vs, 0, sizeof vs);
    if (nosym) {
        for (int c = 1; c <= n; c++) { state s; memset(&s, 0, sizeof s); put(&s, 1, c); vs[1] = c; gen(&s, 2, c, 2, vs); }
    } else {
        for (int c = 1; c <= n; c++) {
            for (int mode = 0; mode < 2; mode++) {
                if (c == 1 && mode == 0) continue;               // c = 1 forces d = 1: only the "c = d" case
                state s; memset(&s, 0, sizeof s); put(&s, 1, c); vs[1] = c;
                gen(&s, 2, c, mode, vs);
            }
        }
    }
    u64 total = 0;
    #pragma omp parallel for schedule(dynamic, 1) reduction(+:total)
    for (long t = 0; t < nt; t++) {
        if (t % chunks != chunk) continue;
        state s; memset(&s, 0, sizeof s);
        put(&s, 1, tl[t].c);
        for (int i = 2; i <= PREF; i++) put(&s, i, tl[t].v[i]);
        u64 r = (PREF == n) ? 1 : dfs(&s, PREF + 1, tl[t].c, tl[t].mode);
        total += (tl[t].mode == 0) ? 2 * r : r;
    }
    printf("n=%d PREF=%d tasks=%ld chunk=%d/%d %s count=%llu\n", n, PREF, nt, chunk, chunks, nosym ? "nosym" : "sym", (unsigned long long)total);
    return 0;
}
