// A382381: lexicographically earliest sequence of distinct positive integers such that any two subsets with at least two
// terms have distinct variances.  Direct scan for the next term (definition-level, exact integer arithmetic).
// Given a valid prefix T = {t_1 < ... < t_n} and a bound U, every candidate k in (t_n, U] is tested:
//   step 1 (fast reject): some subset Y u {k} (Y a nonempty subset of T) has the same variance as a subset of T with >= 2 elements;
//   step 2 (full check, only for survivors of step 1): the variances of all Y u {k} (Y nonempty) are pairwise distinct.
// Variance of X (m = |X| elements, S1 = sum, S2 = sum of squares) is (m*S2 - S1^2)/m^2; keys are compared exactly as the
// 128-bit integers (m*S2 - S1^2) * (L/m)^2 with L = lcm(1..n+1).
// Usage: ./varscan U t1 ... tn    prints a summary and every survivor that passes the full check ("VALID").
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <omp.h>
typedef unsigned long long u64; typedef long long ll; typedef unsigned __int128 u128;
static int n; static ll t[40]; static ll L;
static ll *S1a, *S2a; static unsigned char *pc;
static u128 *HT; static u64 HM;
static inline u64 hsh(u128 x) { u64 a = (u64)x, b = (u64)(x >> 64); a ^= b * 0x9E3779B97F4A7C15ULL; a ^= a >> 33; a *= 0xff51afd7ed558ccdULL; a ^= a >> 33; a *= 0xc4ceb9fe1a85ec53ULL; a ^= a >> 33; return a; }
static int hins(u128 k) { u64 h = hsh(k) & HM; while (HT[h]) { if (HT[h] == k) return 0; h = (h + 1) & HM; } HT[h] = k; return 1; }
static inline int hhas(u128 k) { u64 h = hsh(k) & HM; while (HT[h]) { if (HT[h] == k) return 1; h = (h + 1) & HM; } return 0; }
static int cmp128(const void *a, const void *b) { u128 x = *(const u128 *)a, y = *(const u128 *)b; return (x > y) - (x < y); }
static ll gcdll(ll a, ll b) { while (b) { ll r = a % b; a = b; b = r; } return a; }



static u128 LM2[64];
static int full_valid(ll k, u128 *buf) {
    ll N = 1LL << n; ll c = 0;
    for (ll m = 1; m < N; m++) {
        ll s = pc[m] + 1; ll S1 = S1a[m] + k, S2 = S2a[m] + k * k;
        buf[c] = (u128)(s * S2 - S1 * S1) * LM2[s]; if (hhas(buf[c])) return 0; c++;
    }
    qsort(buf, c, sizeof(u128), cmp128);
    for (ll i = 1; i < c; i++) if (buf[i] == buf[i - 1]) return 0;
    return 1;
}
int main(int argc, char **argv) {
    ll U = atoll(argv[1]); n = argc - 2;
    for (int i = 0; i < n; i++) t[i] = atoll(argv[2 + i]);
    L = 1; for (int i = 2; i <= n + 1; i++) L = L / gcdll(L, i) * i;
    for (int m = 1; m <= n + 1; m++) LM2[m] = (u128)(L / m) * (u128)(L / m);
    ll N = 1LL << n;
    S1a = malloc(sizeof(ll) * N); S2a = malloc(sizeof(ll) * N); pc = malloc(N);
    S1a[0] = 0; S2a[0] = 0; pc[0] = 0;
    for (ll m = 1; m < N; m++) { int lb = __builtin_ctzll(m); S1a[m] = S1a[m & (m - 1)] + t[lb]; S2a[m] = S2a[m & (m - 1)] + t[lb] * t[lb]; pc[m] = __builtin_popcountll(m); }
    u64 hs = 1; while (hs < (u64)N * 3) hs <<= 1; HM = hs - 1; HT = calloc(hs, sizeof(u128));
    for (ll m = 1; m < N; m++) if (pc[m] >= 2) { u128 key = (u128)(pc[m] * S2a[m] - S1a[m] * S1a[m]) * LM2[pc[m]]; if (!hins(key)) { fprintf(stderr, "prefix invalid: duplicate variance\n"); return 2; } }
    // zero keys (variance 0 only for single elements, excluded) cannot occur: sets with >= 2 distinct elements have variance > 0
    ll tn = t[n - 1]; ll nc = U - tn; ll *surv = malloc(sizeof(ll) * 2000000); ll ns = 0, rejected = 0; u64 probes = 0;
    #pragma omp parallel for schedule(dynamic, 256) reduction(+:rejected,probes)
    for (ll c = 0; c < nc; c++) {
        ll k = tn + 1 + c; int hit = 0; u64 pr = 0;
        ll start = (ll)(((u64)k * 0x9E3779B97F4A7C15ULL) >> 20) & (N - 1);
        for (ll i = 0; i < N - 1; i++) {
            ll m = ((start + i) & (N - 1)); if (m == 0) continue;
            ll s = pc[m] + 1; ll S1 = S1a[m] + k, S2 = S2a[m] + k * k; pr++;
            u128 key = (u128)(s * S2 - S1 * S1) * LM2[s];
            if (hhas(key)) { hit = 1; break; }
        }
        probes += pr;
        if (hit) rejected++;
        else {
            #pragma omp critical
            { if (ns < 2000000) surv[ns] = k; ns++; }
        }
    }
    printf("candidates (%lld,%lld]: %lld, rejected in step 1: %lld, survivors: %lld, avg probes/candidate %.1f\n", tn, U, nc, rejected, ns, (double)probes / (double)(nc ? nc : 1));
    for (ll i = 1; i < ns && i < 2000000; i++) { ll v = surv[i]; ll j = i - 1; while (j >= 0 && surv[j] > v) { surv[j + 1] = surv[j]; j--; } surv[j + 1] = v; }
    u128 *buf = malloc(sizeof(u128) * N); ll ninv = 0, nval = 0;
    for (ll i = 0; i < ns && i < 2000000; i++) { if (full_valid(surv[i], buf)) { nval++; printf("survivor %lld: full check -> VALID\n", surv[i]); fflush(stdout); } else ninv++; }
    printf("full check: %lld survivors invalid (collision among the new subsets), %lld valid\n", ninv, nval);
    return 0;
}
