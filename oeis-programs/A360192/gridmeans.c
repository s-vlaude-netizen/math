// A360192: number of distinct means of nonempty subsets of the points {(x,y) : 1 <= x,y <= n}.
//
// Structure used (all steps exact):
//  1. Row y of the grid: c points of that row have x-sum s for EVERY integer s in [c(c+1)/2, c(2n-c+1)/2].
//  2. A subset with c_y points in row y has m = sum c_y points, Sy = sum y*c_y, and Sx runs through EVERY integer in
//     [L,H],  L = (Q2+m)/2,  H = (2nm+m-Q2)/2,  Q2 = sum c_y^2   (rows are independent: Minkowski sum of integer intervals).
//  3. All these intervals for the same (m,Sy) have the same centre m(n+1)/2, so they are nested: the set of attainable Sx
//     for (m,Sy) is the interval belonging to Q2min(m,Sy) = min{ sum c_y^2 : sum c_y = m, sum y c_y = Sy, 0 <= c_y <= n }  (DP).
//  4. The mean is (Sx/m, Sy/m).  Distinct means <-> reduced triples (X,Y,m') = (Sx,Sy,m)/gcd(Sx,Sy,m).  A reduced triple occurs
//     iff for some t >= 1 with t*m' <= n^2 the triple (tX, tY, t m') is attained.  For fixed (m',Y') the attained X form (by 3)
//     the union over t of concentric intervals, i.e. the largest one; count the X in it with gcd(X, gcd(Y',m')) = 1.
// Usage: ./gridmeans NMAX [threads [NMIN]]   prints "n a(n)" for n = NMIN..NMAX (NMIN defaults to 1).
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <omp.h>
typedef long long ll; typedef unsigned int u32;
#define INF 0xFFFFFFFFu

static ll gcdll(ll a, ll b) { while (b) { ll t = a % b; a = b; b = t; } return a; }
static int **cop;       // cop[g][r] = #{1 <= i <= r : gcd(i,g) = 1}, 0 <= r < g ; phi[g]
static int *phi;
static inline ll F(ll g, ll x) { if (x <= 0) return 0; return (x / g) * phi[g] + cop[g][x % g]; }

static ll solve(int n) {
    ll M = (ll)n * n;                       // max number of points
    ll SYMAX = (ll)n * n * (n + 1) / 2;      // max Sy
    ll W = SYMAX + 1;
    u32 *f = malloc(sizeof(u32) * (M + 1) * W), *g = malloc(sizeof(u32) * (M + 1) * W);
    if (!f || !g) { fprintf(stderr, "out of memory\n"); exit(1); }
    for (ll i = 0; i < (M + 1) * W; i++) f[i] = INF;
    f[0] = 0;
    ll mmax = 0, symax = 0;                  // bounds of the currently reachable region
    for (int y = 1; y <= n; y++) {
        ll nm = mmax + n, ns = symax + (ll)y * n;
        for (ll m = 0; m <= nm; m++) for (ll s = 0; s <= ns; s++) g[m * W + s] = INF;
        #pragma omp parallel for schedule(dynamic, 4)
        for (ll m2 = 0; m2 <= nm; m2++) {                   // pull-style: g[m2][s2] = min over c of f[m2-c][s2-y*c] + c^2
            for (int c = 0; c <= n && c <= m2; c++) {
                ll m = m2 - c; if (m > mmax) continue;
                u32 *src = f + m * W, *dst = g + m2 * W; ll off = (ll)y * c; u32 cc = (u32)c * c;
                ll smax = symax; if (smax + off > ns) smax = ns - off;
                for (ll s = 0; s <= smax; s++) { u32 v = src[s]; if (v != INF) { v += cc; if (v < dst[s + off]) dst[s + off] = v; } }
            }
        }
        mmax = nm; symax = ns;
        u32 *t = f; f = g; g = t;
    }
    // counting
    ll total = 0;
    #pragma omp parallel for schedule(dynamic, 1) reduction(+:total)
    for (ll mp = 1; mp <= M; mp++) {
        ll T = M / mp; ll sub = 0;
        for (ll Yp = mp; Yp <= (ll)n * mp; Yp++) {
            // best t: maximise D_t = (n*mp*t - Q2_t)/t  <=> minimise Q2_t / t
            ll bestQ = -1, bestT = 0;
            for (ll t = 1; t <= T; t++) {
                ll m = t * mp, s = t * Yp; if (s > SYMAX) break;
                u32 q = f[m * W + s]; if (q == INF) continue;
                if (bestT == 0 || (ll)q * bestT < bestQ * t) { bestQ = q; bestT = t; }
            }
            if (!bestT) continue;
            ll P = (ll)n * mp * bestT - bestQ;                      // D* = P / bestT   (>= 0)
            ll num_hi = mp * (n + 1) * bestT + P, num_lo = mp * (n + 1) * bestT - P, den = 2 * bestT;
            ll Xmax = num_hi / den;                                  // floor (num_hi >= 0)
            ll Xmin = (num_lo + den - 1) / den; if (num_lo < 0) Xmin = -((-num_lo) / den);   // ceil
            if (Xmin < 1) Xmin = 1;
            ll g0 = gcdll(Yp, mp);
            sub += F(g0, Xmax) - F(g0, Xmin - 1);
        }
        total += sub;
    }
    free(f); free(g);
    return total;
}
int main(int argc, char **argv) {
    int NMAX = atoi(argv[1]); if (argc > 2) omp_set_num_threads(atoi(argv[2]));
    ll G = (ll)NMAX * NMAX;
    cop = malloc(sizeof(int *) * (G + 1)); phi = malloc(sizeof(int) * (G + 1));
    for (ll gg = 1; gg <= G; gg++) { cop[gg] = malloc(sizeof(int) * gg); int c = 0; cop[gg][0] = 0; for (ll r = 1; r < gg; r++) { if (gcdll(r, gg) == 1) c++; cop[gg][r] = c; } phi[gg] = c + (gg == 1 ? 1 : (gcdll(gg, gg) == 1)); }
    // phi(g) = #{1 <= i <= g : gcd(i,g) = 1}: cop counts i < g; i = g is coprime only for g = 1
    for (ll gg = 1; gg <= G; gg++) phi[gg] = cop[gg][gg - 1] + (gg == 1 ? 1 : 0);
    double t0 = omp_get_wtime();
    int NMIN = argc > 3 ? atoi(argv[3]) : 1;
    for (int n = NMIN; n <= NMAX; n++) { ll a = solve(n); printf("%d %lld\n", n, a); fflush(stdout); fprintf(stderr, "n=%d done %.1f s\n", n, omp_get_wtime() - t0); }
    return 0;
}
