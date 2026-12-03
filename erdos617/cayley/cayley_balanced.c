/* Balanced r-colourings of K_N, N = |G| = r^2, that are Cayley colourings of a group G: the colour of the edge {x,y} depends only on the
   class {g, g^-1} of g = x^-1 y.  A colouring is balanced iff every colour class has independence number <= r (every (r+1)-set then contains
   an edge of every colour).  Exact search: assign the inverse-closed classes of G\{1} to r colours (colours introduced in order),
   pruning when a colour, even with all still unassigned classes added, has an independent (r+1)-set.
   Structure used (valid for every balanced colouring that is a Cayley colouring, N = r^2): each colour has degree >= r - 1 (Caro-Wei: alpha >= N/(d+1)),
   the degrees sum to N - 1, so some colour has degree exactly r - 1, and then alpha <= r forces it to be a disjoint union of r cliques K_r
   (equality in Caro-Wei), i.e. the identity class is H \ {1} for a subgroup H of order r.  Colour 0 is therefore fixed to H \ {1}, for every
   subgroup H of order r in turn (complete), and every other colour has degree <= 2r - 2 (the other r - 1 colours have total degree r^2 - r, each >= r - 1).
   usage: ./cayley_balanced table.txt r [maxnodes]     (table file: order, then the multiplication table, identity = 0)
          maxnodes counts search nodes over all subgroups H together; the output says COMPLETE or INCOMPLETE. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <time.h>
typedef uint64_t u64;
static int N, R, K;
static int tab[64][64], inv[64];
static int cls_of[64];                 /* class index of each non-identity element */
static int cls_elems[64][2], cls_n[64];
static u64 *known, *goodbit;           /* caches over class masks (K <= 31) */
static u64 nodes, maxnodes = ~0ULL, alpha_calls;
static u64 adjc[64];

