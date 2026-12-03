/* Simulated annealing for the Erdős 609 question: colour the edges of K_N with k colours so that no colour class has an odd cycle of length <= L.
   cost = total number of monochromatic odd cycles of length 3, 5, ..., L; move = recolour one edge; delta via counting simple paths through the edge.
   usage: ./sa_oddcycle N k L seed moves_per_run T0 T1 [runs]      prints SOLUTION (digit matrix) when the cost reaches 0
   gcc -O3 -march=native -o sa_oddcycle sa_oddcycle.c -lm */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <math.h>
#include <string.h>
static int N, K, L;
static uint32_t adj[8][32];
static int col[32][32];
static uint64_t rs;
static inline uint64_t rnd(void){ rs ^= rs << 13; rs ^= rs >> 7; rs ^= rs << 17; return rs; }
static inline double urand(void){ return (rnd() >> 11) * (1.0 / 9007199254740992.0); }
static long cnt_paths(int c, int x, int v, int r, uint32_t vis){
    if (r == 1) return (adj[c][x] >> v) & 1;
    long s = 0; uint32_t cand = adj[c][x] & ~vis & ~(1u << v);
    while (cand){ int y = __builtin_ctz(cand); cand &= cand - 1; s += cnt_paths(c, y, v, r - 1, vis | (1u << y)); }
    return s;
}
static long cycles_through(int c, int u, int v){
    long s = 0;
    for (int l = 3; l <= L; l += 2) s += cnt_paths(c, u, v, l - 1, 1u << u);
    return s;
}
static long total_cost(void){
    long s = 0;
    for (int u = 0; u < N; u++) for (int v = u + 1; v < N; v++) s += cycles_through(col[u][v], u, v);
    /* every odd cycle of length l is counted l times (once per edge) */
    /* recount exactly: sum over edges counts each cycle of length l l times -> divide per length */
    return s;
}
static long exact_cost(void){
    long s = 0;
    for (int l = 3; l <= L; l += 2){
        long t = 0;
        for (int u = 0; u < N; u++) for (int v = u + 1; v < N; v++) t += cnt_paths(col[u][v], u, v, l - 1, 1u << u);
        s += t / l;
    }
    return s;
}
int main(int argc, char **argv){
    if (argc < 8){ fprintf(stderr, "usage: %s N k L seed moves T0 T1 [runs]\n", argv[0]); return 1; }
    N = atoi(argv[1]); K = atoi(argv[2]); L = atoi(argv[3]); rs = 88172645463325252ULL ^ (strtoull(argv[4], 0, 10) * 0x9E3779B97F4A7C15ULL);
    double moves = atof(argv[5]), T0 = atof(argv[6]), T1 = atof(argv[7]); int runs = argc > 8 ? atoi(argv[8]) : 1000000;
    for (int i = 0; i < 20; i++) rnd();
    for (int run = 0; run < runs; run++){
        memset(adj, 0, sizeof adj);
        for (int u = 0; u < N; u++) for (int v = u + 1; v < N; v++){ int c = rnd() % K; col[u][v] = col[v][u] = c; adj[c][u] |= 1u << v; adj[c][v] |= 1u << u; }
        long cost = exact_cost(), best = cost;
        double alpha = pow(T1 / T0, 1.0 / moves), T = T0;
        for (double it = 0; it < moves; it++, T *= alpha){
            int u = rnd() % N, v = rnd() % N; if (u == v) continue;
            int a = col[u][v], b = rnd() % (K - 1); if (b >= a) b++;
            long d = cycles_through(b, u, v) - cycles_through(a, u, v);
            if (d <= 0 || urand() < exp(-d / T)){
                adj[a][u] &= ~(1u << v); adj[a][v] &= ~(1u << u); adj[b][u] |= 1u << v; adj[b][v] |= 1u << u;
                col[u][v] = col[v][u] = b; cost += d;
                if (cost < best) best = cost;
                if (cost == 0) break;
            }
        }
        fprintf(stderr, "run %d: final cost %ld, best %ld\n", run, cost, best);
        if (cost == 0){
            if (exact_cost() != 0){ fprintf(stderr, "internal error: exact cost nonzero\n"); return 2; }
            printf("SOLUTION N=%d k=%d L=%d\n", N, K, L);
            for (int u = 0; u < N; u++){ for (int v = 0; v < N; v++) putchar(u == v ? '.' : '0' + col[u][v]); putchar('\n'); }
            fflush(stdout); return 0;
        }
    }
    return 3;
}
