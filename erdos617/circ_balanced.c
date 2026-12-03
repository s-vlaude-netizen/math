/* Erdos problem 617 (Erdos-Gyarfas): can K_{r^2+1} be r-coloured so that every (r+1)-set sees every colour?
   Equivalent: partition the edges of K_N (N = r^2+1) into r graphs, each with independence number <= r.
   Search among circulant colourings: Z_N, edge {x,y} coloured by the colour of the difference class min(|x-y|, N-|x-y|).
   Step 1: for every set S of difference classes decide whether Cay(Z_N, +-S) has alpha <= r ("good").
   Step 2: exact cover: partition the classes 1..floor(N/2) into r good sets.
   usage: circ_balanced r [N]   (N defaults to r*r+1; other N allow testing, e.g. N = r*r for the known balanced colourings)  */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
typedef unsigned __int128 u128;
static int N, r, M;                  /* M = number of difference classes */
static u128 adj[128];
static int alpha_limit;

static int popc(u128 x){ return __builtin_popcountll((uint64_t)x) + __builtin_popcountll((uint64_t)(x>>64)); }
static int ctz128(u128 x){ uint64_t lo=(uint64_t)x; if(lo) return __builtin_ctzll(lo); return 64+__builtin_ctzll((uint64_t)(x>>64)); }

/* is there an independent set of size > limit?  (simple branch and bound with colouring-free bound: size + remaining) */
static int found;
static void rec(u128 cand, int size){
    if(found) return;
    if(size > alpha_limit){ found = 1; return; }
    if(size + popc(cand) <= alpha_limit) return;
    while(cand){
        if(size + popc(cand) <= alpha_limit) return;
        int v = ctz128(cand);
        cand &= ~((u128)1 << v);
        rec(cand & ~adj[v], size + 1);
        if(found) return;
    }
}
static int alpha_gt(uint32_t classmask, int limit){
    /* build circulant adjacency for the chosen classes */
    for(int x=0;x<N;x++){
        u128 a = 0;
        for(int d=1; d<=N/2; d++) if(classmask >> (d-1) & 1){
            a |= (u128)1 << ((x+d)%N);
            a |= (u128)1 << (((x-d)%N+N)%N);
        }
        adj[x] = a;
    }
    alpha_limit = limit; found = 0;
    /* by symmetry vertex 0 may be assumed to be in a maximum independent set */
    rec(~adj[0] & ~((u128)1) & (((u128)1 << N) - 1), 1);
    return found;
}
static uint32_t *goodlist; static long ngood = 0;
static int degmin;
static int deg_of(uint32_t m){ int d = 0; for(int c=1;c<=N/2;c++) if(m>>(c-1)&1) d += (2*c==N) ? 1 : 2; return d; }
static long nsol = 0; static uint32_t chosen[16];
static void cover(uint32_t used, int k, long start){
    if(used == (M==32 ? 0xffffffffu : ((1u<<M)-1))){ if(k==r){ nsol++; if(nsol<=3){ printf("SOLUTION:"); for(int i=0;i<k;i++) printf(" {%x}", chosen[i]); printf("\n"); } } return; }
    if(k==r) return;
    /* lowest uncovered class must be in the next set */
    int low = 0; while(used>>low & 1) low++;
    for(long i=0;i<ngood;i++){
        uint32_t g = goodlist[i];
        if(!(g>>low & 1) || (g & used)) continue;
        chosen[k]=g; cover(used|g, k+1, 0);
    }
}
int main(int argc, char **argv){
    r = atoi(argv[1]); N = argc>2 ? atoi(argv[2]) : r*r+1;
    M = N/2;                         /* classes d = 1..N/2 */
    if(M > 31){ fprintf(stderr, "too many classes\n"); return 1; }
    int dmin = (N + r - 1)/r - 1;   /* alpha >= N/(d+1) for a d-regular graph, so d+1 >= N/r */
    printf("r=%d N=%d classes=%d; a class set needs degree >= %d\n", r, N, M, dmin);
    goodlist = malloc(sizeof(uint32_t) * (1u<<22)); 
    long tested = 0;
    for(uint32_t m=1; m < (1u<<M); m++){
        if(deg_of(m) < dmin) continue;
        tested++;
        if(!alpha_gt(m, r)){ if(ngood < (1<<22)) goodlist[ngood++] = m; }
    }
    printf("tested %ld class sets, %ld are good (alpha <= %d)\n", tested, ngood, r);
    cover(0, 0, 0);
    printf("partitions of the classes into %d good sets: %ld\n", r, nsol);
    return 0;
}
