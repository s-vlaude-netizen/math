// Independent checker for the binary packing records written by tpc (see tpc.c).
// usage: check_tpc n  < records     (reads trees_par.txt from the current directory)
// For every record: decodes idx into the collection (T_2..T_n) by mixed radix, rebuilds the image edges of every tree from the
// mapping, and verifies (a) each mapping is injective, (b) every one of the C(n,2) edges of K_n is covered exactly once,
// (c) the number of edges of tree k is k-1.  Also checks that idx values are strictly increasing within a stream
// (so a complete dump of a part contains every collection of that part exactly once) and prints first/last idx and count.
#include <bits/stdc++.h>
using namespace std;
int main(int argc, char** argv){
    int n = atoi(argv[1]);
    static const int NT[13] = {0,0,1,1,2,3,6,11,23,47,106,235,551};
    vector<vector<vector<int>>> par(13);
    for (int k = 2; k <= 12; k++) par[k].resize(NT[k]);
    ifstream f("trees_par.txt"); int k, t;
    while (f >> k >> t){ vector<int> p(k); for (int i = 0; i < k; i++) f >> p[i]; par[k][t] = p; }
    size_t reclen = 8; for (int kk = 2; kk <= n; kk++) reclen += kk;
    vector<unsigned char> rec(reclen);
    unsigned long long count = 0, bad = 0, first = 0, last = 0; bool firstset = false;
    while (fread(rec.data(), 1, reclen, stdin) == reclen){
        unsigned long long idx = 0; for (int b = 7; b >= 0; b--) idx = (idx << 8) | rec[b];
        if (!firstset){ first = idx; firstset = true; } else if (idx <= last){ bad++; }
        last = idx;
        unsigned long long x = idx; int choice[13];
        for (int kk = 2; kk <= n; kk++){ choice[kk] = x % NT[kk]; x /= NT[kk]; }
        if (x != 0) bad++;
        int cover[16][16]; memset(cover, 0, sizeof cover);
        size_t off = 8; int edges = 0; bool ok = true;
        for (int kk = 2; kk <= n; kk++){
            const vector<int>& p = par[kk][choice[kk]];
            unsigned seen = 0;
            for (int i = 0; i < kk; i++){ int v = rec[off + i]; if (v >= n || (seen >> v & 1)) ok = false; else seen |= 1u << v; }
            for (int i = 1; i < kk && ok; i++){ int a = rec[off + i], b = rec[off + p[i]]; if (a > b) swap(a, b); cover[a][b]++; edges++; }
            off += kk;
        }
        if (ok){ if (edges != n * (n - 1) / 2) ok = false; for (int a = 0; a < n && ok; a++) for (int b = a + 1; b < n; b++) if (cover[a][b] != 1){ ok = false; break; } }
        if (!ok) bad++;
        count++;
    }
    printf("checked %llu records, %llu bad, idx range %llu..%llu\n", count, bad, first, last);
    return bad != 0;
}
