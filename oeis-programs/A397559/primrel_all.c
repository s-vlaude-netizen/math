// A397559: number of inclusion-minimal balanced supports among b_i = binomial(n,i), i = 0..m, m = floor((n-1)/2).
// A set S of indices is balanced if S = A u B (disjoint, not both empty) with sum_A b = sum_B b; primitive = no proper subset balanced.
// DFS from the top index down, d = sum_A - sum_B (128-bit), the first chosen index goes to A (symmetry), prune if |d| > r[k] = b_0+..+b_k;
// when d = 0 after choosing at least one index the current support is recorded and the branch is not extended (all extensions are
// supersets).  Every minimal balanced support is found this way (it has no balanced top-down prefix); non-minimal found supports are
// removed at the end by an inclusion test.  Usage: ./primrel n [-v]    prints the count (and, with -v, the supports with f = (m+1) - |S|).
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
typedef unsigned __int128 u128; typedef __int128 i128; typedef unsigned long long u64;
static int n, m; static i128 b[80], r[80];
static u64 *found; static size_t nf = 0, cap = 0; static u64 nodes = 0;
static void rec(int k, i128 d, u64 mask, int started) {
    nodes++;
    if (started && d == 0) { if (nf == cap) { cap = cap ? 2 * cap : 64; found = realloc(found, cap * sizeof(u64)); } found[nf++] = mask; return; }
    if (k < 0) return;
    i128 ad = d < 0 ? -d : d;
    if (ad > r[k]) return;
    rec(k - 1, d, mask, started);
    if (!started) { rec(k - 1, b[k], mask | (1ULL << k), 1); }
    else { rec(k - 1, d + b[k], mask | (1ULL << k), 1); rec(k - 1, d - b[k], mask | (1ULL << k), 1); }
}
static void pr128(i128 x) { char s[64]; int l = 0; if (x == 0) { printf("0"); return; } int neg = x < 0; if (neg) x = -x; while (x) { s[l++] = '0' + (int)(x % 10); x /= 10; } if (neg) putchar('-'); while (l) putchar(s[--l]); }
int main(int argc, char **argv) {
    n = atoi(argv[1]); int verbose = argc > 2;
    m = (n - 1) / 2; if (n < 1 || m > 62) { fprintf(stderr, "n out of range\n"); return 1; }
    u128 cur = 1; for (int i = 0; i <= m; i++) { b[i] = (i128)cur; cur = cur * (u128)(n - i) / (u128)(i + 1); }
    r[0] = b[0]; for (int i = 1; i <= m; i++) r[i] = r[i - 1] + b[i];
    rec(m, 0, 0, 0);
    // minimal supports
    if (verbose) for (size_t i = 0; i < nf; i++) { printf("  FOUND:"); for (int k = 0; k <= m; k++) if (found[i] >> k & 1) printf(" %d", k); printf("   (size %d, f = %d)\n", __builtin_popcountll(found[i]), m + 1 - __builtin_popcountll(found[i])); }
    int cnt = 0;
    for (size_t i = 0; i < nf; i++) {
        int minimal = 1;
        for (size_t j = 0; j < nf && minimal; j++) if (j != i && found[j] != found[i] && (found[j] & ~found[i]) == 0) minimal = 0;
        if (minimal) {
            int dup = 0; for (size_t j = 0; j < i; j++) if (found[j] == found[i]) dup = 1;
            if (dup) continue;
            cnt++;
            if (verbose) { printf("  support:"); for (int k = 0; k <= m; k++) if (found[i] >> k & 1) printf(" %d", k); printf("   (size %d, f = %d)\n", __builtin_popcountll(found[i]), m + 1 - __builtin_popcountll(found[i])); }
        }
    }
    printf("n=%d count=%d (balanced supports found %zu, nodes %llu)\n", n, cnt, nf, (unsigned long long)nodes);
    return 0;
}
