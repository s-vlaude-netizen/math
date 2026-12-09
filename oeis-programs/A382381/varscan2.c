// A382381 (v2): lexicographically earliest sequence of distinct positive integers such that any two subsets with at least two
// terms have distinct variances.  Direct scan for the next term (definition level, exact 128-bit integer arithmetic).
// A candidate k > t_n is VALID iff T u {k} has all subset variances distinct (subsets with >= 2 elements).  Given that T is valid
// this fails iff (B) some Y u {k} (Y nonempty subset of T) has the variance of a subset of T with >= 2 elements, or
// (C) two different subsets Y u {k}, Y' u {k} have equal variance.  For each candidate the subsets Y are visited in a
// pseudo-random order and the scan stops at the first collision of either kind (birthday-style); if all 2^n - 1 subsets are
// visited without collision, k is valid.  Variance of X (m elements, S1 sum, S2 sum of squares) is (m*S2 - S1^2)/m^2; keys are
// the exact integers (m*S2 - S1^2) * (L/m)^2, L = lcm(1..n+1).
// Usage: ./varscan2 K_FROM K_TO t1 ... tn    candidates K_FROM..K_TO (K_FROM > t_n); processed in batches; stops after the first batch
//        that contains a valid candidate and prints all valid candidates of that batch ("VALID k").
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <omp.h>
typedef unsigned long long u64; typedef long long ll; typedef unsigned __int128 u128;
static int n; static ll t[40]; static ll L; static u128 LM2[64];
static int nlo, nhi; static ll *A1, *A2, *B1, *B2; static unsigned char *Ap, *Bp;
static u128 *HT; static u64 HM;              // existing set
static u64 *FB; static u64 FM;                // bit filter over the existing set
static inline u64 hsh(u128 x) { u64 a = (u64)x, b = (u64)(x >> 64); a ^= b * 0x9E3779B97F4A7C15ULL; a ^= a >> 33; a *= 0xff51afd7ed558ccdULL; a ^= a >> 33; a *= 0xc4ceb9fe1a85ec53ULL; a ^= a >> 33; return a; }
static int hins(u128 k) { u64 h = hsh(k) & HM; while (HT[h]) { if (HT[h] == k) return 0; h = (h + 1) & HM; } HT[h] = k; u64 f = (hsh(k) >> 20) & FM; FB[f >> 6] |= 1ULL << (f & 63); return 1; }
static inline int hhas(u128 k) {
    u64 hh = hsh(k); u64 f = (hh >> 20) & FM; if (!((FB[f >> 6] >> (f & 63)) & 1)) return 0;
    u64 h = hh & HM; while (HT[h]) { if (HT[h] == k) return 1; h = (h + 1) & HM; } return 0;
}
static ll gcdll(ll a, ll b) { while (b) { ll r = a % b; a = b; b = r; } return a; }

