/* Enumerate independent (r+1)-sets of every colour class of an edge colouring of K_N (N <= 64), in a random vertex order, at most maxper per colour.
   Shared library for cegar_sat.py (ctypes).  col is N*N bytes (colour of {u,v}; diagonal ignored).
   Returns the number of (set, colour) pairs written: out_mask[i] = bitmask of the set, out_col[i] = colour. */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
typedef uint64_t u64;
static u64 rng_s;
static inline u64 rnd(void){ rng_s ^= rng_s << 13; rng_s ^= rng_s >> 7; rng_s ^= rng_s << 17; return rng_s; }
static int N_, need_, cap_, cnt_;
static u64 *om_; int *oc_; int cur_c_;
static u64 adj_[64];
static void rec(u64 cand, int depth, u64 chosen){
    if (cnt_ >= cap_) return;
    if (depth == need_){ om_[cnt_] = chosen; oc_[cnt_] = cur_c_; cnt_++; return; }
    if (__builtin_popcountll(cand) < need_ - depth) return;
    while (cand && cnt_ < cap_){
        int v = __builtin_ctzll(cand); cand &= cand - 1;
        if (__builtin_popcountll(cand) + 1 < need_ - depth) return;
        rec(cand & ~adj_[v], depth + 1, chosen | (1ULL << v));
    }
}
int find_violations(int N, int r, const unsigned char *col, int ncol, int maxper, u64 seed, u64 *out_mask, int *out_col){
    rng_s = seed * 0x9E3779B97F4A7C15ULL + 88172645463325252ULL;
    N_ = N; need_ = r + 1; om_ = out_mask; oc_ = out_col;
    int total = 0;
    int perm[64];
    for (int c = 0; c < ncol; c++){
        for (int i = 0; i < N; i++) perm[i] = i;
        for (int i = N - 1; i > 0; i--){ int j = rnd() % (i + 1); int t = perm[i]; perm[i] = perm[j]; perm[j] = t; }
        /* relabel vertices by the random permutation: new label i = old vertex perm[i] */
        int pos[64]; for (int i = 0; i < N; i++) pos[perm[i]] = i;
        for (int i = 0; i < N; i++) adj_[i] = 0;
        for (int u = 0; u < N; u++) for (int v = u + 1; v < N; v++) if (col[u * N + v] == c){ adj_[pos[u]] |= 1ULL << pos[v]; adj_[pos[v]] |= 1ULL << pos[u]; }
        cnt_ = 0; cap_ = maxper; cur_c_ = c;
        u64 *base = om_ + total; int *cb = oc_ + total;
        u64 *save_om = om_; int *save_oc = oc_; om_ = base; oc_ = cb;
        u64 all = (N == 64) ? ~0ULL : ((1ULL << N) - 1);
        rec(all, 0, 0);
        om_ = save_om; oc_ = save_oc;
        for (int i = 0; i < cnt_; i++){          /* map the set back to the original labels */
            u64 m = base[i], o = 0;
            while (m){ int b = __builtin_ctzll(m); m &= m - 1; o |= 1ULL << perm[b]; }
            base[i] = o;
        }
        total += cnt_;
    }
    return total;
}
