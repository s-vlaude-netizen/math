/* Forward DRUP proof checker (own code, ~200 lines; no RAT support).
 *   gcc -O2 -o drup_check drup_check.c
 *   ./drup_check formula.cnf proof.drup
 * The proof is a text file with one lemma per line ("l1 l2 ... 0"), deletion lines start with "d".
 * Every lemma must have the RUP property with respect to the clauses present at that moment: assigning all its literals to false and
 * propagating the unit clauses of the formula plus the earlier lemmas produces a conflict.  Accepts iff the empty clause is derived (a lemma "0", or
 * a conflict at top level).
 * Soundness does not depend on how deletions are handled: every clause kept in the database is implied by the formula, so propagation over any subset
 * of the database proves implication; ignoring or mishandling a deletion can only make the checker reject a correct proof, never accept a wrong one.
 * Exit status 0 = verified, 1 = not verified. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

typedef struct { int *lits; int len; char deleted; int hnext; } Clause;
typedef struct { int *a; int n, cap; } Vec;

static int hdr_nv = 0;
static int nvars = 0;                 /* arrays are sized for variables 1..nvars */
static Clause *cl; static int ncl = 0, capcl = 0;
static signed char *val;              /* by literal index: 1 true, -1 false, 0 unassigned */
static int *trail; static int trail_len = 0, qhead = 0;
static Vec *watches;
static int *mark;
static int *hbucket; static int hbits = 22;
static int top_conflict = 0;
static long nlemma = 0, ndel = 0, ndelmiss = 0;

static inline int lidx(int l) { return l > 0 ? 2 * l : -2 * l + 1; }
static inline int lext(int i) { return (i & 1) ? -(i >> 1) : (i >> 1); }

static void ensure_var(int v) {
    if (v <= nvars) return;
    int nn = v * 2 + 16;
    val = realloc(val, 2 * (nn + 1)); memset(val + 2 * (nvars + 1), 0, 2 * (nn - nvars));
    trail = realloc(trail, sizeof(int) * (nn + 1));
    watches = realloc(watches, sizeof(Vec) * 2 * (nn + 1)); memset(watches + 2 * (nvars + 1), 0, sizeof(Vec) * 2 * (nn - nvars));
    mark = realloc(mark, sizeof(int) * 2 * (nn + 1)); memset(mark + 2 * (nvars + 1), 0, sizeof(int) * 2 * (nn - nvars));
    nvars = nn;
}
static void vpush(Vec *v, int x) {
    if (v->n == v->cap) { v->cap = v->cap ? 2 * v->cap : 4; v->a = realloc(v->a, sizeof(int) * v->cap); }
    v->a[v->n++] = x;
}
static inline void enqueue(int i) { val[i] = 1; val[i ^ 1] = -1; trail[trail_len++] = i; }

/* returns 1 on conflict */
static int propagate(void) {
    while (qhead < trail_len) {
        int p = trail[qhead++], np = p ^ 1;
        Vec *ws = &watches[np];
        int i = 0, j = 0;
        for (; i < ws->n; i++) {
            int ci = ws->a[i];
            Clause *c = &cl[ci];
            if (c->deleted) continue;
            int *L = c->lits;
            if (L[0] == np) { L[0] = L[1]; L[1] = np; }
            if (val[L[0]] == 1) { ws->a[j++] = ci; continue; }
            int k;
            for (k = 2; k < c->len; k++) if (val[L[k]] != -1) break;
            if (k < c->len) { int t = L[k]; L[k] = np; L[1] = t; vpush(&watches[t], ci); continue; }
            ws->a[j++] = ci;
            if (val[L[0]] == -1) {
                for (i++; i < ws->n; i++) ws->a[j++] = ws->a[i];
                ws->n = j; return 1;
            }
            enqueue(L[0]);
        }
        ws->n = j;
    }
    return 0;
}

static uint64_t hash_lits(const int *lits, int n) {          /* order independent */
    uint64_t h = 0;
    for (int i = 0; i < n; i++) { uint64_t x = (uint64_t)(unsigned)lits[i] * 0x9E3779B97F4A7C15ULL; x ^= x >> 29; x *= 0xBF58476D1CE4E5B9ULL; x ^= x >> 32; h += x; }
    return h;
}
static int cmp_int(const void *a, const void *b) { return *(const int *)a - *(const int *)b; }

/* lits: DIMACS literals; returns index of the stored clause or -1 */
static int add_clause(int *dl, int n) {
    for (int i = 0; i < n; i++) ensure_var(abs(dl[i]));
    int *L = malloc(sizeof(int) * (n ? n : 1));
    for (int i = 0; i < n; i++) L[i] = lidx(dl[i]);
    qsort(L, n, sizeof(int), cmp_int);
    int m = 0;
    for (int i = 0; i < n; i++) if (m == 0 || L[m - 1] != L[i]) L[m++] = L[i];
    n = m;
    for (int i = 0; i + 1 < n; i++) if (L[i + 1] == (L[i] ^ 1) && (L[i] & 1) == 0) { free(L); return -1; }   /* tautology */
    if (ncl == capcl) { capcl = capcl ? 2 * capcl : 1024; cl = realloc(cl, sizeof(Clause) * capcl); }
    int ci = ncl++;
    uint64_t h = hash_lits(L, n) & ((1u << hbits) - 1);
    cl[ci].lits = L; cl[ci].len = n; cl[ci].deleted = 0; cl[ci].hnext = hbucket[h]; hbucket[h] = ci;
    if (top_conflict) return ci;
    if (n == 0) { top_conflict = 1; return ci; }
    int sat = 0, nun = 0;
    for (int i = 0; i < n; i++) { if (val[L[i]] == 1) sat = 1; else if (val[L[i]] == 0) nun++; }
    if (sat) { cl[ci].deleted = 1; return ci; }                 /* permanently satisfied: never useful */
    if (nun == 0) { top_conflict = 1; return ci; }
    if (nun == 1) {
        for (int i = 0; i < n; i++) if (val[L[i]] == 0) { enqueue(L[i]); break; }
        cl[ci].deleted = 1;                                      /* satisfied from now on */
        if (propagate()) top_conflict = 1;
        return ci;
    }
    int w = 0;                                                    /* two unassigned literals to the front */
    for (int i = 0; i < n && w < 2; i++) if (val[L[i]] == 0) { int t = L[w]; L[w] = L[i]; L[i] = t; w++; }
    vpush(&watches[L[0]], ci); vpush(&watches[L[1]], ci);
    return ci;
}

