// A402145 brute force: enumerates all compositions of n whose forward prefix satisfies a_1 = 1, a_i <= 1 + max(prefix) and tests the reverse condition directly
// (a_j = 1 and a_i <= 1 + max(a_{i+1..j}) for all i < j).  Usage: ./brute NMAX   prints "n count" for n = 1..NMAX.
#include <stdio.h>
#include <stdlib.h>
static int a[80]; static long long cnt;
static void rec(int len, int rest, int mx) {
    if (rest == 0) {
        // reverse restricted growth check
        int m = 0, ok = 1;
        for (int i = len - 1; i >= 0 && ok; i--) { if (a[i] > m + 1) ok = 0; if (a[i] > m) m = a[i]; }
        if (ok && a[len - 1] == 1) cnt++;
        return;
    }
    int hi = mx + 1; if (hi > rest) hi = rest;
    for (int v = 1; v <= hi; v++) { a[len] = v; rec(len + 1, rest - v, v > mx ? v : mx); }
}
int main(int argc, char **argv) {
    int N = atoi(argv[1]);
    for (int n = 1; n <= N; n++) { cnt = 0; rec(0, n, 0); printf("%d %lld\n", n, cnt); fflush(stdout); }
    return 0;
}
