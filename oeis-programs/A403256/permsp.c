// A403256: number of permutations p of [n] such that the sums i+p(i) are pairwise distinct and the products i*p(i) are pairwise distinct.
// Plain exact DFS over rows i = ORDER[0..n-1], bitmasks for used values / used sums / used products, OpenMP over the first PREF levels.
// Usage: ./permsp n [prefix_levels=3] [order=0|1|2]
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <omp.h>
typedef uint64_t u64;
#define MAXN 24
#define PW 12           // words for product bitset (n*n <= 576)
static int n;
static int ORD[MAXN];
static int PREF = 3;

typedef struct { u64 val; u64 sum; u64 prod[PW]; } state;

static u64 dfs(state *s, int depth) {
    int i = ORD[depth];
    u64 cnt = 0;
    u64 cand = ~s->val & (((u64)1 << (n + 1)) - 2);          // unused values 1..n
    // sums condition: i+v not used  <=>  v not in (used >> i)
    cand &= ~(s->sum >> i);
    while (cand) {
        int v = __builtin_ctzll(cand); cand &= cand - 1;
        int pr = i * v;
        if ((s->prod[pr >> 6] >> (pr & 63)) & 1) continue;
        if (depth == n - 1) { cnt++; continue; }
        s->val |= (u64)1 << v; s->sum |= (u64)1 << (i + v); s->prod[pr >> 6] |= (u64)1 << (pr & 63);
        cnt += dfs(s, depth + 1);
        s->val &= ~((u64)1 << v); s->sum &= ~((u64)1 << (i + v)); s->prod[pr >> 6] &= ~((u64)1 << (pr & 63));
    }
    return cnt;
}

// enumerate prefixes of length PREF into a list, then process in parallel
typedef struct { int v[8]; } prefix;
static prefix *plist; static long np = 0, pcap = 0;
static void gen(state *s, int depth, int *vs) {
    if (depth == PREF) {
        if (np == pcap) { pcap = pcap ? pcap * 2 : 1024; plist = realloc(plist, pcap * sizeof(prefix)); }
        memcpy(plist[np].v, vs, sizeof(int) * PREF); np++; return;
    }
    int i = ORD[depth];
    u64 cand = ~s->val & (((u64)1 << (n + 1)) - 2) & ~(s->sum >> i);
    while (cand) {
        int v = __builtin_ctzll(cand); cand &= cand - 1;
        int pr = i * v;
        if ((s->prod[pr >> 6] >> (pr & 63)) & 1) continue;
        s->val |= (u64)1 << v; s->sum |= (u64)1 << (i + v); s->prod[pr >> 6] |= (u64)1 << (pr & 63);
        vs[depth] = v;
        gen(s, depth + 1, vs);
        s->val &= ~((u64)1 << v); s->sum &= ~((u64)1 << (i + v)); s->prod[pr >> 6] &= ~((u64)1 << (pr & 63));
    }
}

int main(int argc, char **argv) {
    n = atoi(argv[1]);
    if (argc > 2) PREF = atoi(argv[2]);
    int order = argc > 3 ? atoi(argv[3]) : 0;
    if (n > MAXN || n * n >= 64 * PW) { fprintf(stderr, "n too large\n"); return 1; }
    if (PREF > n) PREF = n;
    if (order == 0) for (int k = 0; k < n; k++) ORD[k] = k + 1;                       // 1,2,3,...
    else if (order == 1) for (int k = 0; k < n; k++) ORD[k] = n - k;                  // n,n-1,...
    else { int a = 1, b = n, k = 0; while (a <= b) { ORD[k++] = b--; if (a <= b) ORD[k++] = a++; } }   // n,1,n-1,2,...
    state s0; memset(&s0, 0, sizeof s0);
    int vs[8];
    gen(&s0, 0, vs);
    u64 total = 0;
    #pragma omp parallel for schedule(dynamic, 1) reduction(+:total)
    for (long t = 0; t < np; t++) {
        state s; memset(&s, 0, sizeof s);
        for (int d = 0; d < PREF; d++) {
            int i = ORD[d], v = plist[t].v[d], pr = i * v;
            s.val |= (u64)1 << v; s.sum |= (u64)1 << (i + v); s.prod[pr >> 6] |= (u64)1 << (pr & 63);
        }
        total += (PREF == n) ? 1 : dfs(&s, PREF);
    }
    printf("n=%d order=%d prefixes=%ld count=%llu\n", n, order, np, (unsigned long long)total);
    return 0;
}