static void delete_clause(int *dl, int n) {
    int *L = malloc(sizeof(int) * (n ? n : 1));
    for (int i = 0; i < n; i++) { ensure_var(abs(dl[i])); L[i] = lidx(dl[i]); }
    qsort(L, n, sizeof(int), cmp_int);
    int m = 0;
    for (int i = 0; i < n; i++) if (m == 0 || L[m - 1] != L[i]) L[m++] = L[i];
    n = m;
    uint64_t h = hash_lits(L, n) & ((1u << hbits) - 1);
    for (int i = 0; i < n; i++) mark[L[i]] = 1;
    int found = 0;
    for (int ci = hbucket[h]; ci >= 0; ci = cl[ci].hnext) {
        Clause *c = &cl[ci];
        if (c->deleted || c->len != n) continue;
        int ok = 1;
        for (int i = 0; i < n; i++) if (!mark[c->lits[i]]) { ok = 0; break; }
        if (ok) { c->deleted = 1; found = 1; break; }
    }
    for (int i = 0; i < n; i++) mark[L[i]] = 0;
    free(L);
    ndel++; if (!found) ndelmiss++;
}

static int check_rup(int *dl, int n) {
    for (int i = 0; i < n; i++) ensure_var(abs(dl[i]));
    int base = trail_len, ok = 0;
    for (int i = 0; i < n && !ok; i++) {
        int l = lidx(dl[i]);
        if (val[l] == 1) ok = 1;
        else if (val[l] == 0) enqueue(l ^ 1);
    }
    if (!ok) ok = propagate();
    while (trail_len > base) { int p = trail[--trail_len]; val[p] = 0; val[p ^ 1] = 0; }
    qhead = base;
    return ok;
}

/* token reader: returns 0 at EOF, 1 for an integer (in *x), 2 for the deletion marker 'd' */
static int next_token(FILE *f, int *x) {
    int c;
    for (;;) {
        c = getc(f);
        if (c == EOF) return 0;
        if (c == 'c' ) { while (c != '\n' && c != EOF) c = getc(f); continue; }
        if (c == ' ' || c == '\n' || c == '\r' || c == '\t') continue;
        break;
    }
    if (c == 'd') return 2;
    int sign = 1;
    if (c == '-') { sign = -1; c = getc(f); }
    int v = 0, any = 0;
    while (c >= '0' && c <= '9') { v = v * 10 + (c - '0'); any = 1; c = getc(f); }
    if (!any) { fprintf(stderr, "parse error\n"); exit(2); }
    *x = sign * v; return 1;
}

int main(int argc, char **argv) {
    if (argc != 3) { fprintf(stderr, "usage: %s formula.cnf proof\n", argv[0]); return 2; }
    hbucket = malloc(sizeof(int) << hbits); memset(hbucket, 0xff, sizeof(int) << hbits);
    FILE *f = fopen(argv[1], "r"); if (!f) { perror("formula"); return 2; }
    int c;
    for (;;) {                                                     /* header */
        c = getc(f);
        if (c == 'c') { while (c != '\n' && c != EOF) c = getc(f); continue; }
        if (c == 'p') { char s[16]; int nv, nc; if (fscanf(f, "%15s %d %d", s, &nv, &nc) != 3) return 2; hdr_nv = nv; ensure_var(nv); break; }
        if (c == EOF) return 2;
    }
    int *buf = malloc(sizeof(int) * 1000000), n = 0, x, t; long ninit = 0;
    while ((t = next_token(f, &x))) {
        if (t == 2) continue;
        if (x == 0) { add_clause(buf, n); n = 0; ninit++; }
        else buf[n++] = x;
    }
    fclose(f);
    if (!top_conflict && propagate()) top_conflict = 1;
    fprintf(stderr, "formula: %ld clauses, %d variables; top-level conflict after propagation: %d\n", ninit, hdr_nv, top_conflict);
    f = fopen(argv[2], "r"); if (!f) { perror("proof"); return 2; }
    int del = 0; n = 0; int verified = top_conflict;
    while (!verified && (t = next_token(f, &x))) {
        if (t == 2) { del = 1; continue; }
        if (x != 0) { buf[n++] = x; continue; }
        if (del) delete_clause(buf, n);
        else {
            nlemma++;
            if (!check_rup(buf, n)) { fprintf(stderr, "lemma %ld (%d literals) is not RUP\n", nlemma, n); printf("s NOT VERIFIED (lemma %ld is not RUP)\n", nlemma); return 1; }
            add_clause(buf, n);
            if (n == 0 || top_conflict) verified = 1;
        }
        del = 0; n = 0;
    }
    fprintf(stderr, "%ld lemmas checked, %ld deletions (%ld not found)\n", nlemma, ndel, ndelmiss);
    if (verified) { printf("s VERIFIED\n"); return 0; }
    printf("s NOT VERIFIED (the empty clause was not derived)\n"); return 1;
}
