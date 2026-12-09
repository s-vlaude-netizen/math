# Ready-to-file additions to the OEIS

Everything below is backed by `*/certificates.json` and re-derivable with
`*/verify_all.py`. None of these terms were present in the entries as of
2026-11-13 (A105206 still had the 20 terms n = 3..22).
**Update 2026-12-01:** the live A105206 now lists 65 terms, n = 3..67 (the extension of 2026-11-13 was accepted), and they agree with
`erdos1016/b105206.txt`; what is left to file for it is n = 68..114 (see its section).

**Update 2026-12-06 (live OEIS entries re-read today; the novelty of every draft below must be re-checked on the day it is filed):**

| Entry | State on 2026-12-06 | What is left to file |
|---|---|---|
| A364132, A364153 | Extended by Kevin Russell on 2026-11-05 to a(29) = 79 and a(19) = 29. Their new terms agree with my independently found values a(23..26) = 56, 60, 63, 67 and a(14..16) = 20, 22, 24. | nothing (my terms are an independent confirmation; the comment about Golomb rulers is still new) |
| A401861 | a(13) = 82 was added on 2026-12-04 by Alp Albayrak ("upper bound by exhaustive search with two separately written programs"; Zenodo 10.5281/zenodo.24780738). My own run of 2026-11-28 gave the same value. | nothing for a(13); only the exact side results on star / non-star families, and a(14) is the frontier |
| A399720 | a(7) = 474 added by Carlo Mitchener on 2026-12-03 (I never reached a(7)). | nothing |
| A389839 | unchanged since 2025-12-23: still 11 terms (n = 2..12). | a(13)..a(44), see its section |
| A402186 | unchanged since 2026-11-14: 53 terms, a(36..53) = 6. | a(54..74) = 7, see its section |
| A066063 | unchanged since 2026-05-31: 51 terms (n = 0..50). | a(51..212), see its new section at the end |

**Nothing has been submitted.** Contributing needs an OEIS account. As of
2026-11-13 registration is the "Register" link at the top of https://oeis.org
(it leads to https://oeis.org/account; sign-in with Google, GitHub or an e-mail
address). The OEIS asks contributors to use their real name. After logging in,
open the sequence page and use "edit"; changes are reviewed by the editors
before they appear.

---

## A105206 — minimum number of edges of a pancyclic graph on n vertices

**Status 2026-12-01.** The live entry lists a(3)..a(67) (65 terms, b-file n = 3..67) and they agree with `erdos1016/b105206.txt`. Still to file:
a(68)..a(114) = 75, 76, ..., 121 (that is n + 7), 47 terms. Concretely: replace the b-file by `erdos1016/b105206.txt` (n = 3..114; it ends with the blank
line the OEIS asks for), add the comment "a(n) = n+7 for 68 <= n <= 114" (and, if wanted, the comments below), and let the editors decide how many of the new
terms fit in the DATA section. The lower bound behind these terms (no cycle plus 6 chords for any n >= 68) is confirmed by two independently written
solvers; only the claim "a(n) >= n+8 for n >= 115", which these terms do not need, rests on one program.

**New terms, as drafted on 2026-11-13** (the part up to a(67) is now in the entry; offset 3, continuing `3, 5, 6, 8, 9, 10, 12, 13, 14, 15, 16, 17, 19, 20, 21, 22, 23, 24, 25, 26`):

```
27, 28, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45,
47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73,
75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100,
101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121
```

That is a(n) = n+4 for 15 <= n <= 24, n+5 for 25 <= n <= 40, n+6 for 41 <= n <= 67,
n+7 for 68 <= n <= 114. A b-file for n = 3..114 is `erdos1016/b105206.txt`.

How each range was obtained:

* n = 23..33: a witness, and an exhaustive refutation of every chord set one
  size smaller on C_n, up to rotation.
* n = 34..40: a witness; the lower bound follows from the counting bound below.
* n = 41..67: a witness for each n; no pancyclic graph "cycle plus 5 chords"
  exists for any n >= 41 (search over the 1236 chord patterns, see suggested
  comment 2; confirmed by two further solvers and, for n = 41..44, by the
  per-n search).
* n = 68..114: a witness for each n; no pancyclic graph "cycle plus 6 chords"
  exists for any n >= 68 (search over the 21878 chord patterns, confirmed by a
  second, independently written solver; see `erdos1016/arcform/xcheck/`).

Both ranges (to n = 67 and to n = 114) now rest on lower bounds confirmed by two
solvers. Only the 7-chord row (terms of the new sequence beyond a(6) = 67, and
"h(n) >= 8 for n >= 115") comes from a single program.

**Suggested comment 1.** A pancyclic graph contains an n-cycle, hence is
Hamiltonian, hence is C_n plus a(n)-n chords; and its cycle space has dimension
a(n)-n+1, so it has at most 2^(a(n)-n+1)-1 cycles altogether and its complete
cycle spectrum is the set of GF(2)-combinations of the fundamental cycles. Both
facts together reduce the determination of a(n) to a finite search over chord
sets. (The second fact is also exactly Bondy's lower bound
a(n)-n >= log_2(n-1)-1.)

**Suggested comment 2.** For a fixed number k of chords the search can be made
independent of n: record the cyclic pattern of the chord endpoints (finitely many
patterns for each k) and the lengths of the arcs between consecutive endpoints;
every cycle length is then the number of chords used plus the sum of the arc
lengths used. The largest n for which a pancyclic graph with n+k edges exists is
3, 5, 8, 14, 24, 40, 67, 114 for k = 0..7, so a(n) = n+k for
N(k-1) < n <= N(k) with these values N(k).

**Witnesses** (chords added to the cycle 0-1-...-(n-1)-0):

| n | chords |
|---|---|
| 23 | (0,2) (0,20) (1,18) (8,20) |
| 24 | (0,2) (0,21) (1,19) (8,23) |
| 25 | (0,2) (0,3) (0,4) (0,20) (1,16) |
| 26 | (0,2) (0,3) (0,4) (1,11) (1,22) |
| 27 | (0,2) (0,3) (0,5) (1,9) (3,18) |
| 28 | (0,2) (0,3) (0,5) (1,17) (2,21) |
| 29 | (0,2) (0,3) (0,5) (1,18) (2,22) |
| 30 | (0,2) (0,3) (0,9) (3,11) (4,16) |
| 31 | (0,2) (0,3) (0,10) (5,9) (6,24) |
| 32 | (0,2) (0,3) (0,28) (1,14) (6,31) |
| 33 | (0,2) (0,3) (0,29) (1,14) (6,32) |
| 34 | (0,2) (0,4) (0,21) (1,7) (3,26) |
| 35 | (0,2) (0,10) (1,4) (3,18) (6,34) |
| 36 | (0,2) (0,11) (1,7) (7,10) (8,19) |
| 37 | (9,26) (14,24) (25,28) (9,22) (23,25) |
| 38 | (1,24) (0,35) (24,26) (25,37) (19,36) |
| 39 | (13,31) (11,14) (12,28) (19,30) (29,31) |
| 40 | (20,29) (28,31) (10,25) (26,28) (27,33) |
| 41..67 | `erdos1016/arcform/witnesses_k6_n41_67.json`; e.g. n = 67: (0,2) (0,60) (1,13) (3,61) (4,31) (59,62) |
| 68..114 | `erdos1016/arcform/witnesses_k7_n68_114.json`; e.g. n = 114: (0,2) (0,111) (1,42) (3,98) (7,110) (33,99) (41,113) |