int main(int argc, char **argv) {
    ll KF = atoll(argv[1]), KT = atoll(argv[2]); n = argc - 3;
    for (int i = 0; i < n; i++) t[i] = atoll(argv[3 + i]);
    L = 1; for (int i = 2; i <= n + 1; i++) L = L / gcdll(L, i) * i;
    for (int m = 1; m <= n + 1; m++) LM2[m] = (u128)(L / m) * (u128)(L / m);
    nlo = n / 2; nhi = n - nlo;
    A1 = malloc(8 << nlo); A2 = malloc(8 << nlo); Ap = malloc(1 << nlo); B1 = malloc(8 << nhi); B2 = malloc(8 << nhi); Bp = malloc(1 << nhi);
    for (ll m = 0; m < (1LL << nlo); m++) { A1[m] = A2[m] = 0; Ap[m] = 0; for (int i = 0; i < nlo; i++) if (m >> i & 1) { A1[m] += t[i]; A2[m] += t[i] * t[i]; Ap[m]++; } }
    for (ll m = 0; m < (1LL << nhi); m++) { B1[m] = B2[m] = 0; Bp[m] = 0; for (int i = 0; i < nhi; i++) if (m >> i & 1) { B1[m] += t[nlo + i]; B2[m] += t[nlo + i] * t[nlo + i]; Bp[m]++; } }
    ll N = 1LL << n;
    u64 hs = 1; while (hs < (u64)N * 3) hs <<= 1; HM = hs - 1; HT = calloc(hs, sizeof(u128));
    u64 fb = 1; while (fb < (u64)N * 16) fb <<= 1; FM = fb - 1; FB = calloc(fb / 64 + 1, 8);
    for (ll m = 1; m < N; m++) {
        ll lo = m & ((1LL << nlo) - 1), hi = m >> nlo; ll c = Ap[lo] + Bp[hi]; if (c < 2) continue;
        ll S1 = A1[lo] + B1[hi], S2 = A2[lo] + B2[hi];
        if (!hins((u128)(c * S2 - S1 * S1) * LM2[c])) { fprintf(stderr, "prefix invalid: duplicate variance\n"); return 2; }
    }
    // per-thread local tables (open addressing, generation stamps via touched-slot list)
    int NT = omp_get_max_threads();
    u64 lcap = 1; while (lcap < (u64)N * 2) lcap <<= 1;             // full capacity (only touched when a scan runs long)
    u128 **LT = malloc(sizeof(u128 *) * NT); ll **TL = malloc(sizeof(ll *) * NT);
    for (int i = 0; i < NT; i++) { LT[i] = calloc(lcap, sizeof(u128)); TL[i] = malloc(sizeof(ll) * N); }
    ll tn = t[n - 1]; u64 totprobes = 0, totcand = 0; ll BATCH = 4096LL * NT;
    ll found[4096]; int nfound;
    for (ll base = KF; base <= KT; base += BATCH) {
        ll top = base + BATCH - 1; if (top > KT) top = KT; nfound = 0;
        #pragma omp parallel for schedule(dynamic, 16) reduction(+:totprobes,totcand)
        for (ll k = base; k <= top; k++) {
            int tid = omp_get_thread_num(); u128 *lt = LT[tid]; ll *tl = TL[tid]; ll ntl = 0; int hit = 0; u64 pr = 0;
            u64 P = (((u64)k * 0x9E3779B97F4A7C15ULL) | 1) & (u64)(N - 1); if (!(P & 1)) P |= 1; u64 st = ((u64)k * 0xD1B54A32D192ED03ULL) >> 24;
            for (ll i = 0; i < N; i++) {                      // P odd: i -> (st + i*P) mod N visits every mask exactly once
                u64 m = (st + (u64)i * P) & (u64)(N - 1); if (m == 0) continue;      // Y must be nonempty
                ll lo = m & ((1LL << nlo) - 1), hi = m >> nlo; ll s = Ap[lo] + Bp[hi] + 1;
                ll S1 = A1[lo] + B1[hi] + k, S2 = A2[lo] + B2[hi] + k * k; pr++;
                u128 key = (u128)(s * S2 - S1 * S1) * LM2[s];
                if (hhas(key)) { hit = 1; break; }
                u64 h = hsh(key) & (lcap - 1);
                while (lt[h]) { if (lt[h] == key) { hit = 1; break; } h = (h + 1) & (lcap - 1); }
                if (hit) break;
                lt[h] = key; tl[ntl++] = (ll)h;
            }
            for (ll j = 0; j < ntl; j++) lt[tl[j]] = 0;
            totprobes += pr; totcand++;
            if (!hit) {
                #pragma omp critical
                { if (nfound < 4096) found[nfound] = k; nfound++; }
            }
        }
        if (nfound) {
            for (int i = 1; i < nfound && i < 4096; i++) { ll v = found[i]; int j = i - 1; while (j >= 0 && found[j] > v) { found[j + 1] = found[j]; j--; } found[j + 1] = v; }
            for (int i = 0; i < nfound && i < 4096; i++) printf("VALID %lld\n", found[i]);
            printf("candidates scanned %llu, avg probes/candidate %.1f\n", totcand, (double)totprobes / (double)totcand);
            return 0;
        }
        fprintf(stderr, "scanned up to %lld, avg probes/candidate %.1f\n", top, (double)totprobes / (double)totcand);
    }
    printf("no valid candidate in [%lld,%lld]; candidates scanned %llu, avg probes/candidate %.1f\n", KF, KT, totcand, (double)totprobes / (double)totcand);
    return 0;
}
