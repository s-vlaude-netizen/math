/* DRUP -> LRAT converter (own code; ~270 lines; no RAT support).
 *   gcc -O2 -o drup2lrat drup2lrat.c
 *   ./drup2lrat formula.cnf proof.drup > proof.lrat          (statistics on stderr; exit status 0 = converted, 1 = a lemma is not RUP / no empty clause, 2 = bad input)
 *
 * The proof (text; one lemma per line, "d ..." for deletions) is replayed like drup_check.c does it (forward, unit propagation with watched literals).  For every lemma that has
 * the RUP property the converter writes the LRAT line  "ID lit ... 0 hint ... 0"  where the hints are the ids of exactly those clauses that took part in the conflict, in the order in which
 * they became unit (the clause that is falsified comes last): the antecedents of the conflict are collected by a backward walk over the reasons of the propagated literals.
 * Ids: the clauses of the formula get 1, 2, ..., m in the order of the file, the lemmas get m+1, m+2, ... (the empty clause that ends the proof included).
 * Clauses are sets of literals: a repeated literal in a clause of the formula is ignored, and a tautological clause of the formula keeps its id but never takes part in propagation.
 * Deletions become one line "ID d id ... 0" before the next lemma, except that a clause that is the reason of a literal of the top-level assignment is never deleted (as drat-trim does): the hints of
 * later lemmas may need it.
 * Nothing here has to be trusted: the output is checked by lrat_check.c (which shares no code with this file) or by a verified checker. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

typedef struct { int *lits; int len; char deleted; int hnext; } Clause;
typedef struct { int *a; int n, cap; } Vec;
typedef struct { int pos, ci; } Pair;

static int hdr_nv = 0, nvars = 0;      /* arrays are sized for variables 1..nvars */
static Clause *cl; static long ncl = 0, capcl = 0;      /* ncl = number of clauses so far = the last LRAT id */
static signed char *val;               /* by literal index: 1 true, -1 false, 0 unassigned */
static int *trail; static int trail_len = 0, qhead = 0;
static Vec *watches;
static int *mark;                      /* by literal index, scratch for deletions */
static int *reason, *tpos, *seen;      /* by variable: reason clause (-1 for assumptions), trail position, stamp for the backward walk */
static char *aflag;                    /* by variable: the variable occurs in the lemma being checked (its value is an assumption) */
static int stamp = 0;
static int *hbucket; static int hbits = 22;
static int top_conflict = 0, confl = -1;
static long nlemma = 0, ndel = 0, ndelmiss = 0, ndelkept = 0, nhints = 0, ntaut = 0;
static Vec dels;                       /* ids of clauses deleted since the last lemma */
static Pair *pairs; static int npairs = 0, cappairs = 0;
static int *stk; static int capstk = 0;
static FILE *out;

static inline int lidx(int l) { return l > 0 ? 2 * l : -2 * l + 1; }
static inline int var_of(int i) { return i >> 1; }

static void ensure_var(int v) {
    if (v <= nvars) return;
    int nn = v * 2 + 16, o = nvars;
    val = realloc(val, 2 * (nn + 1)); memset(val + 2 * (o + 1), 0, 2 * (nn - o));
    trail = realloc(trail, sizeof(int) * (nn + 1));
    watches = realloc(watches, sizeof(Vec) * 2 * (nn + 1)); memset(watches + 2 * (o + 1), 0, sizeof(Vec) * 2 * (nn - o));
    mark = realloc(mark, sizeof(int) * 2 * (nn + 1)); memset(mark + 2 * (o + 1), 0, sizeof(int) * 2 * (nn - o));
    reason = realloc(reason, sizeof(int) * (nn + 1)); tpos = realloc(tpos, sizeof(int) * (nn + 1)); seen = realloc(seen, sizeof(int) * (nn + 1)); aflag = realloc(aflag, nn + 1);
    for (int i = o + 1; i <= nn; i++) { reason[i] = -1; tpos[i] = 0; seen[i] = 0; aflag[i] = 0; }
    if (capstk < nn + 2) { capstk = nn + 2; stk = realloc(stk, sizeof(int) * capstk); }
    nvars = nn;
}
static void vpush(Vec *v, int x) {
    if (v->n == v->cap) { v->cap = v->cap ? 2 * v->cap : 4; v->a = realloc(v->a, sizeof(int) * v->cap); }
    v->a[v->n++] = x;
}
static inline void enqueue(int i, int r) { val[i] = 1; val[i ^ 1] = -1; int v = var_of(i); reason[v] = r; tpos[v] = trail_len; trail[trail_len++] = i; }