*Note for the editors:* the entry's name says "on n+2 vertices", but the data and
the entry's own example are indexed by the number of vertices itself (a(3)=3 is
the triangle). The name looks like a leftover and may be worth correcting.

---

## Two sequences that are not in the OEIS (searched 2026-11-13, no match)

**Largest n such that a pancyclic graph with n vertices and n+k edges exists**,
k >= 0:

```
3, 5, 8, 14, 24, 40, 67, 114
```

Equivalently one less than the first n with A105206(n) - n > k. The terms for
k <= 5 are confirmed by independent programs, k = 6 partly, k = 7 by one program
only (`erdos1016/arcform/README.md`). I would submit it only up to the last term
that has been reproduced.

**Number of chord patterns with k chords**: ways to choose p points on a circle
and k distinct chords between them so that every point is the end of a chord, up
to rotation and reflection, all p together, k >= 1:

```
1, 3, 14, 103, 1236, 21878, 496875, 13550514
```

(The labelled counts 1, 6, 62, 900, 16824, 384668, 10398480, 324420840 are the
numbers of labelled graphs with k edges and no isolated vertex; the terms above
count their orbits under the dihedral group acting on the cyclically ordered
vertices.) Computed by `erdos1016/arcform/gentypes.c`; the first six terms agree
with an independent Python enumeration.

---

## A364132 / A364153 — Erdős problem 357

**Update 2026-12-06: both entries were extended by Kevin Russell on 2026-11-05** (A364132 now has terms up to a(29) = 79, A364153
up to a(19) = 29). The values below, found here independently, are the same as theirs, so there is nothing to file for the terms;
they stand as an independent confirmation, and the Golomb-ruler comment below is the only part that may still be new.

**A364132** (monotone case), continuing `..., 41, 47, 50, 52`: `56, 60, 63, 67`
**A364153** (arbitrary order), continuing `..., 14, 17, 18`: `20, 22, 24`

**Suggested comment for both.** Writing P_0=0 and P_i=a_1+...+a_i, a sum
a_u+...+a_v equals P_v-P_(u-1), so all such sums are distinct precisely when
{P_0,...,P_k} is a Sidon set, i.e. a Golomb ruler with k+1 marks; the
constraint a_i <= n says every gap of that ruler is at most n. Hence A364153(k)
is the minimum, over all Golomb rulers with k+1 marks, of the largest gap, and
A364132(k) is the same minimum restricted to rulers whose gaps increase.

**Witnesses:**

* A364153(14)=20: 1, 4, 6, 17, 15, 14, 20, 16, 19, 18, 8, 13, 9, 3
* A364153(15)=22: 1, 11, 16, 8, 21, 22, 20, 19, 15, 18, 14, 17, 6, 3, 4
* A364153(16)=24: 1, 2, 6, 5, 23, 20, 24, 22, 18, 12, 21, 17, 15, 10, 16, 19
* A364132(23)=56: 1, 4, 6, 8, 24, 27, 33, 35, 36, 37, 39, 40, 41, 44, 45, 46, 48, 49, 52, 53, 54, 55, 56
* A364132(24)=60: 1, 6, 12, 15, 30, 31, 36, 37, 40, 41, 42, 43, 44, 46, 47, 49, 50, 53, 54, 55, 56, 58, 59, 60
* A364132(25)=63: 2, 4, 8, 10, 13, 33, 34, 41, 42, 43, 44, 45, 47, 48, 49, 51, 52, 53, 54, 55, 57, 59, 61, 62, 63
* A364132(26)=67: 1, 2, 4, 5, 14, 22, 35, 39, 42, 44, 49, 50, 51, 52, 53, 54, 55, 56, 58, 59, 61, 63, 64, 65, 66, 67

---

## A389839 — Erdős problem 854 (smallest even number that is not a gap between consecutive coprimes to prime(n)#)

Current entry: offset 2, 11 terms `6, 8, 12, 16, 20, 28, 32, 42, 48, 60, 68`.

**Continuation** (n = 13, 14, ...):

```
76, 86, 98, 108, 120, 134, 146, 166, 182, 194, 218, 230, 254, 266, 278, 296, 314, 328, 346, 368, 386, 406, 424, 446, 468, 488, 512, 530, 552, 572, 592, 618
```

**Where the terms come from — say this in the submission.**

* a(13)..a(24) (76 .. 230): computed here with an exhaustive covering search
  (`erdos854/gaps3w.c`, cross-checked by a second solver with a different search tree for
  n <= 16, by direct sieving for n <= 9, and with every smaller attained gap verified by an
  explicit integer `x` and real gcds, n <= 17). They agree with Table 1 of the paper below.
* a(25)..a(44) (254 .. 618): **not computed here**; read off Table 1 of Mario Ziller,
  "On differences between consecutive numbers coprime to primorials", arXiv:2007.01808
  (2020): a(n) is the smallest non-existent difference listed for k = n, or h(n)+2 when
  the table lists none (h = A048670). The solver's run for n = 25 (expected 254) was still going
  at the time of writing; `erdos854/run3w.out` shows how far it got.

**Suggested comments.**

1. g is a difference between consecutive integers coprime to prime(n)# iff one can choose a
   residue s_p mod p for each prime p <= prime(n), with s_p not congruent to 0 or g (mod p),
   such that the classes i == s_p (mod p) cover 1, ..., g-1. (Chinese remainder theorem;
   Ziller phrases it as a restricted covering.)
2. a(n) <= A048670(n) + 2, with equality iff every even number up to A048670(n) is such a
   difference. This fails for n = 6, 8, 14, 15, 19, 20, 21, 22, 24, 25, 27, 28, 30, ..., and
   holds for n = 2..5, 7, 9..13, 16..18, 23, 26, 29, 39, 41, 44.
3. Reference: M. Ziller, arXiv:2007.01808.

---

## A401861 — Erdős problem 272 (families of subsets whose pairwise intersections are non-empty APs)

