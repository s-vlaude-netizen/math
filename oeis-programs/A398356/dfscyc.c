// A398356, independent check: plain backtracking count of the Hamiltonian cycles of the graph on {1..2n} (i ~ j iff i*j+1 is prime, ALL edges, also even-even ones)
// through the start vertex 1, with the pruning "every unvisited vertex needs at least two available neighbours".
// Each undirected cycle is found twice (two directions) -> divided by 2.   Usage: ./dfscyc n
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
typedef uint64_t u64;
static int N; static u64 adj[64]; static u64 full; static u64 count;
static int is_prime(u64 m) { if (m < 2) return 0; for (u64 d = 2; d * d <= m; d++) if (m % d == 0) return 0; return 1; }
static void dfs(int cur, u64 vis, int depth) {
    if (depth == N) { if (adj[cur] & 1) count++; return; }          // vertex index 0 = number 1 = start
    u64 cand = adj[cur] & ~vis;
    while (cand) {
        int v = __builtin_ctzll(cand); cand &= cand - 1;
        u64 nvis = vis | (1ULL << v);
        // pruning: every unvisited vertex w needs >= 2 neighbours among (unvisited u {v} u {start})  (v becomes the current endpoint, start is the other end)
        u64 un = full & ~nvis; u64 allowed = un | (1ULL << v) | 1ULL;
        int ok = 1; u64 t = un;
        while (t) { int w = __builtin_ctzll(t); t &= t - 1; if (__builtin_popcountll(adj[w] & allowed) < 2) { ok = 0; break; } }
        if (ok) dfs(v, nvis, depth + 1);
    }
}
int main(int argc, char **argv) {
    int n = atoi(argv[1]); N = 2 * n; full = (N == 64) ? ~0ULL : ((1ULL << N) - 1);
    for (int i = 0; i < N; i++) for (int j = 0; j < N; j++) if (i != j && is_prime((u64)(i + 1) * (j + 1) + 1)) adj[i] |= 1ULL << j;
    dfs(0, 1ULL, 1);
    printf("%d %llu\n", n, (unsigned long long)(count / 2));
    return 0;
}