/* returns 1 on conflict (the falsified clause is in confl) */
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
                ws->n = j; confl = ci; return 1;
            }
            enqueue(L[0], ci);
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

/* sorts and removes repeated literals; returns the new length, -1 if the clause is a tautology; *rep set if a literal was repeated */
static int normalize(int *L, int n, int *rep) {
    qsort(L, n, sizeof(int), cmp_int);
    int m = 0; *rep = 0;
    for (int i = 0; i < n; i++) { if (m && L[m - 1] == L[i]) { *rep = 1; continue; } L[m++] = L[i]; }
    for (int i = 0; i + 1 < m; i++) if (L[i + 1] == (L[i] ^ 1) && (L[i] & 1) == 0) return -1;
    return m;
}

/* a tautological clause of the formula: takes an id, never used */
static void add_inert(void) {
    if (ncl == capcl) { capcl = capcl ? 2 * capcl : 1024; cl = realloc(cl, sizeof(Clause) * capcl); }
    long ci = ncl++;
    cl[ci].lits = malloc(sizeof(int)); cl[ci].len = 0; cl[ci].deleted = 1; cl[ci].hnext = -1;
}

/* adds a clause with the next id; dl: DIMACS literals (already free of repetitions and tautologies); returns its index (id - 1) */
static long add_clause(const int *dl, int n) {
    for (int i = 0; i < n; i++) { if (abs(dl[i]) > hdr_nv) { fprintf(stderr, "literal %d: variable beyond the %d variables of the header (extension variables are not supported)\n", dl[i], hdr_nv); exit(2); } ensure_var(abs(dl[i])); }
    int *L = malloc(sizeof(int) * (n > 0 ? n : 1));
    for (int i = 0; i < n; i++) L[i] = lidx(dl[i]);
    if (ncl == capcl) { capcl = capcl ? 2 * capcl : 1024; cl = realloc(cl, sizeof(Clause) * capcl); }
    long ci = ncl++;
    uint64_t h = hash_lits(L, n) & ((1u << hbits) - 1);
    cl[ci].lits = L; cl[ci].len = n; cl[ci].deleted = 0; cl[ci].hnext = hbucket[h]; hbucket[h] = (int)ci;
    if (top_conflict) return ci;
    if (n == 0) { top_conflict = 1; confl = (int)ci; return ci; }
    int ntrue = 0, nun = 0;
    for (int i = 0; i < n; i++) { if (val[L[i]] == 1) ntrue++; else if (val[L[i]] == 0) nun++; }
    if (ntrue == 0 && nun == 0) { top_conflict = 1; confl = (int)ci; return ci; }
    if (ntrue == 0 && nun == 1) {
        for (int i = 0; i < n; i++) if (val[L[i]] == 0) { enqueue(L[i], (int)ci); break; }
        if (propagate()) top_conflict = 1;
        return ci;
    }
    if (n == 1) return ci;                                         /* a unit clause that is already true: nothing to watch */
    for (int w = 0; w < 2; w++) {                                  /* watch a true literal, else unassigned ones, else false ones */
        int best = w, bs = -1;
        for (int i = w; i < n; i++) { int s = val[L[i]] == 1 ? 2 : (val[L[i]] == 0 ? 1 : 0); if (s > bs) { bs = s; best = i; } }
        int t = L[w]; L[w] = L[best]; L[best] = t;
    }
    vpush(&watches[L[0]], (int)ci); vpush(&watches[L[1]], (int)ci);
    return ci;
}

static void delete_clause(const int *dl, int n) {
    int *L = malloc(sizeof(int) * (n > 0 ? n : 1));
    for (int i = 0; i < n; i++) { if (abs(dl[i]) > hdr_nv) { ndel++; ndelmiss++; free(L); return; } L[i] = lidx(dl[i]); }
    int rep; n = normalize(L, n, &rep);
    ndel++;
    if (n < 0) { free(L); ndelmiss++; return; }
    uint64_t h = hash_lits(L, n) & ((1u << hbits) - 1);
    for (int i = 0; i < n; i++) mark[L[i]] = 1;
    int found = -1;
    for (int ci = hbucket[h]; ci >= 0; ci = cl[ci].hnext) {
        Clause *c = &cl[ci];
        if (c->deleted || c->len != n) continue;
        int ok = 1;
        for (int i = 0; i < n; i++) if (!mark[c->lits[i]]) { ok = 0; break; }
        if (ok) { found = ci; break; }
    }
    for (int i = 0; i < n; i++) mark[L[i]] = 0;
    free(L);
    if (found < 0) { ndelmiss++; return; }
    Clause *c = &cl[found];
    for (int i = 0; i < c->len; i++) if (val[c->lits[i]] == 1 && reason[var_of(c->lits[i])] == found) { ndelkept++; return; }   /* reason of a top-level literal: keep */
    c->deleted = 1;
    vpush(&dels, found + 1);
}

