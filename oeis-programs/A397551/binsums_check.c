// Independent check for A397551 (different organisation from binsums.c): the subset sums are classified by their residue t modulo a
// prime P instead of by value range; each residue class is generated from the residue-grouped half-sums, sorted with qsort and the
// runs of equal values of length >= 2 are counted.  A repeated value lies in one class, so the class counts add up.
// Usage: ./binsums_check n [threads]
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <omp.h>
typedef unsigned long long u64; typedef long long ll;
#define P 8191ULL
static int cmpu(const void *a, const void *b) { u64 x = *(const u64 *)a, y = *(const u64 *)b; return (x > y) - (x < y); }
typedef struct { u64 *v; size_t n; } List;
static void group(const u64 *s, size_t N, List *L, u64 **store) {
    size_t cnt[P] = {0}; for (size_t i = 0; i < N; i++) cnt[s[i] % P]++;
    u64 *st = malloc(N * 8); size_t pos = 0;
    for (u64 r = 0; r < P; r++) { L[r].v = st + pos; L[r].n = 0; pos += cnt[r]; }
    for (size_t i = 0; i < N; i++) { List *l = &L[s[i] % P]; l->v[l->n++] = s[i]; }
    *store = st;
}
static u64 *subset_sums(const u64 *c, int k, size_t *outn) {
    size_t N = (size_t)1 << k; u64 *s = malloc(N * 8); s[0] = 0;
    for (int i = 0; i < k; i++) { size_t h = (size_t)1 << i; for (size_t j = 0; j < h; j++) s[h + j] = s[j] + c[i]; }
    *outn = N; return s;
}
int main(int argc, char **argv) {
    int n = atoi(argv[1]); if (argc > 2) omp_set_num_threads(atoi(argv[2]));
    int m = (n - 1) / 2, K = m + 1;
    u64 c[64]; for (int i = 0; i <= m; i++) { unsigned __int128 num = 1; for (int j = 0; j < i; j++) { num = num * (n - j) / (j + 1); } c[i] = (u64)num; }   // exact: C(n,i) built incrementally
    int k1 = K / 2, k2 = K - k1; size_t nx, ny; u64 *X = subset_sums(c, k1, &nx), *Y = subset_sums(c + k1, k2, &ny);
    static List LX[P], LY[P]; u64 *sx, *sy; group(X, nx, LX, &sx); group(Y, ny, LY, &sy);
    ll answer = 0, total = 0;
    #pragma omp parallel for schedule(dynamic, 8) reduction(+:answer,total)
    for (int t = 0; t < (int)P; t++) {
        size_t cap = 0; for (u64 r = 0; r < P; r++) cap += LX[r].n * LY[(t + P - r) % P].n;
        u64 *arr = malloc((cap + 1) * 8); size_t p = 0;
        for (u64 r = 0; r < P; r++) { List *a = &LX[r], *b = &LY[(t + P - r) % P]; for (size_t i = 0; i < a->n; i++) for (size_t j = 0; j < b->n; j++) arr[p++] = a->v[i] + b->v[j]; }
        qsort(arr, p, 8, cmpu);
        for (size_t i = 0; i < p;) { size_t j = i + 1; while (j < p && arr[j] == arr[i]) j++; if (j - i >= 2) answer++; i = j; }
        total += p; free(arr);
    }
    printf("n=%d: %lld   (sums %lld)\n", n, answer, total);
    return 0;
}