**Update 2026-12-06: a(13) = 82 is already in the live entry** (added 2026-12-04 by Alp Albayrak, who reports an exhaustive search
with two separately written programs). The paragraph below is therefore not a new term any more; it records that my own run of
2026-11-28, written independently and finished before that edit, found the same value (a second, independent confirmation). The
next term, a(14), is the real frontier (my estimate: 100 to 300 CPU-hours with `clique5.c`; the owner has said "not yet").

Entry as of 2026-11-28: offset 1, 12 terms `1, 2, 4, 7, 12, 17, 23, 30, 39, 48, 58, 69`, all equal to Szabó's lower bound
`C(n,2) + floor((n-1)/4) + 1`.

**Term a(13) = 82** (computed 2026-11-28; the data line became `1, 2, 4, 7, 12, 17, 23, 30, 39, 48, 58, 69, 82` on 2026-12-04).
Lower bound: a family of 82 sets exists (Szabó's bound; an explicit one is in `erdos272/family_n13_82.txt`, checked by an
independent Python script, `erdos272/verify_family.py`: 3321 pairs, every intersection a non-empty AP). Upper bound:
exhaustive maximum-clique search of the graph on the 8191 non-empty subsets of {1..13} found no family of 83 sets; all four
shares printed `n=13 none >= 83` (`erdos272/n13b_w{0..3}.out`). About 5e8 search nodes, roughly 6 CPU-hours, one program
(`clique5.c`, bit-parallel branch and bound with greedy colouring), no certificate that a second program could replay.
Checks behind it: the same program reproduces a(1..10) and shows no family of 59 sets at n = 11 (a(11) = 58); at n = 11 the
four shares' node counts add up to the unsplit count plus exactly the 6 repeated calls (4954058 = 4954052 + 6), so the split
into shares loses nothing; three roots imported from earlier partial runs were recomputed and gave identical node counts;
`erdos272/check_n13_coverage.py` finds no root of any share, and no child of the split root 0, that was skipped.
A positive control at n = 13: the same program, asked for bound 82 on the one root where the known 82-family is first reached, finds
an 82-family in 5.5e6 nodes (it is the stored family, `erdos272/n13_poscontrol_root7.out`).
The same program at n = 12 reports no family of 70 sets (4.7e7 nodes), matching the entry's a(12) = 69, and finds a 69-family on the one root where it is first reached.
Suggested comment: "a(13) = 82, equal to C(13,2) + floor(12/4) + 1: exhaustive computer search finds no family of 83
subsets (about 5e8 nodes of an exact maximum-clique search); families with a common element reach 82."
Do not call it proved: it is one unreviewed program run, and the OEIS usually wants an independent confirmation for such terms.

**Suggested comments (computed, exact, `erdos272/`; each is a statement about a restricted class, not about a(n)):**

1. Among families in which all sets contain a common element, the maximum size is exactly C(n,2) + floor((n-1)/4) + 1
   for 11 <= n <= 16 (all choices of the common element were run; it is attained with the element ceil(n/2) and every
   other element gives strictly fewer, e.g. 79, 79, 80, 80, 81, 81 for x = 1..6 at n = 13). For n = 17 and 18 only the
   element ceil(n/2) was run (it gives 141 and 158, again equal to the formula). So no improvement of Szabo's bound can
   come from a family with a common element, for those n.
2. Among families with no common element, the maximum size is C(n,2) + 1 for 5 <= n <= 11 (11, 16, 22, 29, 37, 46, 56).
   An extremal one for n = 8, 9: all 2- and 3-subsets containing a fixed element x except {x}, plus the set {1..n} \ {x}.
3. For 5 <= n <= 11 the two maxima differ by exactly floor((n-1)/4) (1, 1, 1, 1, 2, 2, 2), and that gap grows with n.
   This is consistent with Szabo's conjecture that extremal families have a common element, but it is evidence
   for small n only and does not prove a(n) = C(n,2) + floor((n-1)/4) + 1 for larger n.

Reproduce: `gcc -O3 -march=native -o clique_star clique_star.c && ./clique_star n 0 1 0 x` (star at x) and
`clique_nonstar.c` (no common element).

---

## A402186 — Erdős problem 160 (least number of colours so that every 4-term AP has at least 3 colours)

Current entry: offset 1, 53 terms (checked 2026-11-27): 1,1,1, then 3 (n=4..12), 4 (13..22), 5 (23..35), 6 (36..53).

**Continuation** (n = 54, 55, ...; 21 terms so far):

```
7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7
```

b-file for n = 1..74: `erdos160/b402186.txt` (its first 53 lines agree with the live entry).

**What each part rests on (state this in the submission).**

* `a(n) <= 7` for 54 <= n <= 74: a 7-colouring of {1..74} (restriction gives every smaller n), found by local search and
  verified by an independent script (`erdos160/verify.py`). It is
  `1 3 4 3 1 5 3 1 2 7 6 6 4 2 4 3 7 5 6 6 7 2 1 1 6 3 5 4 1 1 5 4 7 5 3 7 7 4 2 6 2 4 5 2 6 2 3 1 6 7 1 7 5 5 1 3 4 7 7 6 2 3 3 1 2 2 4 5 6 2 5 6 4 6 `
* `a(n) >= 7` for n >= 54: there is **no** 6-colouring of {1..54}. This is an exhaustive computer search (`erdos160/col6b.c`,
  4.25e9 nodes, all 43,036 tasks completed on 4 cores; checks in `erdos160/results.md`). It is **one program and has no
  certificate**; it reproduces the known thresholds for 3, 4 and 5 colours (12, 22, 35) and its propagation rules were
  tested against exhaustive completion. A second, independent implementation has not been run.
* Further terms: the longest 7-colourable interval is not known (≥ 74). The same search for 7 colours is out of reach
  (estimated tree size 2e15 to 4e15 nodes).

**Suggested comment.** Let N(k) be the largest n for which {1..n} has a k-colouring in which every 4-term AP has at least 3
colours; then a(n) = k iff N(k-1) < n <= N(k). N(3), ..., N(6) = 12, 22, 35, 53, and N(7) >= 74.

**Program** (verifies the first thresholds; k = 5, 6 need `erdos160/col6b.c`):

```
(Python)
def longest(k):
    col = []; best = [0]
    def ok(p):
        return all(len({col[p], col[p-d], col[p-2*d], col[p-3*d]}) >= 3 for d in range(1, p//3 + 1))
    def rec(p, used):
        best[0] = max(best[0], p)
        for c in range(min(used + 1, k)):
            col.append(c)
            if ok(p): rec(p + 1, max(used, c + 1))
            col.pop()
    rec(0, 0)
    return best[0]
print([longest(k) for k in range(1, 5)])  # [3, 3, 12, 22]
```

### New sequence (companion of A402186)

