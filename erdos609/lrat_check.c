/* LRAT proof checker (own code, deliberately simple; no RAT steps).
 *   gcc -O2 -o lrat_check lrat_check.c
 *   ./lrat_check formula.cnf proof.lrat          (proof.lrat may be "-" for standard input)
 *
 * The proof is a text file with two kinds of lines:
 *   ID l1 ... lk 0 h1 ... hm 0     addition of the clause (l1 ... lk) with the (positive) hint ids h1 ... hm
 *   ID d c1 ... cj 0              deletion of the clauses with the ids c1 ... cj (the number in front of the d is not used)
 * The clauses of the formula have the ids 1, 2, ..., m in the order of the file; an added clause needs an id larger than every earlier one.
 * Clauses are sets of literals: a repeated literal inside a clause (of the formula or of an addition) is ignored; a tautological clause is kept (it keeps its id) but can never be used as a hint.
 *
 * An addition is accepted iff the following replay succeeds: all literals of the new clause are set to false (a clause with two opposite literals is rejected);
 * then the hint clauses are processed in the order given: each hint must exist (not deleted) and must be, under the current assignment, either
 *   - unit (no true literal, exactly one unassigned literal: that literal is set to true), or
 *   - falsified (all literals false: this is the conflict, and it has to be the last hint).
 * A hint that is satisfied, has two or more unassigned literals, or follows the conflict is an error, and so is a list of hints without conflict.
 * The proof is accepted iff a clause without literals is added this way.
 * Nothing but this replay is trusted: the clauses of the proof that are accepted are implied by the formula (each is a consequence of the formula by unit propagation).
 * Exit status 0 = verified, 1 = not verified, 2 = unreadable input. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int nv;
static signed char *val;                      /* by variable: +1 true, -1 false, 0 unassigned */
static int *pool; static long pool_n = 0, pool_cap = 0;
static long *off; static int *len;            /* by id: start in the pool, length (-1: deleted or not existing) */
static long maxid = 0, cap_id = 0;
static int *trail;
static FILE *in;
static long nadd = 0, ndel = 0, nhints = 0;

static void fail(const char *msg, long id) { printf("s NOT VERIFIED (%s, clause id %ld)\n", msg, id); exit(1); }

static inline int litval(int l) { int v = val[l > 0 ? l : -l]; return l > 0 ? v : -v; }

/* token reader: 0 at end of file, 1 for an integer (in *x), 2 for the letter d */
static int next_token(FILE *f, long *x) {
    int c;
    for (;;) {
        c = getc(f);
        if (c == EOF) return 0;
        if (c == 'c') { while (c != '\n' && c != EOF) c = getc(f); continue; }
        if (c == ' ' || c == '\n' || c == '\r' || c == '\t') continue;
        break;
    }
    if (c == 'd') return 2;
    int sign = 1;
    if (c == '-') { sign = -1; c = getc(f); }
    long v = 0; int any = 0;
    while (c >= '0' && c <= '9') { v = v * 10 + (c - '0'); any = 1; c = getc(f); }
    if (!any) { fprintf(stderr, "parse error\n"); exit(2); }
    *x = sign * v; return 1;
}

/* removes repeated literals (keeps the first occurrence); returns the new length */
static int dedup(int *a, int n) {
    int m = 0;
    for (int i = 0; i < n; i++) { int dup = 0; for (int j = 0; j < m; j++) if (a[j] == a[i]) { dup = 1; break; } if (!dup) a[m++] = a[i]; }
    return m;
}

static void store(long id, const int *lits, int n) {
    if (id >= cap_id) {
        long nc = cap_id ? cap_id : 1 << 20;
        while (nc <= id) nc *= 2;
        off = realloc(off, sizeof(long) * nc); len = realloc(len, sizeof(int) * nc);
        for (long i = cap_id; i < nc; i++) { off[i] = 0; len[i] = -1; }
        cap_id = nc;
    }
    if (pool_n + n > pool_cap) { pool_cap = pool_cap ? 2 * pool_cap : 1 << 24; while (pool_cap < pool_n + n) pool_cap *= 2; pool = realloc(pool, sizeof(int) * pool_cap); }
    memcpy(pool + pool_n, lits, sizeof(int) * n);
    off[id] = pool_n; len[id] = n; pool_n += n;
    if (id > maxid) maxid = id;
}