static int cmp_pair(const void *a, const void *b) { return ((const Pair *)a)->pos - ((const Pair *)b)->pos; }

/* the reasons that lead to the falsified clause conf; result in pairs[0..npairs), sorted in the order of the trail */
static void collect(int conf) {
    stamp++; npairs = 0;
    int sp = 0; stk[sp++] = conf;
    while (sp) {
        Clause *c = &cl[stk[--sp]];
        for (int i = 0; i < c->len; i++) {
            int v = var_of(c->lits[i]);
            if (aflag[v] || seen[v] == stamp) continue;
            seen[v] = stamp;
            int r = reason[v];
            if (r < 0 || val[2 * v] == 0) { fprintf(stderr, "internal error: variable %d without reason\n", v); exit(3); }
            if (npairs == cappairs) { cappairs = cappairs ? 2 * cappairs : 256; pairs = realloc(pairs, sizeof(Pair) * cappairs); }
            pairs[npairs].pos = tpos[v]; pairs[npairs].ci = r; npairs++;
            stk[sp++] = r;
        }
    }
    qsort(pairs, npairs, sizeof(Pair), cmp_pair);
}

/* RUP check; on success the hints are left in pairs[] / hint_conf */
static int hint_conf;
static int check_rup(const int *dl, int n) {
    for (int i = 0; i < n; i++) if (abs(dl[i]) > hdr_nv) { fprintf(stderr, "lemma literal %d: variable beyond the %d variables of the header (extension variables are not supported)\n", dl[i], hdr_nv); exit(2); }
    int base = trail_len, ok = 0, best = -1;
    for (int i = 0; i < n; i++) {                                  /* literals true at the top level: the lemma is satisfied; take the earliest one */
        int l = lidx(dl[i]);
        if (val[l] == 1 && (best < 0 || tpos[var_of(l)] < tpos[var_of(best)])) best = l;
    }
    for (int i = 0; i < n; i++) aflag[abs(dl[i])] = 1;
    if (best >= 0) { ok = 1; hint_conf = reason[var_of(best)]; }
    else {
        for (int i = 0; i < n; i++) { int l = lidx(dl[i]); if (val[l] == 0) enqueue(l ^ 1, -1); }
        ok = propagate();
        if (ok) hint_conf = confl;
    }
    if (ok) collect(hint_conf);
    for (int i = 0; i < n; i++) aflag[abs(dl[i])] = 0;
    while (trail_len > base) { int p = trail[--trail_len]; val[p] = 0; val[p ^ 1] = 0; }
    qhead = base;
    return ok;
}

static void flush_deletions(void) {
    if (!dels.n) return;
    fprintf(out, "%ld d", ncl);
    for (int i = 0; i < dels.n; i++) fprintf(out, " %d", dels.a[i]);
    fprintf(out, " 0\n");
    dels.n = 0;
}
static void write_lemma(const int *dl, int n) {                    /* line for the clause that gets the id ncl + 1; uses pairs[] and hint_conf */
    fprintf(out, "%ld", ncl + 1);
    for (int i = 0; i < n; i++) fprintf(out, " %d", dl[i]);
    fprintf(out, " 0");
    for (int i = 0; i < npairs; i++) fprintf(out, " %d", pairs[i].ci + 1);
    fprintf(out, " %d 0\n", hint_conf + 1);
    nhints += npairs + 1;
}

/* token reader: returns 0 at EOF, 1 for an integer (in *x), 2 for the deletion marker 'd' */
static int next_token(FILE *f, int *x) {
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
    int v = 0, any = 0;
    while (c >= '0' && c <= '9') { v = v * 10 + (c - '0'); any = 1; c = getc(f); }
    if (!any) { fprintf(stderr, "parse error\n"); exit(2); }
    *x = sign * v; return 1;
}

static void finish_with_empty_clause(void) {                       /* top-level conflict: the empty clause follows by unit propagation */
    collect(confl); hint_conf = confl;
    flush_deletions();
    write_lemma(NULL, 0);
    ncl++;
}