**NAME** Largest n such that the integers 1..n can be coloured with k colours so that every 4-term arithmetic progression
contains at least three distinct colours.

**DATA** (offset 1) `3, 3, 12, 22, 35, 53`

**COMMENTS** Inverse of A402186: a(k) is the largest n with A402186(n) <= k. a(7) >= 74 (a 7-colouring of 1..74 exists).
a(1) = a(2) = 3 because the progression 1, 2, 3, 4 needs three colours. a(3), a(4), a(5) agree with the thresholds visible in
A402186 (12, 22, 35); a(6) = 53 follows from A402186(53) = 6 and the exhaustive search above showing no 6-colouring of 1..54.

**CROSSREFS** A402186. **KEYWORD** nonn,hard,more. (Check that this sequence is still absent before submitting: searched
2026-11-27 for 3,12,22,35,53 with no match.)

Reproduce: `erdos160/README.md`.

---

## A066063 — Erdős problem 791 (smallest S ⊆ {0..n} with S + S ⊇ {0..n}): terms a(51)..a(212)

Current entry (2026-12-06): offset 0, 51 terms (n = 0..50, last term a(50) = 12), `more`; a(27)..a(50) by Rob Pratt (Aug 2020).
Its comment already says: "For n > 0, a(n) = 1 + the smallest i such that A001212(i) >= n" (Tim Peters, 2006), and A001212
(2-stamp postage-stamp problem) has 24 terms in the live entry: 2, 4, 8, 12, 16, 20, 26, 32, 40, 46, 54, 64, 72, 80, 92, 104,
116, 128, 140, 152, 164, 180, 196, 212. Nobody has applied the formula beyond n = 50, so the whole range up to A001212(24) = 212 is open to file.

**Derivation (checked, not just quoted).** For n >= 1 a set S ⊆ {0..n} with S + S ⊇ {0..n} must contain 0 and 1 (1 = 0 + 1 is the only way
to write 1). Then B = S \ {0} is a set of |S| - 1 positive integers in which every t in 0..n is a sum of at most two elements
(repetition allowed), i.e. a 2-stamp basis for the first n values, so |S| - 1 >= min{k : A001212(k) >= n}. Conversely a k-stamp basis
reaching m >= n gives S = {0} ∪ (B ∩ [1, n]) with at most k + 1 elements (stamps larger than n cannot help to form values <= n).
Hence a(n) = 1 + min{k >= 0 : A001212(k) >= n} with A001212(0) := 0; this is exact for every n.

**Check.** `oeis-programs/A066063/a066063_from_a001212.py` evaluates the formula; its values for n = 0..50 are exactly the 51 terms of
the live entry (including the 24 terms 27..50 that were found by integer programming), so the formula and the A001212 data are
consistent with an independent computation on that whole range.

**Terms** (n = 51..212, constant runs; the value v holds for n from A001212(v-2) + 1 up to A001212(v-1)):

```
a(n) = 12 for 47 <= n <= 54    a(n) = 17 for  93 <= n <= 104   a(n) = 22 for 153 <= n <= 164
a(n) = 13 for 55 <= n <= 64    a(n) = 18 for 105 <= n <= 116   a(n) = 23 for 165 <= n <= 180
a(n) = 14 for 65 <= n <= 72    a(n) = 19 for 117 <= n <= 128   a(n) = 24 for 181 <= n <= 196
a(n) = 15 for 73 <= n <= 80    a(n) = 20 for 129 <= n <= 140   a(n) = 25 for 197 <= n <= 212
a(n) = 16 for 81 <= n <= 92    a(n) = 21 for 141 <= n <= 152
```

Full b-file (n = 0..212): `oeis-programs/A066063/b066063.txt`. Suggested longer DATA line (97 terms, n = 0..96, 258 characters):
`1,2,2,3,3,4,4,4,4,5,5,5,5,6,6,6,6,7,7,7,7,8,8,8,8,8,8,9,9,9,9,9,9,10,10,10,10,10,10,10,10,11,11,11,11,11,11,12,12,12,12,12,12,12,12,13,13,13,13,13,13,13,13,13,13,14,14,14,14,14,14,14,14,15,15,15,15,15,15,15,15,16,16,16,16,16,16,16,16,16,16,16,16,17,17,17,17`

**Suggested comment:** "a(n) for n up to 212 follows from the formula above and the 24 known terms of A001212; a(n) for n > 212 needs A001212(25)."
Honest status: this is a derived extension, not a new computation; it rests on the correctness of the 24 published terms of A001212
(Challis, Robinson, Kohonen), which I did not recompute. `more` stays appropriate (A001212(25) is unknown).


---

## A382383 — number of distinct variances of nonempty subsets of {1..n}: terms a(44)..a(100)

Current entry (2026-12-06): offset 0, 44 terms (n = 0..43, last a(43) = 501739), keyword `nonn`; a(34)..a(43) by Bert Dobbelaere
(Apr 2025); the only program is a Python set-of-triples DP, which is the reason the table stopped at n = 43.  No b-file.
Not related to a hard open problem; it is a pure "more terms" contribution (companion of A382381/A382382 by the same author).

**Method (details in `oeis-programs/A382383/README.md`).** Variance is translation invariant, so D(n) = D(n-1) u V(n) where V(n) are the
variances of the subsets of {0..n-1} containing both 0 and n-1.  For X = {0, n-1} u Z the variance is Q/m^2 with m = |Z|+2,
Q = m*S2 - S1^2 (S1, S2 = sum, sum of squares of X).  The reachable (|Z|, sum Z, sum of squares of Z) are kept as bitsets over the sum
of squares (shift-or DP); new (m, Q) pairs are reduced to fractions and counted in a hash set.  `nvar.c`: n <= 100 in about 6 minutes, 6.3 GB.

**Checks.**  `nvar` reproduces all 44 published terms.  `nvar_check.c`/`nvar_check.py` recompute a(n) for one n at a time from the plain DP over
all subsets of {0..n-1} (no translation reduction, other table layout) with a numpy-based count of distinct fractions; **all 57 new terms n = 44..100 were recomputed
this way and agree** (see `checks_44_64.log`, `checks_61_100.log`, `checks_rest.log`; 0 mismatches).

**Terms a(44)..a(100):**

```
560638, 628129, 701063, 783564, 867499, 961060, 1062880, 1177616, 1295387, 1427362, 1565800, 1715627, 1873932, 2053144, 2238572, 2436145, 2639105, 2861797, 3102507, 3365074, 3634644, 3936115, 4249961, 4577084, 4921457, 5286764, 5669524, 6093688, 6522386, 6984472, 7463855, 7982330, 8514047, 9096806, 9704511, 10335253, 10983920, 11678899, 12399976, 13177276, 13964573, 14807098, 15701914, 16653765, 17606364, 18623731, 19685200, 20793923, 21930454, 23151019, 24388168, 25681978, 27016245, 28430541, 29904445, 31422855, 32985312
```

