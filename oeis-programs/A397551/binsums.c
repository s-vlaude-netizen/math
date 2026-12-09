// A397551: a(n) = number of subset-sum values sigma of {binomial(n,0), ..., binomial(n,m)}, m = floor((n-1)/2), that have at least two
// distinct representations (as sums over different subsets of the index set).
// Method: meet in the middle.  The subsets of the m+1 numbers are split into two halves (sums X over the first half, Y over the second);
// the value range is cut into buckets; for each bucket and each x in X the y with x+y in the bucket form a contiguous window of the
// sorted array Y, so the sums of a bucket are generated without enumerating all subsets again.  Each bucket is sorted and runs of
// equal values of length >= 2 are counted (one per distinct value).
// Usage: ./binsums n [maxbucket_millions] [threads]    (n <= 64: all sums fit in 64 bits)
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <omp.h>
typedef unsigned long long u64; typedef long long ll;
static int cmpu(const void *a, const void *b) { u64 x = *(const u64 *)a, y = *(const u64 *)b; return (x > y) - (x < y); }
static void radix_sort(u64 *a, u64 *tmp, size_t n) {
    for (int pass = 0; pass < 8; pass++) {
        size_t cnt[256] = {0}; int sh = pass * 8;
        for (size_t i = 0; i < n; i++) cnt[(a[i] >> sh) & 255]++;
        size_t pos = 0; size_t start[256];
        for (int b = 0; b < 256; b++) { start[b] = pos; pos += cnt[b]; }
        for (size_t i = 0; i < n; i++) tmp[start[(a[i] >> sh) & 255]++] = a[i];
        u64 *t = a; (void)t; memcpy(a, tmp, n * sizeof(u64));
    }
}
static u64 *subset_sums(const u64 *c, int k, size_t *outn) {
    size_t N = (size_t)1 << k; u64 *s = malloc(N * sizeof(u64)); s[0] = 0;
    for (int i = 0; i < k; i++) { size_t h = (size_t)1 << i; for (size_t j = 0; j < h; j++) s[h + j] = s[j] + c[i]; }
    *outn = N; return s;
}
int main(int argc, char **argv) {
    int n = atoi(argv[1]); double maxb = argc > 2 ? atof(argv[2]) * 1e6 : 1.2e8; int nth = argc > 3 ? atoi(argv[3]) : 2;
    omp_set_num_threads(nth);
    int m = (n - 1) / 2; if (n == 0) { printf("n=0: 0\n"); return 0; }
    int K = m + 1;                                              // numbers C(n,0..m)
    u64 c[64]; { u64 cur = 1; for (int i = 0; i <= m; i++) { c[i] = cur; cur = (unsigned __int128)cur * (n - i) / (i + 1); } }
    unsigned __int128 tot = 0; for (int i = 0; i < K; i++) tot += c[i];
    if (tot >> 64) { fprintf(stderr, "sums exceed 64 bits for n=%d\n", n); return 1; }
    int k1 = K / 2, k2 = K - k1;
    size_t nx, ny; u64 *X = subset_sums(c, k1, &nx), *Y = subset_sums(c + k1, k2, &ny);
    qsort(X, nx, 8, cmpu); qsort(Y, ny, 8, cmpu);
    double total_sums = (double)nx * (double)ny;
    // bucket boundaries from random samples of the sums
    int B = (int)(total_sums / maxb) + 1; if (B < 1) B = 1;
    u64 *bound = malloc(sizeof(u64) * (B + 1));
    { size_t S = 1 << 20; u64 *smp = malloc(S * 8); u64 seed = 88172645463325252ULL;
      for (size_t i = 0; i < S; i++) { seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17; size_t a = seed % nx; seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17; size_t b = seed % ny; smp[i] = X[a] + Y[b]; }
      qsort(smp, S, 8, cmpu); bound[0] = 0; for (int b = 1; b < B; b++) bound[b] = smp[(size_t)((double)b / B * S)]; bound[B] = ~0ULL; free(smp); }
    // slightly tighter capacity: expected bucket size * 1.5 + slack; re-split if exceeded
    ll answer = 0; ll maxload = 0; ll numsums = 0;
    #pragma omp parallel for schedule(dynamic, 1) reduction(+:answer,numsums)
    for (int b = 0; b < B; b++) {
        u64 lo = bound[b], hi = bound[b + 1];                  // [lo, hi)  (last bucket: hi = 2^64-1 > any sum)
        size_t cnt = 0;
        // pass 1: count
        size_t jlo = ny, jhi = ny;                              // window [jlo, jhi) of Y for x: lo <= x+y < hi ; as x grows the window moves down
        // process x in increasing order -> window slides to smaller indices
        { size_t a = ny, e = ny;                                // a = first y with x+y >= lo, e = first y with x+y >= hi
          for (size_t i = 0; i < nx; i++) { u64 x = X[i]; while (a > 0 && (lo <= x || Y[a - 1] >= lo - x)) a--; while (e > 0 && (hi <= x || Y[e - 1] >= hi - x)) e--; if (e > a) cnt += e - a; } }
        (void)jlo; (void)jhi;
        u64 *arr = malloc((cnt + 1) * 8), *tmp = malloc((cnt + 1) * 8); size_t p = 0;
        { size_t a = ny, e = ny;
          for (size_t i = 0; i < nx; i++) { u64 x = X[i]; while (a > 0 && (lo <= x || Y[a - 1] >= lo - x)) a--; while (e > 0 && (hi <= x || Y[e - 1] >= hi - x)) e--; for (size_t j = a; j < e; j++) arr[p++] = x + Y[j]; } }
        radix_sort(arr, tmp, cnt);
        ll rep = 0; for (size_t i = 0; i < cnt;) { size_t j = i + 1; while (j < cnt && arr[j] == arr[i]) j++; if (j - i >= 2) rep++; i = j; }
        answer += rep; numsums += cnt; free(arr); free(tmp);
    }
    printf("n=%d: %lld   (subsets enumerated: %lld = 2^%d, buckets %d)\n", n, answer, numsums, K, B);
    return 0;
}