/* literal list without repetitions and tautologies? (works on a copy) */
static int clean(const int *dl, int n) {
    int *L = malloc(sizeof(int) * (n ? n : 1)), rep;
    for (int i = 0; i < n; i++) L[i] = lidx(dl[i]);
    int m = normalize(L, n, &rep);
    free(L);
    return m >= 0 && !rep;
}
/* the same for lemmas, but repetitions are removed (the line that is written has no repeated literal) */
static int dedup(int *dl, int n) {
    int m = 0;
    for (int i = 0; i < n; i++) { int dup = 0; for (int j = 0; j < m; j++) if (dl[j] == dl[i]) { dup = 1; break; } if (!dup) dl[m++] = dl[i]; }
    return m;
}

int main(int argc, char **argv) {
    if (argc != 3) { fprintf(stderr, "usage: %s formula.cnf proof > out.lrat\n", argv[0]); return 2; }
    out = stdout; setvbuf(out, NULL, _IOFBF, 1 << 22);
    hbucket = malloc(sizeof(int) << hbits); memset(hbucket, 0xff, sizeof(int) << hbits);
    FILE *f = fopen(argv[1], "r"); if (!f) { perror("formula"); return 2; }
    int c;
    long hdr_nc = -1;
    for (;;) {                                                     /* header */
        c = getc(f);
        if (c == 'c') { while (c != '\n' && c != EOF) c = getc(f); continue; }
        if (c == 'p') { char s[16]; int nv; long nc; if (fscanf(f, "%15s %d %ld", s, &nv, &nc) != 3) return 2; hdr_nv = nv; hdr_nc = nc; ensure_var(nv); break; }
        if (c == EOF) return 2;
    }
    int cap = 1 << 20, *buf = malloc(sizeof(int) * cap), n = 0, x, t; long ninit = 0;
    while ((t = next_token(f, &x))) {
        if (t == 2) continue;
        if (x != 0) { if (n == cap) { cap *= 2; buf = realloc(buf, sizeof(int) * cap); } buf[n++] = x; continue; }
        n = dedup(buf, n);
        if (!clean(buf, n)) { add_inert(); ninit++; ntaut++; n = 0; continue; }          /* tautology (repetitions are gone after dedup) */
        for (int i = 0; i < n; i++) if (abs(buf[i]) > hdr_nv) { fprintf(stderr, "formula literal %d: variable beyond the %d variables of the header\n", buf[i], hdr_nv); return 2; }
        add_clause(buf, n); n = 0; ninit++;
    }
    fclose(f);
    if (n) { fprintf(stderr, "formula: last clause without 0\n"); return 2; }
    if (hdr_nc != ninit) fprintf(stderr, "warning: header says %ld clauses, found %ld\n", hdr_nc, ninit);
    if (!top_conflict && propagate()) top_conflict = 1;
    fprintf(stderr, "formula: %ld clauses (%ld tautologies), %d variables; top-level conflict after propagation: %d\n", ninit, ntaut, hdr_nv, top_conflict);
    int verified = 0;
    if (top_conflict) { finish_with_empty_clause(); verified = 1; }
    f = fopen(argv[2], "r"); if (!f) { perror("proof"); return 2; }
    int del = 0; n = 0;
    while (!verified && (t = next_token(f, &x))) {
        if (t == 2) { del = 1; continue; }
        if (x != 0) { if (n == cap) { cap *= 2; buf = realloc(buf, sizeof(int) * cap); } buf[n++] = x; continue; }
        if (del) delete_clause(buf, n);
        else {
            nlemma++;
            n = dedup(buf, n);
            if (!clean(buf, n)) { fprintf(stderr, "lemma %ld is a tautology: not supported\n", nlemma); return 2; }
            if (!check_rup(buf, n)) { fprintf(stderr, "lemma %ld (%d literals) is not RUP\n", nlemma, n); return 1; }
            flush_deletions();
            write_lemma(buf, n);
            add_clause(buf, n);
            if (n == 0) verified = 1;                              /* the line just written is the empty clause */
            else if (top_conflict) { finish_with_empty_clause(); verified = 1; }
        }
        del = 0; n = 0;
    }
    fflush(out);
    fprintf(stderr, "%ld lemmas converted, %ld hints written, %ld deletion lines read (%ld not found, %ld kept because they are reasons of top-level literals)\n", nlemma, nhints, ndel, ndelmiss, ndelkept);
    if (verified) return 0;
    fprintf(stderr, "the empty clause was not derived\n"); return 1;
}
