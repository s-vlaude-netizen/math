// A260873: lexicographically first sequence of positive integers, every nonempty subset of which has a distinct mean.
// Sieve for the next term: given T = {t_1 < ... < t_n} (all nonempty subsets have distinct means), the integers k > t_n for
// which T u {k} fails are exactly those that satisfy one of
//   (B) mean(W) = (S_Y + k)/(|Y|+1)  for a nonempty W <= T and any Y <= T (Y may be empty):   k = j*S_W/m - S_Y   (j=|Y|+1, m=|W|)
//   (C) (S_Y + k)/(|Y|+1) = (S_Y' + k)/(|Y'|+1) for Y, Y' <= T with |Y| = a < b = |Y'|:   k = ((a+1) S_Y' - (b+1) S_Y)/(b-a)
// (subsets of equal size with equal means would have equal sums, impossible inside T or after adding the same k.)
// All forbidden k in (t_n, R] are marked in a bitmap; the next term is the smallest unmarked k.
// Usage: ./lexmean R_FACTOR t1 t2 ... tn      (R = R_FACTOR * t_n)   prints the next term (or "none up to R")
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <omp.h>
typedef long long ll;
typedef unsigned long long ull;
static int n;
static ll *sums[40]; static ll cnt[40];
static ull *bm; static ll R, tn;

static int cmp(const void *a, const void *b) { ll x = *(const ll *)a, y = *(const ll *)b; return (x > y) - (x < y); }
static inline void mark(ll k) { ll i = k - tn - 1; __atomic_fetch_or(&bm[i >> 6], 1ULL << (i & 63), __ATOMIC_RELAXED); }
static ll lower_bound(const ll *a, ll len, ll v) {   // first index with a[i] >= v
    ll lo = 0, hi = len;
    while (lo < hi) { ll mid = (lo + hi) >> 1; if (a[mid] < v) lo = mid + 1; else hi = mid; }
    return lo;
}
static ll gcdll(ll a, ll b) { while (b) { ll t = a % b; a = b; b = t; } return a; }
static ll floordiv(ll a, ll b) { ll q = a / b; if ((a % b != 0) && ((a < 0) != (b < 0))) q--; return q; }
static ll ceildiv(ll a, ll b) { return -floordiv(-a, b); }

int main(int argc, char **argv) {
    double rf = atof(argv[1]);
    n = argc - 2;
    ll t[40];
    for (int i = 0; i < n; i++) t[i] = atoll(argv[2 + i]);
    tn = t[n - 1]; R = (ll)(rf * (double)tn);
    // subset sums by size
    ll tot[40]; memset(tot, 0, sizeof tot);
    for (int mask = 0; mask < (1 << n); mask++) tot[__builtin_popcount(mask)]++;
    for (int s = 0; s <= n; s++) { sums[s] = malloc(sizeof(ll) * tot[s]); cnt[s] = 0; }
    for (int mask = 0; mask < (1 << n); mask++) {
        ll S = 0; for (int i = 0; i < n; i++) if (mask >> i & 1) S += t[i];
        int s = __builtin_popcount(mask); sums[s][cnt[s]++] = S;
    }
    for (int s = 0; s <= n; s++) qsort(sums[s], cnt[s], sizeof(ll), cmp);
    ll nbits = R - tn; bm = calloc((nbits >> 6) + 2, sizeof(ull));
    // type B
    for (int j = 1; j <= n + 1; j++) {
        int ysz = j - 1;
        for (int m = 1; m <= n; m++) {
            ll g = gcdll(j, m), mm = m / g, jg = j / g;
            #pragma omp parallel for schedule(dynamic, 256)
            for (ll wi = 0; wi < cnt[m]; wi++) {
                ll SW = sums[m][wi];
                if (SW % mm) continue;
                ll q = jg * (SW / mm);                      // k = q - S_Y
                // need tn < k <= R  <=>  q - R <= S_Y <= q - tn - 1
                ll lo = lower_bound(sums[ysz], cnt[ysz], q - R);
                for (ll yi = lo; yi < cnt[ysz]; yi++) {
                    ll SY = sums[ysz][yi];
                    if (SY > q - tn - 1) break;
                    mark(q - SY);
                }
            }
        }
    }
    // type C
    for (int a = 0; a < n; a++) for (int b = a + 1; b <= n; b++) {
        ll d = b - a;
        #pragma omp parallel for schedule(dynamic, 64)
        for (ll yi2 = 0; yi2 < cnt[b]; yi2++) {
            ll A = (a + 1) * sums[b][yi2];                  // k = (A - (b+1) S_Y)/d
            ll lo_s = ceildiv(A - d * R, b + 1), hi_s = floordiv(A - d * (tn + 1), b + 1);
            if (hi_s < 0) continue;
            ll lo = lower_bound(sums[a], cnt[a], lo_s);
            for (ll yi = lo; yi < cnt[a]; yi++) {
                ll SY = sums[a][yi];
                if (SY > hi_s) break;
                ll num = A - (b + 1) * SY;
                if (num % d) continue;
                mark(num / d);
            }
        }
    }
    // smallest unmarked k > tn
    for (ll i = 0; i < nbits; i++) if (!(bm[i >> 6] >> (i & 63) & 1)) { printf("%lld\n", tn + 1 + i); return 0; }
    printf("none up to R=%lld\n", R);
    return 0;
}
