// A401472: all multiplicative relations prod(B) = prod(C) among {2..N} with B, C disjoint and |B|, |C| <= K; prints the union B u C
// (a dependent set) one per line, sorted ints, duplicates removed.  Usage: ./allcirc N K
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
typedef uint64_t u64; typedef uint32_t u32;
typedef struct { u64 prod; u32 pack; u32 sz; } ent;
static int cmpe(const void *a, const void *b) { const ent *x = a, *y = b; return (x->prod > y->prod) - (x->prod < y->prod); }
typedef struct { u64 lo, hi; } msk;
static int cmpm(const void *a, const void *b) { const msk *x = a, *y = b; if (x->hi != y->hi) return x->hi < y->hi ? -1 : 1; return (x->lo > y->lo) - (x->lo < y->lo); }
int main(int argc, char **argv) {
    int N = atoi(argv[1]), K = atoi(argv[2]);
    size_t cap = 1 << 20, ne = 0; ent *E = malloc(cap * sizeof(ent));
    #define ADD(p, pk, s) do { if (ne == cap) { cap *= 2; E = realloc(E, cap * sizeof(ent)); } E[ne].prod = (p); E[ne].pack = (pk); E[ne].sz = (s); ne++; } while (0)
    for (int a = 2; a <= N; a++) {
        ADD(a, a, 1);
        if (K >= 2) for (int b = a + 1; b <= N; b++) {
            ADD((u64)a * b, a | b << 8, 2);
            if (K >= 3) for (int c = b + 1; c <= N; c++) {
                ADD((u64)a * b * c, a | b << 8 | c << 16, 3);
                if (K >= 4) for (int d = c + 1; d <= N; d++) ADD((u64)a * b * c * d, a | b << 8 | c << 16 | (u32)d << 24, 4);
            }
        }
    }
    qsort(E, ne, sizeof(ent), cmpe);
    size_t mcap = 1 << 20, nm = 0; msk *M = malloc(mcap * sizeof(msk));
    for (size_t i = 0; i < ne; ) {
        size_t j = i; while (j < ne && E[j].prod == E[i].prod) j++;
        for (size_t x = i; x < j; x++) for (size_t y = x + 1; y < j; y++) {
            msk mx = {0, 0}, my = {0, 0};
            for (u32 s = 0; s < E[x].sz; s++) { int v = (E[x].pack >> (8 * s)) & 255; if (v < 64) mx.lo |= 1ULL << v; else mx.hi |= 1ULL << (v - 64); }
            for (u32 s = 0; s < E[y].sz; s++) { int v = (E[y].pack >> (8 * s)) & 255; if (v < 64) my.lo |= 1ULL << v; else my.hi |= 1ULL << (v - 64); }
            if ((mx.lo & my.lo) || (mx.hi & my.hi)) continue;                 // not disjoint: covered by a smaller relation
            if (nm == mcap) { mcap *= 2; M = realloc(M, mcap * sizeof(msk)); }
            M[nm].lo = mx.lo | my.lo; M[nm].hi = mx.hi | my.hi; nm++;
        }
        i = j;
    }
    qsort(M, nm, sizeof(msk), cmpm);
    size_t cnt = 0;
    for (size_t i = 0; i < nm; i++) {
        if (i && M[i].lo == M[i - 1].lo && M[i].hi == M[i - 1].hi) continue;
        cnt++;
        int first = 1;
        for (int v = 2; v <= N; v++) { int on = v < 64 ? (M[i].lo >> v) & 1 : (M[i].hi >> (v - 64)) & 1; if (on) { printf(first ? "%d" : " %d", v); first = 0; } }
        printf("\n");
    }
    fprintf(stderr, "N=%d K=%d: %zu subsets, %zu relations, %zu distinct dependent sets\n", N, K, ne, nm, cnt);
    return 0;
}