int main(int argc, char **argv) {
    if (argc != 3) { fprintf(stderr, "usage: %s formula.cnf proof.lrat\n", argv[0]); return 2; }
    FILE *f = fopen(argv[1], "r"); if (!f) { perror("formula"); return 2; }
    int c; long nc_hdr = -1;
    for (;;) {
        c = getc(f);
        if (c == 'c') { while (c != '\n' && c != EOF) c = getc(f); continue; }
        if (c == 'p') { char s[16]; if (fscanf(f, "%15s %d %ld", s, &nv, &nc_hdr) != 3) return 2; break; }
        if (c == EOF) return 2;
    }
    val = calloc(nv + 1, 1); trail = malloc(sizeof(int) * (nv + 1));
    int cap = 1 << 16, *buf = malloc(sizeof(int) * cap), n = 0; long x, ncl = 0; int t;
    while ((t = next_token(f, &x))) {
        if (t == 2) continue;
        if (x != 0) {
            if (labs(x) > nv) { fprintf(stderr, "literal %ld exceeds the number of variables\n", x); return 2; }
            if (n == cap) { cap *= 2; buf = realloc(buf, sizeof(int) * cap); }
            buf[n++] = (int)x; continue;
        }
        store(++ncl, buf, dedup(buf, n)); n = 0;
    }
    fclose(f);
    if (n) { fprintf(stderr, "formula: last clause without 0\n"); return 2; }
    if (ncl != nc_hdr) fprintf(stderr, "warning: header says %ld clauses, found %ld\n", nc_hdr, ncl);
    in = strcmp(argv[2], "-") ? fopen(argv[2], "r") : stdin;
    if (!in) { perror("proof"); return 2; }
    long id;
    int *hints = malloc(sizeof(int) * 1024); long hcap = 1024;
    while ((t = next_token(in, &id))) {
        if (t == 2) { fprintf(stderr, "unexpected d\n"); return 2; }
        if (id <= 0) { fprintf(stderr, "bad id %ld\n", id); return 2; }
        t = next_token(in, &x);
        if (t == 0) { fprintf(stderr, "truncated proof\n"); return 2; }
        if (t == 2) {                                                         /* deletion line */
            for (;;) {
                if (next_token(in, &x) != 1) { fprintf(stderr, "bad deletion line\n"); return 2; }
                if (x == 0) break;
                if (x < 0 || x > maxid || len[x] < 0) fail("deletion of a clause that does not exist", x);
                len[x] = -1; ndel++;
            }
            continue;
        }
        if (id <= maxid) fail("clause id not larger than the earlier ones", id);
        n = 0;                                                                 /* addition: literals, then hints */
        for (;;) {
            if (x == 0) break;
            if (labs(x) > nv) fail("literal of a variable that is not in the formula", id);
            if (n == cap) { cap *= 2; buf = realloc(buf, sizeof(int) * cap); }
            buf[n++] = (int)x;
            if (next_token(in, &x) != 1) { fprintf(stderr, "bad addition line\n"); return 2; }
        }
        long nh = 0;
        for (;;) {
            if (next_token(in, &x) != 1) { fprintf(stderr, "bad addition line (hints)\n"); return 2; }
            if (x == 0) break;
            if (nh == hcap) { hcap *= 2; hints = realloc(hints, sizeof(int) * hcap); }
            if (x < 0) fail("RAT hints are not supported", id);
            hints[nh++] = (int)x;
        }
        /* replay */
        int tn = 0;
        for (int i = 0; i < n; i++) {
            int v = abs(buf[i]), cur = litval(buf[i]);
            if (cur == 1) fail("tautological clause", id);
            if (cur == -1) continue;                                           /* repeated literal */
            val[v] = buf[i] > 0 ? -1 : 1; trail[tn++] = v;
        }
        int conflict = 0;
        for (long i = 0; i < nh; i++) {
            long h = hints[i];
            if (conflict) fail("hint after the conflict", id);
            if (h > maxid || len[h] < 0) fail("hint is not an existing clause", id);
            int nun = 0, ntrue = 0, unit = 0;
            const int *L = pool + off[h];
            for (int j = 0; j < len[h]; j++) {
                int lv = litval(L[j]);
                if (lv == 1) ntrue++; else if (lv == 0) { nun++; unit = L[j]; }
            }
            if (ntrue) fail("hint clause is satisfied", id);
            if (nun == 0) conflict = 1;
            else if (nun == 1) { val[abs(unit)] = unit > 0 ? 1 : -1; trail[tn++] = abs(unit); }
            else fail("hint clause is not unit", id);
        }
        if (!conflict) fail("the hints do not lead to a conflict", id);
        nhints += nh;
        while (tn) val[trail[--tn]] = 0;
        store(id, buf, dedup(buf, n)); nadd++;
        if (n == 0) {
            fprintf(stderr, "%ld clauses of the formula, %ld additions, %ld deleted, %ld hints; the last id is %ld\n", ncl, nadd, ndel, nhints, maxid);
            printf("s VERIFIED\n"); return 0;
        }
    }
    printf("s NOT VERIFIED (the empty clause was not derived)\n");
    return 1;
}
