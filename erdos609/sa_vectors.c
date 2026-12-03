/* Simulated annealing for the pullback version of the Erdos-Graham question (see README.md, items 6, 12):
 * find n vectors in Z_m^k such that any two differ by +-1 (mod m) in at least one coordinate
 * (= a k-colouring of K_n whose classes all map homomorphically to the odd cycle C_m; with n = 2^k+1 it would give L(k) >= m).
 * cost = number of pairs of vectors with no such coordinate; move = change one entry; Metropolis acceptance, geometric cooling, restarts.
 *   gcc -O2 -o sa_vectors sa_vectors.c
 *   ./sa_vectors n k m seed iters_per_run T0 T1 runs
 * Prints the best cost of every run and, if the cost reaches 0, the vectors (verified again by an independent loop). */
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <stdint.h>

static uint64_t s[2];
static inline uint64_t rotl(uint64_t x, int k) { return (x << k) | (x >> (64 - k)); }
static inline uint64_t rnd(void) {                       /* xoroshiro128+ */
    uint64_t s0 = s[0], s1 = s[1], r = s0 + s1;
    s1 ^= s0; s[0] = rotl(s0, 24) ^ s1 ^ (s1 << 16); s[1] = rotl(s1, 37);
    return r;
}
static inline double urand(void) { return (rnd() >> 11) * (1.0 / 9007199254740992.0); }

int main(int argc, char **argv) {
    if (argc < 9) { fprintf(stderr, "usage: %s n k m seed iters T0 T1 runs\n", argv[0]); return 2; }
    int n = atoi(argv[1]), k = atoi(argv[2]), m = atoi(argv[3]);
    uint64_t seed = strtoull(argv[4], 0, 10); double iters = atof(argv[5]), T0 = atof(argv[6]), T1 = atof(argv[7]); int runs = atoi(argv[8]);
    s[0] = seed * 0x9E3779B97F4A7C15ULL + 1; s[1] = seed ^ 0xD1B54A32D192ED03ULL; for (int i = 0; i < 20; i++) rnd();
    int (*x)[16] = malloc(sizeof(int[16]) * n);
    int *cnt = malloc(sizeof(int) * n * n);               /* number of coordinates in which u, v differ by +-1 */
    int overall = 1 << 30;
    for (int run = 0; run < runs; run++) {
        for (int u = 0; u < n; u++) for (int i = 0; i < k; i++) x[u][i] = rnd() % m;
        int cost = 0;
        for (int u = 0; u < n; u++) for (int v = 0; v < n; v++) {
            int c = 0;
            for (int i = 0; i < k; i++) { int d = (x[u][i] - x[v][i] + m) % m; if (d == 1 || d == m - 1) c++; }
            cnt[u * n + v] = c;
            if (u < v && c == 0) cost++;
        }
        int best = cost;
        double T = T0, alpha = pow(T1 / T0, 1.0 / iters);
        for (double it = 0; it < iters && cost > 0; it++, T *= alpha) {
            int u = rnd() % n, i = rnd() % k, r = rnd() % (m - 1);
            int old = x[u][i]; if (r >= old) r++;
            int delta = 0;
            for (int v = 0; v < n; v++) {
                if (v == u) continue;
                int dold = (old - x[v][i] + m) % m, dnew = (r - x[v][i] + m) % m;
                int a = (dold == 1 || dold == m - 1), b = (dnew == 1 || dnew == m - 1);
                if (a == b) continue;
                int c = cnt[u * n + v];
                if (b) { if (c == 0) delta--; } else { if (c == 1) delta++; }
            }
            if (delta <= 0 || urand() < exp(-delta / T)) {
                for (int v = 0; v < n; v++) {
                    if (v == u) continue;
                    int dold = (old - x[v][i] + m) % m, dnew = (r - x[v][i] + m) % m;
                    int a = (dold == 1 || dold == m - 1), b = (dnew == 1 || dnew == m - 1);
                    if (a != b) { cnt[u * n + v] += b - a; cnt[v * n + u] += b - a; }
                }
                x[u][i] = r; cost += delta;
                if (cost < best) best = cost;
            }
        }
        printf("run %d: best cost %d, final cost %d\n", run, best, cost); fflush(stdout);
        if (best < overall) overall = best;
        if (cost == 0) {
            int bad = 0;
            for (int u = 0; u < n; u++) for (int v = u + 1; v < n; v++) {
                int ok = 0;
                for (int i = 0; i < k; i++) { int d = (x[u][i] - x[v][i] + m) % m; if (d == 1 || d == m - 1) ok = 1; }
                if (!ok) bad++;
            }
            printf("SOLUTION (independent re-check: %d bad pairs):\n", bad);
            for (int u = 0; u < n; u++) { for (int i = 0; i < k; i++) printf("%d ", x[u][i]); printf("\n"); }
            return bad ? 1 : 0;
        }
    }
    printf("no solution found; best cost over all runs %d\n", overall);
    return 1;
}
