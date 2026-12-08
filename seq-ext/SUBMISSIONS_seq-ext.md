# Ready-to-file additions from the second session (nothing has been submitted)

Submitting needs the owner's OEIS account.  Each block says what was checked and what was not; the evidence is in the named directory.
Entries were read from the live OEIS on 2026-12-08.

---

## A372040 — Erdős problem 587: smallest k such that {1..k} has an n-element subset with no nonempty sub-subset summing to a square

Live data (13 terms): `2, 3, 5, 8, 12, 18, 22, 34, 40, 62, 76, 85, 134`.

New terms (a(14), a(15) from the canonical session's `oeis-programs/A372040/`, re-checked here; a(16) from this session):

    ..., 134, 150, 197, 201

* a(16) = 201: witness `201 198 191 161 171 181 151 124 114 104 94 67 57 47 37 10` (all 2^16 - 1 subset sums checked, none is a square);
  no 16-element subset of {1..200} exists (exhaustive search; three programs, see `seq-ext/A372040/README.md`).

**Suggested comment.** "a(n) is the first K at which the exhaustive search below finds an n-subset, because the existence of such a subset of {1..K} is monotone in K.
State of the search after choosing y_1 < ... < y_t: F = { q - s : q a positive square, s a subset sum of the chosen elements (0 included), q > s } is exactly
the set of integers that can no longer be added; choosing y not in F gives F' = F | (F >> y)."

**Not shown:** no formal proof or certificate; programs checked as described in the README.

---

## A399054 — distinct resistances of series-parallel circuits of n resistors, each 1 or 2 ohm

Live data (15 terms) end `..., 3196698, 11457038, 41226568`.  New terms:

    148814488, 538606442, 1953467712   (and, one program only: 7098727166)

* a(16) = 148814488 is also in the canonical session's `oeis-programs/A399054/`; reproduced here by two programs.
* a(17) = 538606442: two programs with different algorithms agree (`seq-ext/A399054/README.md`).
* a(18) = 1953467712: two programs with different algorithms agree (value-interval partition, count only: 303 s; hash classes in 8 passes: 49 min); checks in the README.
* a(19) = 7098727166: one program (`rsp_disk`, S_18 stored on disk), exact pair count as predicted, a(1)..a(18) reproduced in the same run; **not independently confirmed**, so add it to the DATA only if that level is accepted, otherwise mention it in a comment.

**Suggested comment.** "The sets S_n can be generated sorted by value in disjoint value intervals: for fixed x the y with x+y (or x*y/(x+y)) in an interval form a
contiguous block of the sorted S_(n-k), so a(n) can be counted without ever storing S_n."
