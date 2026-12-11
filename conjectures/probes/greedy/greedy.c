// Greedy set avoiding non-trivial solutions of  a*x + b*y = c*z  over the integers >= start.
// mode 0: forbid every solution except x=y=z ; mode 1: forbid only solutions with x,y,z pairwise distinct.
// Output: membership bitmap of [0,N) as a text line of 0/1 (for N <= ~4e6) -- used by the automaticity analysis.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef long long ll;
int main(int argc, char **argv) {
    ll a = atoll(argv[1]), b = atoll(argv[2]), c = atoll(argv[3]), N = atoll(argv[4]);
    ll start = atoll(argv[5]); int mode = atoi(argv[6]);
    char *forb = calloc(N + 1, 1);       // forb[m] = 1 if m can no longer be added
    ll *G = malloc(sizeof(ll) * N); ll ng = 0;
    char *in = calloc(N + 1, 1);
    for (ll m = start; m < N; m++) {
        if (forb[m]) continue;
        // candidate m: check solutions containing m twice or three times with elements of G (and m)
        // patterns with m in two places (one more old element u in G, or u = m):
        int bad = 0;
        // list of equations a x + b y = c z with variables chosen from G+{m}, m at least once, and (mode) nontrivial
        // Handle by direct tests of the O(|G|) one-new-element-repeated cases:
        // (x,y,z) = (m,m,u): (a+b) m = c u ; (m,u,m): a m + b u = c m ; (u,m,m): a u + b m = c m ; (m,m,m): a+b=c (trivial)
        for (ll i = 0; i < ng && !bad; i++) {
            ll u = G[i];
            if ((a + b) * m == c * u) { if (!(mode == 1)) bad = 1; }
            if (a * m + b * u == c * m) { if (!(mode == 1)) bad = 1; }
            if (a * u + b * m == c * m) { if (!(mode == 1)) bad = 1; }
        }
        if (bad) { forb[m] = 1; continue; }
        // admit m
        G[ng++] = m; in[m] = 1;
        // now mark future candidates t forbidden because of solutions using exactly one t and elements of G (incl. m)
        for (ll i = 0; i < ng; i++) {
            ll u = G[i];
            // only pairs involving the newly added m matter (others were marked earlier), but patterns are asymmetric: do both orders
            ll vs[1] = {m};
            for (int w = 0; w < 1; w++) {
                ll v = vs[w];
                // pairs (u,v) and (v,u): elements u,v in G  (u may equal v)
                for (int ord = 0; ord < 2; ord++) {
                    ll p = ord ? v : u, q = ord ? u : v;
                    // t is z:  a p + b q = c t
                    ll num = a * p + b * q; if (num % c == 0) { ll t = num / c; if (t > m && t < N && !(mode == 1 && (p == q || t == p || t == q))) forb[t] = 1; }
                    // t is x:  a t + b p = c q  -> t = (c q - b p)/a
                    num = c * q - b * p; if (num > 0 && num % a == 0) { ll t = num / a; if (t > m && t < N && !(mode == 1 && (t == p || p == q || t == q))) forb[t] = 1; }
                    // t is y:  a p + b t = c q  -> t = (c q - a p)/b
                    num = c * q - a * p; if (num > 0 && num % b == 0) { ll t = num / b; if (t > m && t < N && !(mode == 1 && (t == p || p == q || t == q))) forb[t] = 1; }
                }
            }
        }
    }
    for (ll i = 0; i < N; i++) putchar(in[i] ? '1' : '0');
    putchar('\n');
    return 0;
}
