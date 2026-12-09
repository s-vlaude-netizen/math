// Independent re-implementation for A382382 (different data structures than var.c):
//   * subsets are enumerated explicitly (bitmask over the current element list),
//   * the variance of each subset is computed as an exactly reduced fraction num/den (gcd-normalised, 128-bit safe),
//   * duplicates are detected with a std::set of (num,den) pairs rebuilt for each candidate extension
//     (no lcm scaling, no rollback table, no Golomb pre-check, no length bounds).
// Existence of an n-set X = {0 = x0 < ... < x_{n-1} = k} (all subsets of size >= 2 have pairwise distinct variances).
// Usage: ./var_indep n k
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <set>
#include <utility>
#include <numeric>
typedef long long ll;
static int n, k;
static long long nodes = 0;
static std::vector<int> X;
static bool found = false;
typedef std::pair<ll, ll> Frac;          // numerator, denominator (denominator > 0, reduced)

static Frac variance(const std::vector<int> &Y) {
    ll m = Y.size(), s1 = 0, s2 = 0;
    for (int y : Y) { s1 += y; s2 += (ll)y * y; }
    ll num = m * s2 - s1 * s1, den = m * m;
    ll g = std::gcd(num, den);
    return Frac(num / g, den / g);
}
// all variances of subsets of size >= 2 of the element list `el`; returns false on a repeated value
static bool all_distinct(const std::vector<int> &el) {
    int d = el.size();
    std::set<Frac> seen;
    for (int mask = 1; mask < (1 << d); mask++) {
        if (__builtin_popcount(mask) < 2) continue;
        std::vector<int> Y;
        for (int i = 0; i < d; i++) if (mask >> i & 1) Y.push_back(el[i]);
        if (!seen.insert(variance(Y)).second) return false;
    }
    return true;
}
static void dfs(int last) {
    nodes++;
    if ((int)X.size() == n) { found = true; return; }
    int need = n - (int)X.size();               // elements still to place, including those below k
    for (int x = last + 1; x < k && !found; x++) {
        if (k - x < need - 1) break;
        std::vector<int> el = X; el.push_back(x);
        // insert x in sorted position conceptually irrelevant for the set property
        if (!all_distinct(el)) continue;
        X.push_back(x);
        dfs(x);
        X.pop_back();
    }
}
int main(int argc, char **argv) {
    n = atoi(argv[1]); k = atoi(argv[2]);
    X = {0, k};
    if (!all_distinct(X)) { printf("n=%d k=%d none\n", n, k); return 0; }
    // final element list = {0, k} plus n-2 intermediate elements; DFS adds intermediates in increasing order
    dfs(0);
    printf("n=%d k=%d %s nodes=%lld", n, k, found ? "EXISTS" : "none", nodes);
    if (found) { printf(" witness:"); std::vector<int> w = X; /* sorted? */ std::set<int> s(w.begin(), w.end()); for (int v : s) printf(" %d", v); }
    printf("\n");
    return 0;
}
