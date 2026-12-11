// Probe 3: Sprague-Grundy sequences of subtraction games, S = {s_1..s_k}.
// g(n) = mex{ g(n-s) : s in S, s <= n }.  Eventually periodic.  Find (preperiod, period) by exact detection:
// once a window of max(S) consecutive values repeats at distance p, the sequence is periodic from there on
// (g(n) depends only on the previous max(S) values).
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int mex_of(const int *g, long n, const int *S, int k) {
    unsigned long long seen = 0;
    for (int i = 0; i < k; i++) if (S[i] <= n) { int v = g[n - S[i]]; if (v < 64) seen |= 1ULL << v; }
    int m = 0; while (seen >> m & 1) m++; return m;
}
// returns 1 on success; sets *pre, *per
int period(const int *S, int k, long LIM, int *g, long *pre, long *per) {
    int M = S[k - 1];
    for (long n = 0; n < LIM; n++) g[n] = mex_of(g, n, S, k);
    // detect: smallest p such that g[n]=g[n+p] for all n in [LIM-6*M-? ... ] -- use the window method on the tail
    for (long p = 1; p <= LIM / 4; p++) {
        // does the tail window of length M at the end repeat at distance p?
        long end = LIM - 1;
        int ok = 1;
        for (long t = 0; t < 3 * M + 3 * p && ok && end - t - p >= 0; t++) { if (g[end - t] != g[end - t - p]) ok = 0; if (t > 2 * M + 3 * p) break; }
        if (!ok) continue;
        // verify the whole second half is p-periodic
        long start = LIM / 2;
        for (long n = start; n + p < LIM; n++) if (g[n] != g[n + p]) { ok = 0; break; }
        if (!ok) continue;
        // preperiod: smallest n0 with g[n]=g[n+p] for all n>=n0
        long n0 = start; while (n0 > 0 && g[n0 - 1] == g[n0 - 1 + p]) n0--;
        *pre = n0; *per = p; return 1;
    }
    return 0;
}
int main(int argc, char **argv) {
    int K = atoi(argv[1]);        // max element bound
    int k = 3;
    long LIM = 40000;
    int *g = malloc(sizeof(int) * LIM);
    for (int a = 1; a <= K; a++) for (int b = a + 1; b <= K; b++) for (int c = b + 1; c <= K; c++) {
        // primitive sets only (gcd 1): scaling by d scales preperiod and period by d
        int x = a, y = b; while (y) { int t = x % y; x = y; y = t; } int gg = x; y = c; while (y) { int t = gg % y; gg = y; y = t; }
        if (gg != 1) continue;
        int S[3] = {a, b, c}; long pre, per;
        if (!period(S, 3, LIM, g, &pre, &per)) { printf("%d %d %d FAIL\n", a, b, c); continue; }
        printf("%d %d %d %ld %ld\n", a, b, c, pre, per);
    }
    return 0;
}