static int indep_rec(u64 cand, int need, const u64 *adj){
    if (need == 0) return 1;
    if (__builtin_popcountll(cand) < need) return 0;
    while (cand){
        int v = __builtin_ctzll(cand); cand &= cand - 1;
        if (__builtin_popcountll(cand) + 1 < need) return 0;
        if (indep_rec(cand & ~adj[v], need - 1, adj)) return 1;
    }
    return 0;
}
/* is the Cayley graph with connection set = union of the classes in mask "good" (independence number <= R)? */
static int is_good(unsigned mask){
    u64 idx = mask >> 6, bit = 1ULL << (mask & 63);
    if (known[idx] & bit) return (goodbit[idx] & bit) != 0;
    alpha_calls++;
    u64 adj[64];
    for (int x = 0; x < N; x++){
        u64 a = 0;
        for (int y = 0; y < N; y++) if (x != y){ int g = tab[inv[x]][y]; if (mask >> cls_of[g] & 1) a |= 1ULL << y; }
        adj[x] = a;
    }
    /* vertex transitive: look for an independent set of size R+1 containing vertex 0: R vertices among the non-neighbours of 0 */
    u64 cand = (((N == 64) ? ~0ULL : ((1ULL << N) - 1)) & ~adj[0]) & ~1ULL;
    int has = indep_rec(cand, R, adj);
    known[idx] |= bit; if (!has) goodbit[idx] |= bit;
    return !has;
}
static unsigned A[8];
static int deg[8];
static int free_cls[64], nfree;
static int found = 0, capdeg;
static void report(void){
    printf("FOUND balanced Cayley colouring. Colour classes (group elements):\n");
    for (int c = 0; c < R; c++){
        printf("  colour %d:", c);
        for (int i = 0; i < K; i++) if (A[c] >> i & 1) for (int e = 0; e < cls_n[i]; e++) printf(" %d", cls_elems[i][e]);
        printf("\n");
    }
    fflush(stdout);
}
static void dfs(int pos, int used, unsigned U){
    if (found) return;
    if (++nodes > maxnodes) return;
    if (pos == nfree){
        if (used != R) return;
        for (int c = 1; c < R; c++) if (!is_good(A[c])) return;
        found = 1; report(); return;
    }
    int i = free_cls[pos];
    unsigned U2 = U & ~(1u << i);
    int lim = used < R ? used + 1 : R;
    for (int c = 1; c < lim; c++){
        int nused = (c == used) ? used + 1 : used;
        if (R - nused > nfree - pos - 1) continue;
        if (deg[c] + cls_n[i] > capdeg) continue;
        A[c] |= 1u << i; deg[c] += cls_n[i];
        int ok = 1;
        for (int c2 = 1; c2 < nused && ok; c2++) if (!is_good(A[c2] | U2)) ok = 0;   /* even with every unassigned class added */
        if (ok) dfs(pos + 1, nused, U2);
        A[c] &= ~(1u << i); deg[c] -= cls_n[i];
        if (found) return;
    }
}
int main(int argc, char **argv){
    FILE *f = fopen(argv[1], "r"); R = atoi(argv[2]);
    if (argc > 3) maxnodes = strtoull(argv[3], NULL, 10);
    if (fscanf(f, "%d", &N) != 1) return 1;
    for (int i = 0; i < N; i++) for (int j = 0; j < N; j++) if (fscanf(f, "%d", &tab[i][j]) != 1) return 1;
    if (N != R * R){ printf("order %d is not r^2\n", N); return 1; }
    for (int x = 0; x < N; x++) for (int y = 0; y < N; y++) if (tab[x][y] == 0) inv[x] = y;
    for (int x = 1; x < N; x++) cls_of[x] = -1;
    K = 0;
    for (int x = 1; x < N; x++) if (cls_of[x] < 0){
        cls_of[x] = K; cls_elems[K][0] = x; cls_n[K] = 1;
        if (inv[x] != x){ cls_of[inv[x]] = K; cls_elems[K][1] = inv[x]; cls_n[K] = 2; }
        K++;
    }
    printf("group order %d, r = %d: %d inverse-closed classes\n", N, R, K); fflush(stdout);
    if (K > 31){ printf("too many classes\n"); return 1; }
    u64 words = ((u64)1 << K) / 64 + 1;
    known = calloc(words, 8); goodbit = calloc(words, 8);
    capdeg = 2 * R - 2;
    time_t t0 = time(NULL);
    unsigned full = (K == 32) ? ~0u : ((1u << K) - 1);
    /* enumerate the subgroups H of order R (as sets of elements containing 0 and closed under the product) */
    int nsub = 0, nsub_done = 0;
    int idxs[16];
    /* recursive enumeration of (R-1)-subsets of 1..N-1 by iteration */
    int k = R - 1;
    for (int i = 0; i < k; i++) idxs[i] = i + 1;
    while (1){
        u64 mask = 1;                                     /* element 0 */
        for (int i = 0; i < k; i++) mask |= 1ULL << idxs[i];
        int closed = 1;
        for (int a = 0; a < R && closed; a++){
            int ea = a == 0 ? 0 : idxs[a - 1];
            for (int b = 0; b < R; b++){
                int eb = b == 0 ? 0 : idxs[b - 1];
                if (!(mask >> tab[ea][eb] & 1)){ closed = 0; break; }
            }
        }
        if (closed){
            nsub++;
            if (!found && nodes <= maxnodes){
                memset(A, 0, sizeof A); memset(deg, 0, sizeof deg);
                unsigned hm = 0;
                for (int i = 0; i < k; i++) hm |= 1u << cls_of[idxs[i]];
                A[0] = hm;
                for (int i = 0; i < K; i++) if (hm >> i & 1) deg[0] += cls_n[i];
                nfree = 0;
                for (int i = 0; i < K; i++) if (!(hm >> i & 1)) free_cls[nfree++] = i;
                nsub_done++;
                dfs(0, 1, full & ~hm);
            }
        }
        int j = k - 1;
        while (j >= 0 && idxs[j] == N - k + j) j--;
        if (j < 0) break;
        idxs[j]++;
        for (int t = j + 1; t < k; t++) idxs[t] = idxs[t - 1] + 1;
    }
    printf("%d subgroups of order %d (%d searched): %s: nodes %llu, independence-number computations %llu, %.0f s%s\n", nsub, R, nsub_done,
           found ? "SOLUTION" : "no balanced Cayley colouring", (unsigned long long)nodes, (unsigned long long)alpha_calls, difftime(time(NULL), t0),
           nodes > maxnodes ? " (node limit reached: INCOMPLETE)" : " (complete)");
    return 0;
}