Full b-file n = 0..100: `oeis-programs/A382383/b382383.txt` (a(100) = 32985312).

**Suggested OEIS edits** (owner's account needed): add `%H ... Table of n, a(n) for n = 0..100` (b-file above), add `%E a(44)-a(100) from <owner>, Dec 2026`,
and the empirical comment "a(n)/n^5 decreases slowly: 0.00340 at n = 50, 0.00330 at n = 100 (not proved)".  The DATA field is already at the usual length
limit, so the extra terms belong in the b-file.


---

## A360192 — number of distinct means of nonempty subsets of the points {(x,y) : 1 <= x,y <= n}: terms a(18)..a(45) (and a(46).. in the b-file)

Current entry (2026-12-06): offset 1, 17 terms (last a(17) = 147314445; a(10)..a(17) by Zachary DeStefano, Jan 2023), keywords `nonn,more`;
"Two-dimensional analog of A135342".  No program in the entry.

**Method** (details and proofs of each step in `oeis-programs/A360192/README.md`): the subsets are *not* enumerated.  The x-sums of c points of a row
fill an integer interval; rows are independent, so for row counts (c_1..c_n) the total x-sum fills an integer interval whose end points depend only on
m = sum c_y and Q2 = sum c_y^2; for fixed (m, Sy = sum y c_y) these intervals are concentric, so only Q2min(m, Sy) matters (DP over rows).  Distinct means
are then counted as reduced triples (Sx, Sy, m)/gcd with a union-of-concentric-intervals argument and a coprimality filter.  O(n^7) per n; n = 45 in ~3 min.

**Checks.**  The program reproduces all 17 published terms.  A second program (`gridmeans_check.c`: bitset DP over all grid points, bitmap counting, no
interval lemma) agrees with the published terms for n = 1..16 and with `gridmeans` for n = 17, 18, 19, 20 (232788441 resp. 358866613, 541054165 for n = 18, 19, 20 from both programs;
see `check_gridmeans.log`).  Larger n are only computed by `gridmeans` (its interval lemma is proved in the README and verified by the check for n <= 20).

**Terms a(18)..a(45):**

```
232788441, 358866613, 541054165, 799544649, 1160231333, 1655990113, 2327987589, 3227496857, 4417521261, 5975099821, 7993489205, 10585015153, 13883755389, 18049256881, 23269688357, 29766366521, 37797802913, 47664995985, 59716234065, 74353823273, 92039290481, 113301466757, 138743072389, 169049857829, 204997823177, 247464792745, 297438282001, 356028441269
```

b-file n = 1..60 (a(46)..a(60) from `out46_60.txt`, 15 values, up to a(60) = 3556983701581): `oeis-programs/A360192/b360192.txt`.

**Suggested OEIS edits** (owner's account needed): `%H Table of n, a(n) for n = 1..60`, `%E a(18)-a(45) from <owner>, Dec 2026` (the b-file goes on to a(60)), and the empirical comment
"a(n)/n^8 = 0.021135 (n = 20), 0.021171 (n = 40), 0.021177 (n = 60), apparently converging to about 0.02118 (not proved)".  Keyword `more` can be removed
if the b-file is considered long enough.


---

## A372040 — Erdős problem 587 (smallest k such that {1..k} has an n-subset with no nonempty subset summing to a square): a(14) = 150, a(15) = 197

Current entry (2026-12-06): offset 1, 13 terms (last a(13) = 134, Charles R Greathouse IV, Apr 2024), keywords `nonn,hard,more`; the only program is a PARI
depth-first search that recomputes all subset sums at every node.  Erdős problem 587 (Erdős: a(n) << n^3; Nguyen-Vu: a(n) >> n^3/log^k n).

**Method** (details in `oeis-programs/A372040/README.md`).  Choose the elements in increasing (or decreasing) order and keep the set
F = { q - s : q a positive square, s a subset sum of the chosen elements incl. 0, q > s }, the integers that can no longer be added.  Adding y not in F
gives F' = F | (F >> y); entries above K*(1+#still to choose) are dropped.  Exact pruning (necessary conditions only): the number of still-free candidates
must be >= the number still to choose, and the remaining choices form a clique in the compatibility graph of the free candidates (k-core and greedy
colouring bounds).  "{1..K} contains a good n-set" is monotone in K, so a(n) is the first K where the exhaustive search finds a witness.  A square K is
equivalent to K-1 (K itself can never be used), which is why K = 196 shows exactly the node count of K = 195.

**Checks.**
* Regression: `sqsum4` and `sqsum2` reproduce all 13 published terms (none at a(n)-1, a witness at a(n)); `regress_sqsum4.log`, `regress_sqsum2.log`.
* Witnesses (exact, independent Python checker `check_witness.py`: all 2^n - 1 subset sums tested for being squares):
  a(14) <= 150: {26, 31, 52, 57, 62, 83, 88, 93, 114, 119, 124, 140, 145, 150};
  a(15) <= 197: {31, 57, 62, 83, 88, 93, 114, 119, 140, 145, 150, 166, 171, 176, 197}.
* Lower bounds: a(14) >= 150: `sqsum4 14 149` none, and independently the simple reference program `sqsum 14 149` (direct subset-sum bitsets, candidate
  filtering only; 5.95e8 nodes, 398 s) finds none.  a(15) >= 197: `sqsum4 15 K` none for K = 181..196 (`res_n15_v4.log`);
  independent re-run with `sqsum2 15 196` (different program: F-bitset DFS with only the free-count pruning, no clique/colouring bound): none, 1.85e9 nodes, 1643 s (`verify_n15_K196_sqsum2.log`).  So a(15) >= 197 is confirmed by two programs, a(14) >= 150 by two programs.

**Terms** (append to the DATA field):

```
150, 197
```

**Suggested OEIS edits** (owner's account needed): `%E a(14)-a(15) from <owner>, Dec 2026`; examples `a(14) = 150: {26, 31, 52, 57, 62, 83, 88, 93, 114, 119, 124, 140, 145, 150}`,
`a(15) = 197: {31, 57, 62, 83, 88, 93, 114, 119, 140, 145, 150, 166, 171, 176, 197}`.


---

## A260873 — lexicographically first sequence of positive integers, every nonempty subset of which has a distinct mean: a(19) = 115370650, a(20) = 439284730, a(21) = 1525404652

Current entry (2026-12-06): offset 1, 18 terms (last a(18) = 40000426; a(16)..a(18) by Michael S. Branicky, Aug 2023), keywords `nonn,more,hard`; the comment asks
whether lim a(n)/a(n-1) can be determined.  The entry has a Python program (all subset means in a set; far too slow for these sizes) and Sage scripts by Manfred Scheucher.

**Method** (details in `oeis-programs/A260873/README.md`).  Let T = {a(1) < ... < a(n)}.  An integer k > a(n) is *forbidden* iff two different nonempty subsets of
T u {k} have the same mean; since T itself is fine, at least one of the two contains k, and the possible equations are linear in k:
(B) mean(W) = (S_Y + k)/(|Y|+1) gives k = (|Y|+1) S_W/|W| - S_Y; (C) (S_Y + k)/(|Y|+1) = (S_Y' + k)/(|Y'|+1) with |Y| < |Y'| gives
k = ((|Y|+1) S_Y' - (|Y'|+1) S_Y)/(|Y'| - |Y|).  The program `lexmean.c` sorts the subset sums of T by subset size and, for each pair of sums that gives an integer k
in (a(n), R], sets a bit in a bitmap (R = 5 a(n) or so); a(n+1) is the first unmarked integer.  Work about 4^n / small factor (OpenMP).  a(21): n = 20 elements in the sieve,
2321 s wall on a heavily loaded 4-core machine; a(20): 394 s.

**Checks.**
* The sieve reproduces a(7)..a(18) of the live entry from the preceding terms (n = 6..17, `./lexmean 8 <first n terms>`).
* Validity of the new terms is checked by a different, definition-level program (`check_valid.py`: all 2^n - 1 subset means as reduced fractions in a dict):
  {a(1)..a(19)}, {a(1)..a(20)}, {a(1)..a(21)} are all valid (524287, 1048575, 2097151 subsets, all means distinct).  So the new terms are certainly *admissible*;
  that they are the *smallest* admissible values rests on the sieve (every k in between is forbidden by an explicit pair of subsets, so a mark can only be wrong through an
  implementation error), on its reproduction of the 12 published terms a(7)..a(18), and, for a(19), on the independent exhaustive scan `lexmean_scan.c`
  (hash set of all means, candidate by candidate; `scan_a19.log`, not finished when this was written — see the README for its state).  a(20) and a(21) are
  confirmed only by the sieve; nobody should call them proved before a second program has re-derived them.

**Terms** (append to the DATA field):

```
115370650, 439284730, 1525404652
```

Ratios a(n)/a(n-1) for n = 19, 20, 21: 2.884, 3.808, 3.472 (the sequence of ratios is irregular: 3.98 (n=18), 2.884, 3.808, 3.472).

**Suggested OEIS edits** (owner's account needed): `%E a(19)-a(21) from <owner>, Dec 2026`; `%o` program (C, sieve) as link to the README/source if wanted.
a(22) is being computed (see the README).


---

## A397559 / A397551 — relations among binomial(n,0), ..., binomial(n,floor((n-1)/2)): A397559 a(89)..a(150), A397551 a(57)..a(150)

Current entries (2026-12-06): **A397559** offset 1, 88 terms (`nonn`, Felix Huber, Jul 2026): number of inclusion-minimal balanced supports among b_i = binomial(n,i), 0 <= i <= m = floor((n-1)/2);
**A397551** offset 0, 57 terms n = 0..56 (`nonn,more`): number of repeated subset sums among b_0..b_m; a(n) = 0 iff A397559(n) = 0; conjecturally a(n) = Sum_R 2^f(R) over the primitive relations R.
Both come with a Maple program only (search tree with pruning |difference| <= partial sum); A397551 carries the remark that the conjecture was checked for n <= 55.

**Method / evidence** (full text: `oeis-programs/A397559/README.md`).
* A397559: depth-first search from the top index m downwards, signed partial sum d = sum_A - sum_B, prune when |d| exceeds the sum of all remaining b_i; a branch is a *balanced support* the first time d = 0;
  every minimal balanced support is found this way (it has no balanced top-down prefix), non-minimal hits are discarded at the end.  Exact integers (128-bit for n <= 126, 256-bit two's complement beyond, OpenMP).
  Search tree size 1.4e6 nodes at n = 88, 5e9 at n = 141, 1.2e10 at n = 150 (x1.156 per n).  The C program reproduces all 88 published terms; the 256-bit version agrees with the 128-bit one for n <= 110;
  an independent Python re-implementation with exact big integers agrees in count *and in node count* on n = 12, 22, 34, 35, 41, 52, 60, 61, 63; every support printed for n >= 57 is re-verified exactly
  (explicit partition A, B with equal sums, and no proper subset balanced; `verify_support.c`, 128-bit meet in the middle, 12 supports for 60 <= n <= 118, and exact Python for n = 141).  The zeros rest on the exhaustiveness of the search (no certificate).
* A397551: for n = 57..64 by direct enumeration of all 2^(m+1) subset sums (two programs: sort-and-compare in buckets, and a second implementation `binsums_check`); for all n up to 141 by the following exact
  theorem: *the repeated sums are exactly the sums sum_X + (1/2) sum_{i in S} b_i with S in FOUND(n) and X a subset of the complement of S*, where FOUND(n) is the set of balanced supports with a balanced partition without
  balanced top-down prefix (it contains all minimal supports but can also contain non-minimal ones).  Hence A397551(n) = sum_{S in FOUND(n)} 2^(m+1-|S|) provided the sums over subsets of each complement are
  injective and the families of different S are disjoint; both conditions are verified exactly for every nonzero n (`formula_cache.json`: "exact").  The formula reproduces all 28 nonzero published terms
  (n <= 56) and agrees with the direct enumerations at n = 57..64.

**Remark worth adding to A397551** (affects the *conjectured* formula, not the data): at n = 34, 35, 41, 52 the sum of 2^f(R) over the inclusion-minimal supports alone gives 2048, 8, 10240, 4194304, not the
published 2560, 12, 15360, 5242880; the missing summands come from non-minimal FOUND supports (e.g. n = 34: {8,...,15}, f = 9, and 2^10 + 2^10 + 2^9 = 2560).  So "Sum over primitive relations R of 2^f(R)" is exact
only if "primitive relation" is read as the author's list of relations R counted *with the overlaps* (unions of families), not as the set of minimal supports counted by A397559.  A short comment in the entry may help readers.

**Terms.**  A397559, a(89)..a(150) (nonzero: a(97) = a(103) = a(118) = a(141) = 1):

```
0,0,0,0,0,0,0,0,1,0,0,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,0,0,0,0,0,0,0,0,0
```

A397551, a(57)..a(78) (the DATA field has room for about these; nonzero a(60) = 512, a(61) = 134217728, a(63) = 64, a(73) = 167772160, a(74) = 268435456, a(78) = 34359738368, a(84) = 4096,
a(97) = 35184372088832, a(103) = 562949953421312, a(118) = 36028797018963968, a(141) = 147573952589676412928):

```
0,0,0,512,134217728,0,64,0,0,0,0,0,0,0,0,0,167772160,268435456,0,0,0,34359738368
```

The relations behind the nonzero terms (exact integers; f = m + 1 - |support|):
n = 61: C(61,25) + C(61,28) = C(61,26) + C(61,27), f = 27; n = 78: C(78,33) + C(78,36) = C(78,34) + C(78,35), f = 35; n = 97: C(97,42) + C(97,45) = C(97,43) + C(97,44), f = 45;
n = 103: C(103,38) + C(103,39) = C(103,40), f = 49; n = 118: C(118,52) + C(118,55) = C(118,53) + C(118,54), f = 55; n = 141: C(141,63) + C(141,66) = C(141,64) + C(141,65), f = 67;
n = 60, 63, 73, 74, 84 have larger supports (sizes 22 and 22; 26; 10 and 12; 9; 30) listed in `supports_nonzero.log`.

b-files: `oeis-programs/A397559/b397559.txt` (n = 1..150) and `b397551.txt` (n = 0..150); the sweep was stopped after n = 150 (1.2e10 nodes, 6 min on two loaded threads; each further n costs 1.16x more).

**Suggested OEIS edits** (owner's account needed): A397559: `%E a(89)-a(150) from <owner>, Dec 2026`, `%H` b-file; A397551: `%E a(57)-a(78) from <owner>, Dec 2026`, `%H` b-file,
and the remark above.


---

## A402145 — compositions of n with 1-based restricted growth whose reverse also has 1-based restricted growth: a(21)..a(400)

Current entry (2026-12-06): offset 1, 20 terms (last a(20) = 15333; Gus Wiseman, Nov 21 2026), keywords `nonn,more,new`; no program.

**Method** (proof in `oeis-programs/A402145/README.md`): a sequence is a 1-based restricted growth sequence iff its values are {1..M} and the first occurrences of 1, 2, ..., M appear in this order; the reverse has the property iff the last
occurrences appear in the opposite order.  So a composition qualifies iff first(1) < ... < first(M) <= last(M) < ... < last(1), which a left-to-right DP over (sum, current maximum / smallest closed value) counts in polynomial time
(0.2 s for n <= 400).

**Checks.**  The DP reproduces the 20 published terms; a direct brute-force enumeration from the definition (`brute.c`: forward growth enforced while building, reverse growth tested on each finished composition) agrees with the DP for all n = 1..34.

**Terms a(21)..a(40)** (append to the DATA field):

```
28452, 52927, 98705, 184545, 345904, 649941, 1224111, 2310738, 4371312, 8286064, 15736293, 29937560, 57047101, 108867855, 208047942, 398086254, 762600552, 1462457857, 2807372117, 5394048560
```

b-file n = 1..400: `oeis-programs/A402145/b402145.txt`.

**Suggested OEIS edits** (owner's account needed): `%H` b-file link "Table of n, a(n) for n = 1..400", `%E a(21)-a(40) from <owner>, Dec 2026`, and a `%o` program (the DP in `rgcomp.py`, ~30 lines of Python).
Empirical remark: a(n)/a(n-1) tends to 2 from below slowly (1.934 at n = 50, 1.9905 at n = 400), and a(n)/2^(n-1) decreases (0.0292 at n = 20, 0.00016 at n = 400).

---

## A402144 — sequences of length n covering an initial interval {1..m} that are not 1-based restricted growth sequences: a(9)..a(21) (and a(22).. in the b-file)

Current entry (2026-12-06): offset 1, 8 terms `0, 1, 8, 60, 489, 4480, 46416, 541695` (Gus Wiseman, Nov 2026), keywords `nonn,more,new`; the entry itself gives the formula below, but no terms beyond n = 8.

Formula in the entry: a(n) = A000670(n) - A000110(n) (Fubini number minus Bell number: every restricted growth sequence covers an initial interval, and the sequences covering an initial interval are counted by A000670).
The terms below are computed from this formula (`oeis-programs/A402144/fubini_minus_bell.py`: Fubini numbers by F(n) = sum_{k>=1} C(n,k) F(n-k), Bell numbers by the Bell triangle, exact integers).

**Checks.**  The formula reproduces the 8 published terms; the definition itself (brute force over all n^n sequences of length n, `fubini_minus_bell.py N brute`) agrees with the formula for n = 1..8, so the terms rely on the formula only for n >= 9.

**Terms a(9)..a(21)** (append to the DATA field; the data line then has 239 characters):

```
7066114, 102131588, 1621954003, 28087353998, 526830703944, 10641152071121, 230281808019308, 5315644201839208, 130370684164266097, 3385533981180039164, 92801581486586206076, 2677687744520225967743, 81124824523634257725070
```

b-file n = 1..200: `oeis-programs/A402144/b402144.txt`.

**Suggested OEIS edits** (owner's account needed): `%H` b-file link, `%E a(9)-a(21) from <owner>, Dec 2026`.  Because the sequence is a difference of two well-known sequences, the contribution is small, but the entry is flagged `more`.

---

## A382382 — least k such that {0..k} has an n-subset whose subsets of size >= 2 all have distinct variances: a(9) = 75, a(10) = 129

Current entry (2026-12-06): offset 1, 8 terms `0, 1, 3, 6, 11, 17, 27, 48` (Pontus von Broemssen, Mar 2025), keywords `nonn,more`; no program.  Lower bound a(n) >= A003022(n) (optimal Golomb ruler: size-2 subsets force distinct differences).
Full description, logs and programs: `oeis-programs/A382382/README.md`.

**Method.**  Depth-first search over X = {0 = x_0 < ... < x_{n-1} = k} for each exact span k (0 and the span k belong to X by translation).  For a subset Y with m elements, sum S1, sum of squares S2 the variance is (m S2 - S1^2)/m^2;
the integer key (m S2 - S1^2)(L/m)^2 with L = lcm(1..n) is variance * L^2, so equal variances <=> equal keys.  Every new element creates 2^depth new subset keys, all inserted into a hash table with undo (duplicate => prune).
Sound prunings: differences must be distinct (size-2 subsets), length bounds from the known smaller terms (the already chosen part and the part still to come are valid sets of smaller size), mirror symmetry x -> k - x.
**Existence for a fixed span is not monotone in k** (n = 9: spans 75, 76, 78, 80 exist but 77 does not), so every exact span between a(n-1) + 1 and the candidate must be tested separately.

**Results.**
* a(9) = 75: witness {0, 4, 15, 16, 25, 38, 67, 70, 75}; no valid 9-set has span k for 49 <= k <= 74 (`res_n9_v4.log`; the 8-element subset obtained by deleting the largest element has smaller span >= a(8) = 48, so k >= 49).
* a(10) = 129: witness {0, 4, 58, 60, 79, 92, 106, 109, 121, 129} (all 1013 subsets of size >= 2 have distinct variances, exact `Fraction` check in `check_witness.py`); no valid 10-set has span k for 76 <= k <= 128 (53 exhaustive exact-span runs `res_n10_v4_low.log`, `res_n10_v4_mid.log`, `res_n10_v4.log`;
  k <= 75 is excluded because deleting the largest element would give a valid 9-set of span < k <= 75).

**Checks.**  The program reproduces a(2)..a(8) (`none` below each a(n), `EXISTS` at a(n); `regress_2_8.log`).  A weaker-pruning version (`var3.c`) agrees with `var4.c` for every exact span at n = 7 (k = 20..45) and n = 8 (k = 40..65) and gave `none` on the spot values k = 80, 90, 100, 110, 120, 128 at n = 10
(`res_n10_v3_spot.log`); the first version (`var.c`, no length bounds or mirror reduction) independently found `none` for k = 111, 112, 115..118.  The witnesses are exact; the *lower bounds* (no valid set of smaller span) rest on the exhaustive searches and have no machine-checkable certificate.
The re-implementation `var_indep.cpp` (exact reduced fractions in a `std::set`, no hash keys, no pre-checks) was used for small n only.

**Terms** (append to the DATA field):

```
75, 129
```

**Suggested OEIS edits** (owner's account needed): `%E a(9)-a(10) from <owner>, Dec 2026`, `%o` program (C, link to `var4.c`).  a(11) was not attempted (about 50 times more nodes per span than n = 10, spans around 200).

---

## A401472 — Erdős problem 795, g(n) = largest subset of {1..n} with pairwise distinct subset products: a(44)..a(50)

Current entry (2026-12-06): offset 1, 43 terms (a(43) = 19; Seiichi Manyama, Oct 2026), keywords `nonn,hard,more`; no program; the comment gives a(n-1) <= a(n) <= a(n-1)+1 and a(p) = a(p-1)+1 for primes p.
Full description, logs, programs and certificates: `oeis-programs/A401472/README.md`.

**Method.**  SAT with counterexample-guided refinement (CEGAR): variables "c is in A" for c in {2..n}, a cardinality constraint |A| >= t, the primes p > n/2 forced into A (they lie in no multiplicative relation), and, as clauses, *circuits* (minimal sets D whose
subsets have two equal products, found by `circ.c` in every candidate set A that the solver proposes and checked exactly: "not all of D").  A model that is dissociated (all 2^|A| subset products distinct, exact integers) is a witness for g(n) >= t; UNSAT means g(n) < t.
One incremental CaDiCaL solver serves all n; g(n) = g(n-1) or g(n-1)+1 (decided one n at a time).

**Checks.**
* The runs reproduce all 43 published terms (n = 1..43).
* Lower bounds: the witnesses for n = 47, 49 (and all earlier "up" steps) are re-checked by an independent exact program (`verify_witnesses.py`; 21 witnesses, 0 failures):
  n = 47: {6, 14, 19, 21, 23, 25, 26, 27, 29, 31, 32, 33, 34, 37, 41, 42, 43, 44, 45, 47}, n = 49: {6, 10, 16, 17, 19, 23, 25, 27, 29, 31, 32, 33, 35, 37, 39, 41, 43, 44, 47, 48, 49}.
* Upper bounds: g(44), g(45), g(46) <= 19 (no dissociated 20-set), g(48) <= 20 and g(50) <= 21 are certified by LRAT proofs from CaDiCaL 2.1.2 that were accepted by the independent checker `erdos609/lrat_check` (streamed, not stored),
  for the CNFs of `oeis-programs/A401472/certs/` (every circuit clause is exactly verified to be a dependent set; both cardinality encodings (sequential counter and totalizer) for each of N = 44, 45, 46, 48, 50; see the README for what the certificate does and does not cover).
* The chain 19 (published) -> 19, 19, 19 -> 20 -> 20 -> 21 -> 21 uses only g(n-1) <= g(n) <= g(n-1)+1.

**Terms** (append to the DATA field):

```
19, 19, 19, 20, 20, 21, 21
```

Further terms: the search is still running for n >= 51 (each "no larger set" step now takes about 20-30 minutes on this machine, and the certificate steps a few minutes more).

**Suggested OEIS edits** (owner's account needed): `%E a(44)-a(50) from <owner>, Dec 2026`; a `%o` program (Python/PySAT CEGAR, link to `g795_inc.py`) or `%H` link.

---

## A399054 — distinct resistances of series-parallel circuits of n resistors of 1 or 2 ohm: a(16) = 148814488

Current entry (2026-12-06): offset 1, 15 terms `2, 6, 18, 52, 160, 520, 1752, 5942, 20458, 71492, 252322, 895248, 3196698, 11457038, 41226568` (Avdhoot Pande, Oct 2026; a(14), a(15) by Sean A. Irvine), keywords `nonn,more`; the entry has a Python program that builds all sets S_n of `Fraction`s (S_1 = {1, 2}; S_n = {x + y, x y/(x + y) : x in S_k, y in S_(n-k), 1 <= k <= n/2}).
Full description, logs and programs: `oeis-programs/A399054/README.md`.

**Method.**  `res.c`: S_n as a sorted-free list of 64-bit keys (reduced fraction p/q packed as `p << 24 | q`; the run-time check aborts if p needs more than 40 bits or q more than 24 bits; observed p <= 2^n, q <= (2^(n+1) - 1)/3), for every n all pairs (x, y) of S_k x S_(n-k), series and parallel value, binary gcd, open-addressing hash table with lock-free compare-and-swap insertion (OpenMP);
memory is bounded by *passes* (key-hash partition: pass b only inserts the candidates whose hash is b mod P, so the table needs |S_n|/P slots).

**Checks.**
* The program reproduces all 15 published terms (n = 1..15, `res_16.log`), and the plain Python version `ref.py` (the entry's program with integer pairs) reproduces n <= 11 and the numerator/denominator bounds used for the key packing.
* a(16) was computed twice with different parameters: P = 2 passes with 3 threads (148814488, `res_16.log`) and P = 3 passes with 2 threads (148814488, `res_16_P3.log`).  Both runs share the generator, so they test the partition/insertion machinery, not an independent generation of S_16;
  the generation is validated by the exact agreement with all 15 published terms (including the two computed by another author).

**Terms** (append to the DATA field):

```
148814488
```

a(17) (about 5.4e8 by the growth rate 3.6) needs about 8.5 GB and an hour with three passes; not yet run (see HANDOFF).

**Suggested OEIS edits** (owner's account needed): `%E a(16) from <owner>, Dec 2026`; `%o` program (C, link to `res.c`).

---
