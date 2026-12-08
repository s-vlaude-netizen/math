// A372040, parallel version of sqsum4.c (the canonical branch's oeis-programs/A372040/sqsum4.c, copied unchanged next to this file).
// The search logic (forbidden bitset F, pairwise compatibility graph, greedy colouring bound, branching in reverse colour order)
// is the same code as sqsum4.c; the only changes are
//   * the search tree is cut at depth GEN_D (default 2): the nodes above that depth are expanded by the main thread, every
//     subtree below becomes a task (F, candidate set, the first GEN_D chosen elements) that OpenMP threads take dynamically;
//   * nodes / chosen[] are thread-local, the first witness found stops all threads.
// When no witness exists the total node count is therefore identical to sqsum4's (this is the regression test:
// ./sqsum4 14 149 and ./sqsum4p 14 149 both print nodes=19221556).
// Usage: OMP_STACKSIZE=64M ./sqsum4p n K [threads] [GEN_D] [checkpoint_file]
// With a checkpoint file every finished task appends one line "index nodes"; a restart skips the tasks listed there (the task
// list is deterministic), and the final node total is the sum over all tasks, so it is the same however often the run was restarted.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <omp.h>
typedef uint64_t u64;
#define MAXW 160
#define MAXC 17
typedef struct { u64 w[MAXW]; } bs;
static int K, N, WW, CW, GEN_D = 2;
static __thread long long nodes = 0;
static __thread int chosen[64];
static int found = 0;
static int witness[64];

typedef struct { bs F; u64 cand[MAXC]; int chosen[8]; } task_t;
static task_t *tasks = NULL; static long ntasks = 0, taskcap = 0;

