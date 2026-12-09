// A259544 (arithmetic means): least k such that {0..k} contains an n-subset X (with 0 and k in X) such that all nonempty
// subsets of X have pairwise distinct arithmetic means (a(n) = k+1 in OEIS indexing).
// DFS over X = {0 = x0 < x1 < ... < x_{n-1} = k}.  Exact existence test for given n, k.
// Variance of Y (|Y| = m, sums S1 = sum y, S2 = sum y^2) is (m*S2 - S1^2)/m^2; key = (m*S2 - S1^2) * (L/m)^2 with L = lcm(1..n).
// Usage: ./var n k [R M]     (R,M: only first-level choices x1 with index % M == R)
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
typedef int64_t i64; typedef uint64_t u64;
static int n, k, L;
static i64 Lsq[40];            // (L/m)^2
static int maxsub;             // 2^n
static int *sm; static i64 *s1, *s2;   // stored subsets (nonempty), arrays of size 2^n
static int nsub = 0;
#define HB 22
static u64 *tab; static u64 hmask = (1ULL << HB) - 1;   // open addressing, key+1 stored (0 = empty)
static u64 *undo; static int nundo = 0;
static long long nodes = 0; static int found = 0;
static int chosen[40];
static int lb[40];   // lb[m] = proved minimum length of a valid m-set (a(m)); lb[1]=0 ...
static unsigned char used[4096];  // used[d] = 1 if difference d already occurs among chosen elements
static int split_r = 0, split_m = 1;

static inline u64 hh(u64 x) { x ^= x >> 33; x *= 0xff51afd7ed558ccdULL; x ^= x >> 33; x *= 0xc4ceb9fe1a85ec53ULL; x ^= x >> 33; return x; }
static inline int ins(u64 key) {          // returns 1 if inserted, 0 if already present
    u64 p = hh(key) & hmask;
    while (tab[p]) { if (tab[p] == key + 1) return 0; p = (p + 1) & hmask; }
    tab[p] = key + 1; undo[nundo++] = p; return 1;
}
static inline void rollback(int to) { while (nundo > to) tab[undo[--nundo]] = 0; }

// try to add element x: all new subsets Y+{x} (Y nonempty existing subset) must have new variance keys.
// On success returns 1 and leaves keys inserted and the new subsets appended; caller must rollback/truncate.
static inline int add_elem(int x) {
    int n0 = nsub, u0 = nundo;
    for (int i = 0; i < n0; i++) {
        int m = sm[i] + 1; i64 a = s1[i] + x, b = s2[i] + (i64)x * x;
        u64 key = (u64)a * (u64)(L / m); (void)b;
        if (!ins(key)) { rollback(u0); nsub = n0; return 0; }
        sm[nsub] = m; s1[nsub] = a; s2[nsub] = b; nsub++;
    }
    // the singleton {x}: its mean x must differ from the mean of every other subset
    if (!ins((u64)x * (u64)L)) { rollback(u0); nsub = n0; return 0; }
    sm[nsub] = 1; s1[nsub] = x; s2[nsub] = (i64)x * x; nsub++;
    return 1;
}
static void dfs(int last, int depth) {      // depth = number of elements chosen so far (including 0 and k)
    nodes++;
    if (depth == n) { found = 1; return; }
    int need = n - depth;                    // elements still to choose (all in (last, k) ; x_{n-1}=k already chosen)
    int idx = 0;
    for (int x = last + 1; x < k && !found; x++) {
        // marks x, (need-1 more new), k  form a valid (need+1)-set: length >= lb[need+1]
        if (k - x < lb[need + 1]) break;
        // marks 0, x1, ..., x  (depth-1 earlier ones except k, plus x) form a valid depth-set: length x >= lb[depth]
        if (x < lb[depth]) continue;
        if (depth == 2) { if ((idx++ % split_m) != split_r) continue; }
        // cheap Golomb pre-check (two-element subsets have variance (b-a)^2/4, so all differences must be distinct)
        int bad = 0;
        for (int i = 0; i < depth; i++) { int d = x - chosen[i]; if (d < 0) d = -d; if (used[d]) { bad = 1; break; } }
        if (bad) continue;
        int n0 = nsub, u0 = nundo;
        if (!add_elem(x)) continue;
        for (int i = 0; i < depth; i++) { int d = x - chosen[i]; if (d < 0) d = -d; used[d] = 1; }
        chosen[depth] = x;
        if (depth + 1 == n && chosen[2] > k - x) { /* mirror image is enumerated */ for (int i = 0; i < depth; i++) { int d = x - chosen[i]; if (d < 0) d = -d; used[d] = 0; } nsub = n0; rollback(u0); continue; }
        dfs(x, depth + 1);
        for (int i = 0; i < depth; i++) { int d = x - chosen[i]; if (d < 0) d = -d; used[d] = 0; }
        nsub = n0; rollback(u0);
    }
}
int main(int argc, char **argv) {
    n = atoi(argv[1]); k = atoi(argv[2]);
    if (argc > 4 && argv[3][0] != 'l') { split_r = atoi(argv[3]); split_m = atoi(argv[4]); }
    L = 1; for (int m = 2; m <= n; m++) { int g = L, h = m; while (h) { int t = g % h; g = h; h = t; } L = L / g * m; }
    for (int m = 1; m <= n; m++) Lsq[m] = (i64)(L / m) * (L / m);
    { static const int known[] = {0, 0, 1, 3, 6, 15, 31, 74, 168, 395, 0};   // lb[1..9] = a(1..9) - 1 (OEIS A259544 minus 1)
      for (int m = 0; m < 40; m++) lb[m] = 0;
      for (int m = 1; m <= 9; m++) lb[m] = known[m];
      for (int i = 3; i < argc; i++) if (!strncmp(argv[i], "lb10=", 5)) lb[10] = atoi(argv[i] + 5); }
    maxsub = 1 << n;
    sm = malloc(sizeof(int) * maxsub); s1 = malloc(sizeof(i64) * maxsub); s2 = malloc(sizeof(i64) * maxsub);
    tab = calloc(1ULL << HB, sizeof(u64)); undo = malloc(sizeof(u64) * maxsub);
    // start with X = {0, k}: subsets {0}, {k}, {0,k}
    if (n == 1) { printf("n=1 k=%d trivially EXISTS (X={0})\n", k); return 0; }
    sm[0] = 1; s1[0] = 0; s2[0] = 0; nsub = 1; ins(0);
    if (!add_elem(k)) { printf("n=%d k=%d none (even {0,k} fails)\n", n, k); return 0; }
    chosen[0] = 0; chosen[1] = k; used[k] = 1;
    // after {0,k}: nsub = 3 ; subsets are {0},{0,k},{k}
    dfs(0, 2);
    printf("n=%d k=%d %s nodes=%lld", n, k, found ? "EXISTS" : "none", nodes);
    if (found) { printf(" witness: 0"); for (int i = 2; i < n; i++) printf(" %d", chosen[i]); printf(" %d", k); }
    printf("\n");
    return 0;
}
