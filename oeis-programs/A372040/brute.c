// Definition-level brute force for A372040 (independent of the DFS programs):
// for given n,k enumerate every n-subset of {1..k} and test all 2^n-1 nonempty subset sums for perfect squares.
// prints number of valid n-subsets (0 means a(n) > k). Only for small n (n <= 9) and k <= ~45.
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
static int n, k; static long long cnt = 0; static int a[16];
static int issq(long long s) { long long r = (long long)(sqrt((double)s) + 0.5); return r * r == s; }
static int ok(void) {
    long long sums[1 << 10]; sums[0] = 0;
    for (int i = 0; i < n; i++) for (int m = 0; m < (1 << i); m++) { sums[(1 << i) + m] = sums[m] + a[i]; if (issq(sums[(1 << i) + m])) return 0; }
    return 1;
}
static void rec(int pos, int start) {
    if (pos == n) { if (ok()) { cnt++; } return; }
    for (int x = start; x <= k - (n - pos - 1); x++) { a[pos] = x; rec(pos + 1, x + 1); }
}
int main(int argc, char **argv) { n = atoi(argv[1]); k = atoi(argv[2]); rec(0, 1); printf("n=%d k=%d valid n-subsets: %lld\n", n, k, cnt); return 0; }