static inline void shr_or(bs *out, const bs *f, int y, int bound) {
    int ws = y >> 6, b = y & 63;
    int nw = (bound >> 6) + 1; if (nw > WW) nw = WW;
    for (int i = 0; i < nw; i++) {
        u64 v = f->w[i];
        int j = i + ws;
        if (j < WW) {
            u64 t = f->w[j] >> b;
            if (b && j + 1 < WW) t |= f->w[j + 1] << (64 - b);
            v |= t;
        }
        out->w[i] = v;
    }
    int lastbits = bound & 63;
    if (lastbits < 63) out->w[nw - 1] &= (2ULL << lastbits) - 1;
    for (int i = nw; i < WW; i++) out->w[i] = 0;
}
static inline void shifted_low(u64 *dst, const bs *g, int u) {      // bit x of dst = bit x+u of g, x < 64*CW
    int ws = u >> 6, b = u & 63;
    for (int i = 0; i < CW; i++) {
        int j = i + ws; u64 t = 0;
        if (j < WW) { t = g->w[j] >> b; if (b && j + 1 < WW) t |= g->w[j + 1] << (64 - b); }
        dst[i] = t;
    }
}
static void push_task(const bs *F, const u64 *cand, int depth) {
    if (ntasks == taskcap) { taskcap = taskcap ? 2 * taskcap : 1024; tasks = realloc(tasks, taskcap * sizeof(task_t)); if (!tasks) { fprintf(stderr, "alloc\n"); exit(3); } }
    task_t *T = &tasks[ntasks++];
    T->F = *F; memset(T->cand, 0, sizeof T->cand); memcpy(T->cand, cand, CW * sizeof(u64));
    for (int i = 0; i < depth && i < 8; i++) T->chosen[i] = chosen[i];
}
static void dfs(const bs *F, const u64 *cand, int depth, int gen) {
    if (gen && depth == GEN_D) { push_task(F, cand, depth); return; }
    if (__atomic_load_n(&found, __ATOMIC_RELAXED)) return;
    nodes++;
    int need = N - depth;
    int m = 0; int vert[1100]; u64 compv[1100][MAXC];
    for (int i = 0; i < CW; i++) { u64 w = cand[i]; while (w) { int b = __builtin_ctzll(w); w &= w - 1; vert[m++] = i * 64 + b; } }
    if (m < need) return;
    // pairwise compatibility sets
    for (int t = 0; t < m; t++) {
        u64 sh[MAXC]; shifted_low(sh, F, vert[t]);
        for (int i = 0; i < CW; i++) compv[t][i] = cand[i] & ~sh[i];
        compv[t][vert[t] >> 6] &= ~(1ULL << (vert[t] & 63));
    }
    int idxof[1100];                                   // position -> t   (positions <= K)
    for (int t = 0; t < m; t++) idxof[vert[t]] = t;
    // greedy colouring: classes of pairwise incompatible vertices
    int order[1100], colour[1100], no = 0;
    u64 Q[MAXC]; for (int i = 0; i < CW; i++) Q[i] = cand[i];
    int kcol = 0;
    int qleft = m;
    while (qleft > 0) {
        kcol++;
        u64 R[MAXC]; for (int i = 0; i < CW; i++) R[i] = Q[i];
        for (;;) {
            int i = 0; while (i < CW && !R[i]) i++;
            if (i == CW) break;
            int b = __builtin_ctzll(R[i]); int v = i * 64 + b; int t = idxof[v];
            Q[i] &= ~(1ULL << b); R[i] &= ~(1ULL << b); qleft--;
            for (int j = 0; j < CW; j++) R[j] &= ~compv[t][j];
            order[no] = t; colour[no] = kcol; no++;
        }
    }
    if (kcol < need) return;
    // branch in reverse colouring order
    u64 rest[MAXC]; for (int i = 0; i < CW; i++) rest[i] = cand[i];
    for (int o = no - 1; o >= 0; o--) {
        if (colour[o] < need) break;
        int t = order[o]; int y = vert[t];
        rest[y >> 6] &= ~(1ULL << (y & 63));
        chosen[depth] = y;
        if (need == 1) {
            #pragma omp critical(witness_lock)
            { if (!found) { memcpy(witness, chosen, sizeof(int) * N); __atomic_store_n(&found, 1, __ATOMIC_RELAXED); } }
            return;
        }
        u64 c2[MAXC]; int cnt = 0;
        for (int j = 0; j < CW; j++) { c2[j] = rest[j] & compv[t][j]; cnt += __builtin_popcountll(c2[j]); }
        if (cnt < need - 1) continue;
        bs G; shr_or(&G, F, y, K * need - K);
        dfs(&G, c2, depth + 1, gen);
        if (__atomic_load_n(&found, __ATOMIC_RELAXED)) return;
    }
}
int main(int argc, char **argv) {
    if (argc < 3) { fprintf(stderr, "usage: %s n K [threads] [GEN_D]\n", argv[0]); return 1; }
    N = atoi(argv[1]); K = atoi(argv[2]);
    int th = argc > 3 ? atoi(argv[3]) : omp_get_max_threads(); if (argc > 4) GEN_D = atoi(argv[4]);
    if (GEN_D < 1 || GEN_D > 7 || N <= GEN_D + 1) { fprintf(stderr, "bad GEN_D\n"); return 1; }
    omp_set_num_threads(th);
    int B0 = K * (1 + N);
    WW = (B0 >> 6) + 2; CW = (K >> 6) + 1;
    if (WW > MAXW || CW > MAXC || K >= 1100) { fprintf(stderr, "K too large\n"); return 1; }
    bs F; memset(&F, 0, sizeof F);
    for (long long s = 1; s * s <= B0; s++) F.w[(s * s) >> 6] |= 1ULL << ((s * s) & 63);
    u64 cand[MAXC]; memset(cand, 0, sizeof cand);
    for (int x = 1; x <= K; x++) if (!((F.w[x >> 6] >> (x & 63)) & 1)) cand[x >> 6] |= 1ULL << (x & 63);
    double t0 = omp_get_wtime();
    dfs(&F, cand, 0, 1);                               // expansion of the top GEN_D levels
    long long gen_nodes = nodes;
    char *tdone = calloc(ntasks, 1); long long *tnodes = calloc(ntasks, sizeof(long long));
    long ndone = 0; FILE *ck = NULL;
    if (argc > 5) {
        FILE *rf = fopen(argv[5], "r");
        if (rf) { long i; long long dn; while (fscanf(rf, "%ld %lld", &i, &dn) == 2) if (i >= 0 && i < ntasks && !tdone[i]) { tdone[i] = 1; tnodes[i] = dn; ndone++; } fclose(rf); }
        ck = fopen(argv[5], "a");
    }
    fprintf(stderr, "# %ld tasks at depth %d (top nodes %lld), %d threads, %ld tasks already done\n", ntasks, GEN_D, gen_nodes, th, ndone);
    long step = ntasks / 50 + 1, since_print = 0;
    #pragma omp parallel
    {
        #pragma omp for schedule(dynamic, 1)
        for (long i = 0; i < ntasks; i++) {
            if (tdone[i] || __atomic_load_n(&found, __ATOMIC_RELAXED)) continue;
            task_t *T = &tasks[i];
            for (int j = 0; j < GEN_D; j++) chosen[j] = T->chosen[j];
            nodes = 0;
            dfs(&T->F, T->cand, GEN_D, 0);
            if (__atomic_load_n(&found, __ATOMIC_RELAXED)) continue;     // interrupted by a witness elsewhere: not a finished task
            #pragma omp critical(ck_lock)
            {
                tdone[i] = 1; tnodes[i] = nodes; ndone++;
                if (ck) { fprintf(ck, "%ld %lld\n", i, nodes); fflush(ck); }
                if (++since_print >= step) {
                    since_print = 0; long long sofar = gen_nodes; for (long q = 0; q < ntasks; q++) sofar += tnodes[q];
                    fprintf(stderr, "# %ld/%ld tasks done, %lld nodes, %.0f s\n", ndone, ntasks, sofar, omp_get_wtime() - t0);
                }
            }
        }
    }
    long long total = gen_nodes; for (long q = 0; q < ntasks; q++) total += tnodes[q];
    printf("n=%d K=%d v4p %s nodes=%lld", N, K, found ? "EXISTS" : "none", total);
    if (found) { printf(" witness:"); for (int i = 0; i < N; i++) printf(" %d", witness[i]); }
    printf("\n");
    fprintf(stderr, "# wall %.1f s\n", omp_get_wtime() - t0);
    return 0;
}
