// A260873 independent check (definition-level, direct scan; no sieve formulas).
// Given a valid prefix T = {t_1<...<t_n} (all nonempty subsets have distinct means) and a bound U, test every candidate
// k in (t_n, U] by the definition: T u {k} is valid iff the 2^(n+1)-1 nonempty subset means are pairwise distinct.
// Means are compared exactly as integers  key = S * (L/m),  L = lcm(1..n+1).
// Step 1 (fast reject): if some mean of Y u {k} (Y subset of T, incl. empty) equals a mean of a nonempty W subset of T -> k is invalid.
// Step 2 (full check, run for each k that survived step 1): sort all keys of the subsets Y u {k} and look for duplicates.
// Usage: ./lexmean_scan U t1 ... tn     prints survivors in increasing order with the verdict of the full check and
//                                       the number of candidates rejected in step 1.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <omp.h>
typedef long long ll; typedef unsigned long long ull;
static int n; static ll t[40]; static ll L;
static ll *sumY; static int *popc;
static ull *HT; static ull HM;
static inline ull hsh(ull x) { x ^= x >> 33; x *= 0xff51afd7ed558ccdULL; x ^= x >> 33; x *= 0xc4ceb9fe1a85ec53ULL; x ^= x >> 33; return x; }
static void hins(ull k) { ull h = hsh(k) & HM; while (HT[h]) { if (HT[h] == k) { fprintf(stderr, "prefix invalid: duplicate mean\n"); exit(2); } h = (h + 1) & HM; } HT[h] = k; }
static inline int hhas(ull k) { ull h = hsh(k) & HM; while (HT[h]) { if (HT[h] == k) return 1; h = (h + 1) & HM; } return 0; }
static int cmpu(const void *a, const void *b) { ull x = *(const ull *)a, y = *(const ull *)b; return (x > y) - (x < y); }
static ll gcdll(ll a, ll b) { while (b) { ll r = a % b; a = b; b = r; } return a; }

static int full_valid(ll k, ull *buf) {         // 1 iff T u {k} valid (given T valid)
    ll N = 1LL << n;
    for (ll m = 0; m < N; m++) buf[m] = (ull)(sumY[m] + k) * (ull)(L / (popc[m] + 1));
    for (ll m = 0; m < N; m++) if (hhas(buf[m])) return 0;
    qsort(buf, N, sizeof(ull), cmpu);
    for (ll m = 1; m < N; m++) if (buf[m] == buf[m - 1]) return 0;
    return 1;
}
int main(int argc, char **argv) {
    ll U = atoll(argv[1]); n = argc - 2;
    for (int i = 0; i < n; i++) t[i] = atoll(argv[2 + i]);
    L = 1; for (int i = 2; i <= n + 1; i++) L = L / gcdll(L, i) * i;
    ll N = 1LL << n;
    sumY = malloc(sizeof(ll) * N); popc = malloc(sizeof(int) * N);
    sumY[0] = 0; popc[0] = 0;
    for (ll m = 1; m < N; m++) { int lb = __builtin_ctzll(m); sumY[m] = sumY[m & (m - 1)] + t[lb]; popc[m] = __builtin_popcountll(m); }
    ull hs = 1; while (hs < (ull)N * 4) hs <<= 1; HM = hs - 1; HT = calloc(hs, sizeof(ull));
    for (ll m = 1; m < N; m++) hins((ull)sumY[m] * (ull)(L / popc[m]));
    // permutation of subset order (odd multiplier) so that probes are spread over subset sizes
    ull P = 0x9E3779B97F4A7C15ULL | 1; ull MASK = (ull)N - 1;
    ll tn = t[n - 1];
    ll nc = U - tn; ll *surv = malloc(sizeof(ll) * 1000000); ll ns = 0; ll rejected = 0; ull probes = 0;
    #pragma omp parallel for schedule(dynamic, 4096) reduction(+:rejected,probes)
    for (ll c = 0; c < nc; c++) {
        ll k = tn + 1 + c; int hit = 0; ull idx = 0; ull pr = 0;
        for (ll i = 0; i < N; i++) {
            ull m = ((ull)i * P) & MASK; pr++;
            ull key = (ull)(sumY[m] + k) * (ull)(L / (popc[m] + 1));
            if (hhas(key)) { hit = 1; break; }
        }
        (void)idx; probes += pr;
        if (hit) rejected++;
        else {
            #pragma omp critical
            { if (ns < 1000000) surv[ns] = k; ns++; }
        }
    }
    printf("candidates (%lld,%lld]: %lld, rejected in step 1: %lld, survivors: %lld, avg probes/candidate %.1f\n",
           tn, U, nc, rejected, ns, (double)probes / (double)(nc ? nc : 1));
    // sort survivors, run the full check
    for (ll i = 1; i < ns && i < 1000000; i++) { ll v = surv[i]; ll j = i - 1; while (j >= 0 && surv[j] > v) { surv[j + 1] = surv[j]; j--; } surv[j + 1] = v; }
    ull *buf = malloc(sizeof(ull) * N);
    ll ninv = 0, nval = 0;
    for (ll i = 0; i < ns && i < 1000000; i++) {
        int v = full_valid(surv[i], buf);
        if (v) { nval++; printf("survivor %lld: full check -> VALID\n", surv[i]); fflush(stdout); } else ninv++;
    }
    printf("full check: %lld survivors invalid (type-C collision), %lld valid\n", ninv, nval);
    return 0;
}
