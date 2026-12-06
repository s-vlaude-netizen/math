// A398356: number of ways to arrange 1..2n in a circle (up to rotation and reflection) such that the product of any two adjacent entries plus 1 is prime.
// The odd entries are pairwise non-adjacent (odd*odd+1 is even and >= 4), so in a valid circle odd and even entries alternate;
// a(n) = number of Hamiltonian cycles of the bipartite graph  odd i -- even j  iff  i*j + 1 is prime  (n >= 2).
// Layered DP (path starting at the vertex 1, directed, closed at the end; every cycle is found twice):
//   odd vertices  o_i = 2i+1, i = 0..n-1 (o_0 = 1 = start);  even vertices e_j = 2j+2, j = 0..n-1.
//   t = 2m+1 (m >= 1): state (A', B, last = o_i, i >= 1), A' subset of {o_1..o_{n-1}} (bits i-1) with |A'| = m (o_i in A'), B subset of the evens, |B| = m
//   t = 2m   (m >= 1): state (A', B, last = e_j in B), |A'| = m-1, |B| = m           (A = A' u {o_0})
//   state index = (rank(A') * C(n,|B|) + rank(B)) * (number of possible last vertices) + position of the last vertex inside A' (resp. B)
//   pull-style transitions (each state is written once), OpenMP over the A'-ranks.
// 32-bit variant: the counters are residues modulo HAM_MOD (environment variable; 0 or unset = modulo 2^32); prints the DIRECTED cycle count (2 a(n)) modulo that number.
// Usage: ./hamcyc32 n [threads]     prints  n  modulus  (2 a(n)) mod modulus
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <immintrin.h>
#include <omp.h>
typedef uint64_t u64; typedef uint32_t u32;
static int n;
static u32 adjO[32], adjE[32];            // adjO[i]: mask over evens j; adjE[j]: mask over odds i (bit i, including i = 0)
static u32 *rankM, *rankB;                // rank of a mask within its popcount class (A': masks over n-1 bits, B: masks over n bits)
static u32 *unrank[2][33];                // unrank[0][k][r] = r-th mask with popcount k over n-1 bits ; unrank[1] over n bits
static u64 binom[40][40];
static int is_prime(u64 m) { if (m < 2) return 0; for (u64 d = 2; d * d <= m; d++) if (m % d == 0) return 0; return 1; }
static inline int posof(u32 mask, int bit) { return __builtin_popcount(mask & ((1u << bit) - 1)); }
static inline int selectbit(u32 mask, int pos) { return __builtin_ctz(_pdep_u32(1u << pos, mask)); }
int main(int argc, char **argv) {
    n = atoi(argv[1]); int th = argc > 2 ? atoi(argv[2]) : 1; omp_set_num_threads(th);
    if (n < 2 || n > 17) { fprintf(stderr, "n out of range\n"); return 1; }
    for (int i = 0; i < 40; i++) { binom[i][0] = 1; for (int j = 1; j <= i; j++) binom[i][j] = binom[i - 1][j - 1] + (j <= i - 1 ? binom[i - 1][j] : 0); }
    // optional relabelling (consistency test): HAM_SEED=s permutes the odd and the even vertices (the start vertex becomes a random odd vertex)
    int pO[32], pE[32]; for (int i = 0; i < n; i++) { pO[i] = i; pE[i] = i; }
    if (getenv("HAM_SEED")) {
        u64 st = strtoull(getenv("HAM_SEED"), 0, 10) * 0x9E3779B97F4A7C15ULL + 12345;
        for (int i = n - 1; i > 0; i--) { st ^= st << 13; st ^= st >> 7; st ^= st << 17; int j = st % (i + 1); int t = pO[i]; pO[i] = pO[j]; pO[j] = t; }
        for (int i = n - 1; i > 0; i--) { st ^= st << 13; st ^= st >> 7; st ^= st << 17; int j = st % (i + 1); int t = pE[i]; pE[i] = pE[j]; pE[j] = t; }
        fprintf(stderr, "# relabelled; start vertex = %d\n", 2 * pO[0] + 1);
    }
    for (int i = 0; i < n; i++) for (int j = 0; j < n; j++) if (is_prime((u64)(2 * pO[i] + 1) * (2 * pE[j] + 2) + 1)) { adjO[i] |= 1u << j; adjE[j] |= 1u << i; }
    // ranks
    rankM = malloc(sizeof(u32) << (n - 1)); rankB = malloc(sizeof(u32) << n);
    for (int t = 0; t < 2; t++) for (int k = 0; k <= 32; k++) unrank[t][k] = NULL;
    for (int t = 0; t < 2; t++) {
        int bits = t == 0 ? n - 1 : n; u32 *rk = t == 0 ? rankM : rankB;
        u64 cnt[33] = {0};
        for (int k = 0; k <= bits; k++) unrank[t][k] = malloc(sizeof(u32) * (binom[bits][k] + 1));
        for (u32 m = 0; m < (1u << bits); m++) { int k = __builtin_popcount(m); rk[m] = (u32)cnt[k]; unrank[t][k][cnt[k]++] = m; }
    }
    // layer t = 1: only the start
    u64 MODV = getenv("HAM_MOD") ? strtoull(getenv("HAM_MOD"), 0, 10) : 0;
    u32 *cur = malloc(sizeof(u32)); cur[0] = 1; int curt = 1;
    for (int t = 2; t <= 2 * n; t++) {
        int m = t / 2; int odd = t & 1;                 // new state: t = 2m (even-ending) or 2m+1 (odd-ending)
        int ka = odd ? m : m - 1, kb = m;               // |A'|, |B|
        int slots = odd ? ka : kb;                      // number of possible last vertices (positions)
        if (odd && m >= n) break;                       // t = 2n-1 max for odd layers (m <= n-1)
        u64 na = binom[n - 1][ka], nb = binom[n][kb];
        u64 size = na * nb * (u64)slots;
        u32 *nxt = calloc(size, sizeof(u32));
        if (!nxt) { fprintf(stderr, "alloc failed %llu\n", (unsigned long long)size); return 3; }
        // previous layer geometry
        int pm = (t - 1) / 2; int podd = (t - 1) & 1;   // t-1 = 2pm+1 (podd) or 2pm
        int pka = podd ? pm : pm - 1, pkb = pm; int pslots = podd ? pka : pkb;
        u64 pnb = binom[n][pkb];
        #pragma omp parallel for schedule(dynamic, 1)
        for (u64 ra = 0; ra < na; ra++) {
            u32 Ap = unrank[0][ka][ra];
            for (u64 rb = 0; rb < nb; rb++) {
                u32 B = unrank[1][kb][rb];
                u64 base = (ra * nb + rb) * (u64)slots;
                for (int s = 0; s < slots; s++) {
                    u64 val = 0;
                    if (odd) {
                        // last = o_i, i-1 = s-th bit of A'; predecessors: even-ending (t-1 = 2m) with A'' = A' \ {i-1}, B, last e_j (j in B, edge)
                        int bit = selectbit(Ap, s); int i = bit + 1;
                        u32 Aprev = Ap & ~(1u << bit);
                        u64 rap = rankM[Aprev];
                        u32 cand = B & adjO[i];
                        while (cand) {
                            int j = __builtin_ctz(cand); cand &= cand - 1;
                            u64 pidx = (rap * pnb + rankB[B]) * (u64)pslots + posof(B, j);
                            val += cur[pidx];
                        }
                    } else {
                        // last = e_j (j = s-th bit of B); predecessors: odd-ending (t-1 = 2m-1) with A', B \ {j}, last o_i in A' (i >= 1) with edge, or the start (m = 1)
                        int j = selectbit(B, s);
                        u32 Bprev = B & ~(1u << j);
                        if (m == 1) {
                            if (adjO[0] >> j & 1) val = cur[0];
                        } else {
                            u64 rap = rankM[Ap], rbp = rankB[Bprev];
                            u32 cand = Ap & (adjE[j] >> 1);
                            while (cand) {
                                int bit = __builtin_ctz(cand); cand &= cand - 1;
                                u64 pidx = (rap * pnb + rbp) * (u64)pslots + posof(Ap, bit);
                                val += cur[pidx];
                            }
                        }
                    }
                    nxt[base + s] = MODV ? (u32)(val % MODV) : (u32)val;
                }
            }
        }
        free(cur); cur = nxt; curt = t;
        if (getenv("HAM_VERBOSE")) fprintf(stderr, "# layer t=%d states=%llu\n", t, (unsigned long long)size);
    }
    // final layer t = 2n: A' = all (n-1 bits), B = all; state index = (0*1 + 0)*n + pos ; close the cycle with an edge e_j -- o_0
    u64 dir = 0;
    for (int j = 0; j < n; j++) if (adjO[0] >> j & 1) dir += cur[j];   // B = all evens: position of e_j is j
    dir = MODV ? dir % MODV : (dir & 0xffffffffULL);
    printf("%d %llu %llu\n", n, (unsigned long long)(MODV ? MODV : 4294967296ULL), (unsigned long long)dir);
    return 0;
}
