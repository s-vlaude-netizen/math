// Enumerate caterpillar leaf-vectors (a_1..a_k) of order n (k + sum a = n), canonical under reversal,
// compute the independence polynomial (exact, __int128) and print those passing Newton's inequalities
// (necessary for real-rootedness).  Usage: cater_screen n   ->  lines "a1 a2 ... ak"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef __int128 i128;
#define MAXD 64
static int n, k;
static int a[64];
static long long cnt_all = 0, cnt_pass = 0;

static void pmul_lin(i128 *p, int *deg, i128 c0, i128 c1) { // p *= (c0 + c1 x)
    for (int i = *deg + 1; i >= 0; i--) {
        i128 v = c0 * (i <= *deg ? p[i] : 0) + (i > 0 ? c1 * p[i - 1] : 0);
        p[i] = v;
    }
    *deg += 1;
}

static int newton_ok(i128 *c, int d) {
    // c[j]^2 * j*(d-j) >= c[j-1]*c[j+1]*(j+1)*(d-j+1)  for 1<=j<=d-1
    for (int j = 1; j < d; j++) {
        i128 L = c[j] * c[j];
        L *= (i128)j * (d - j);
        i128 R = c[j - 1] * c[j + 1];
        R *= (i128)(j + 1) * (d - j + 1);
        if (L < R) return 0;
    }
    return 1;
}

static void test_vector(void) {
    i128 I[MAXD] = {0}, E[MAXD] = {0}, NI[MAXD], NE[MAXD];
    int dI = -1, dE = 0; E[0] = 1;
    for (int i = 0; i < k; i++) {
        memset(NI, 0, sizeof NI); memset(NE, 0, sizeof NE);
        for (int j = 0; j <= dE; j++) NI[j + 1] = E[j];
        int ndI = dE + 1;
        int ds = dI > dE ? dI : dE;
        for (int j = 0; j <= ds; j++) NE[j] = (j <= dI ? I[j] : 0) + (j <= dE ? E[j] : 0);
        int nd = ds;
        for (int t = 0; t < a[i]; t++) pmul_lin(NE, &nd, 1, 1);
        memcpy(I, NI, sizeof I); memcpy(E, NE, sizeof E); dI = ndI; dE = nd;
    }
    int d = dI > dE ? dI : dE; i128 c[MAXD] = {0};
    for (int j = 0; j <= d; j++) c[j] = (j <= dI ? I[j] : 0) + (j <= dE ? E[j] : 0);
    cnt_all++;
    if (newton_ok(c, d)) {
        cnt_pass++;
        for (int i = 0; i < k; i++) printf("%d%c", a[i], i == k - 1 ? '\n' : ' ');
    }
}

static void rec(int i, int left) {
    if (i == k - 1) {
        a[i] = left;
        if (k == 1) { if (a[0] < 2) return; }
        else if (a[0] < 1 || a[k - 1] < 1) return;
        for (int j = 0; j < k; j++) {
            if (a[j] < a[k - 1 - j]) break;
            if (a[j] > a[k - 1 - j]) return;
        }
        test_vector();
        return;
    }
    for (int t = 0; t <= left; t++) { a[i] = t; rec(i + 1, left - t); }
}

int main(int argc, char **argv) {
    n = atoi(argv[1]);
    for (k = 1; k < n; k++) rec(0, n - k);
    fprintf(stderr, "n=%d all=%lld pass_newton=%lld\n", n, cnt_all, cnt_pass);
    return 0;
}
