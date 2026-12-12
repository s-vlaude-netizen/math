# Lab notebook (chronological, including dead ends)

Session: Claude Code cloud session on branch `ccr-45aea721-98to3v`; everything lives in `conjectures/`.
Rules followed: only files under `conjectures/` were added; no shared file of the repository was
edited; nothing was pushed to other branches. Only sequence terms / search words were sent to OEIS
and the web.

Status labels (E0-E4, K) are defined in `METHOD.md`.

---

## P1. Greedy sets avoiding a*x + b*y = c*z  -- K (irregular)
* Code: `probes/greedy_eq.py` (reference), `probes/greedy/greedy.c`, `probes/greedy/scan_automatic.py`.
* Reproduces the Stanley-type sequence 0,1,3,4,9,10,12,13,27,...
* Scanned small (a,b,c) for automatic structure by counting the k-kernel (bases 2-7, N = 2^18, depth 32).
* Result: no robust automatic pattern; the scan itself hit time-outs at (1,1,4) and was abandoned
  after ~9 min. Nothing to claim.

## P2. Independence polynomials of all trees (nauty `gentreeg`)  -- partly known, data kept
* Code: `probes/trees_indep.py` and friends.
* All trees with n <= 16 have log-concave (hence unimodal) independence polynomials. This agrees
  with the (open) Alavi-Malde-Schwenk-Erdos unimodality question; no news.
* Ultra-log-concavity is **false** for trees (counterexamples found). "Subtree polynomial"
  unimodality/log-concavity is also false. Both killed.
* **Real-rootedness** (exact test, Newton screen + exact roots). Number of trees on n vertices with
  real-rooted independence polynomial, n = 2..15:

  `1, 1, 1, 2, 3, 4, 7, 14, 27, 45, 87, 173, 339, 691`

  OEIS search (terms only) returned 0 results. Total number of trees for comparison, n = 2..15:
  1,1,2,3,6,11,23,47,106,235,551,1301,3159,7741. The real-rooted fraction falls from 1/2 to ~9%;
  growth ratio of the count is ~2 per vertex. E0 only (no structure identified).

## P3. Caterpillars with real-rooted independence polynomial  -- data (new in OEIS as far as searched)
* Code: `probes/cater_rr.py`, `probes/cater_list.py`, `probes/cater/cater_screen.c`
  (the C Newton screen passes ~70% of vectors, so it is only a weak filter).
* Encoding: leaf vector (a_1..a_k) = number of pendant leaves on each spine vertex.
* Counts of real-rooted caterpillars on n vertices, n = 3..15:

  `1, 1, 2, 3, 4, 6, 10, 15, 21, 32, 52, 76, 114`   (OEIS search: 0 results)

* Observation: leaf counts >= 3 are rare. They occur only next to an end of the spine, e.g.
  (1,3,2), (2,4,2), (1,0,1,3,2), (2,2,3,2), (1,1,1,3,2), (1,0,0,0,1,3,2), (2,2,1,3,2); everything else
  (n <= 15) has all entries in {0,1,2}. Not yet turned into a precise statement.

## P4. Spiders (generalised stars)  -- **main lead**, see `spiders/README.md`
* Code: `probes/spiders/spiders.py`, `three_legs.py`, `scan3b.py`.
* Number of spiders with >= 3 legs and n vertices having real-rooted independence polynomial,
  n = 5..28: `1, 1, 2, 3, 5, 5, 7, 7, 15, 11, 13, 21, 17, 15, 32, 22, 25, 33, 29, 33, 49, 34, 33, 61`
  (OEIS: 0 results). n <= 13 re-computed independently (nauty trees + sympy exact): identical.
* Theorem 1 (consecutive legs S(p,p+1,r)) found from the table, then *proved* via the trigonometric
  parametrisation x = -1/(4cos^2 phi) of path polynomials and a weak-alternation lemma (E3).
* Exhaustive n <= 40: no real-rooted spider has a leg length repeated 3 times (Conj 6); real-rooted
  spiders with 7 legs exist (n = 25, 28, 31, ...) and one with 8 legs at n = 37, S(3,3,4,4,5,5,6,6).
* Doubled consecutive legs (Conj 8) behave like the single-consecutive family (Conj 7).
* Consecutive-leg family S(k..k+m-1): real-rooted for m = 3..6 and all k <= 40 (Conj 7).
* Held-out search (universal_search.py): 4951 non-consecutive pairs p <= q <= 100, r <= 250: only (2,4), (2,7), (4,8)
  survive; all other pairs fail at some r <= 7. A first version of this search wrote output only at the end and was
  killed by the 30-minute limit (nothing lost but time); the rerun skips the consecutive pairs and appends per pair.
* Inconclusive: `spiders/magic_points.py` (search for sampling grids behind the proof of Theorem 1 for the
  sporadic pairs; it tested the unreduced function, so it cannot detect even the proven case). The irregular sequence
  (15 at n = 13 followed by 11, 13, 21, 17) is a hint of arithmetic structure.
* 3-leg tables show infinite families and very sparse exceptional sets (details in `spiders/README.md`).
* Literature: the question "which trees are real-rooted" is posed as open (Galvin-Hilyard, Problem
  6.1, as reported by a web-fetch reading of arXiv:1701.02204); Bencs (arXiv:1703.05409) treats
  centipedes, caterpillars (Wang-Zhu), Fibonacci trees; Zhang-Tu (arXiv:2609.04694) show spiders are
  *stable* (all roots in Re z < 0), which is weaker. No classification of real-rooted spiders was found.

## P5. Subtraction games (Sprague-Grundy sequences)  -- K (messy / literature exists)
* Code: `probes/subtraction.c`. 3-element subtraction sets up to 40: preperiod/period tables
  were irregular; there is published work on 3-element subtraction sets, so no pursuit.

## P6. Sum-graphs G_S(n) (i ~ j iff i + j in S)  -- K (covered by OEIS / known)
* Code: `probes/sumgraph.py` (exact Hamiltonian path/cycle search, Posa rotations, certificate check).
* Squares: Hamiltonian path for all n >= 25 (A090461; proved by Gerbicz 2018). Fibonacci: windows
  matching A079734 after a mis-indexing bug was fixed (n in {F_k - 1, F_k} obstructions).
  Triangular numbers: A116980 shows zero arrangements for n = 4..9 and positive counts for
  n = 10..30 (the whole OEIS data range). Cubes / perfect powers: A399783 and related entries exist.
* Conclusion: thresholds for polygonal numbers are routine and mostly catalogued. Dropped.

## P7. Conjugacy-class covering numbers in S_n  -- K (literature + small-n artefact)
* Code: `probes/classcover/*` (Murnaghan-Nakayama character table, class-multiplication support
  mod three primes ~2^26, brute-force cross-check for n <= 8).
* Heuristic "covering number <= (reflection-length lower bound) + 2" held for n <= 13 but is
  contradicted by the literature (arXiv:2210.15354, 2305.04806: linear excess for large n). Killed
  before it became a "conjecture".

## P8. OEIS bulk data: multiplicativity scan  -- K (noise)
* Code: `mining/load_oeis.py`, `mining/mult_scan.py` (bulk files are *not* in the repo).
* 242,269 sequences with >= 30 terms -> 2,719 multiplicative -> 2,448 non-trivial -> 582 after
  crude name filters. The first 150 were all known families (continued fractions of sqrt, Moebius
  transforms, solution counts of x^k = 0 mod n, cycle counts of x^k mod n...). No interesting unlabelled
  multiplicative sequence found.

## P9. Rowland-type recurrences a(n) = a(n-1) + gcd(f(n), a(n-1))  -- K (known phenomenon)
* Code: `probes/rowland.py` (N = 20000; f = n, n+1, 2n, 2n+1, n^2, n(n+1)/2; a(1) = 1..40).
* Many (f, a(1)) give only differences 1 and primes, as in Rowland's 2008 recurrence (f = n, a(1) = 7
  is the classical case). For f = 2n the differences are constantly 2 (trivial). Nothing new claimed.

---

## P10. RH-defect of trees and spiders  -- the Opus 5.5 Hypothesis, see `opus55/README.md`
* Question: when a tree is not real-rooted, *how many* zero pairs leave the real line? delta(T) = (#non-real zeros)/2.
* Killed first: "delta is bounded by a function of the number of leaves" (3-leaf trees reach delta = 3 at n = 16,
  `opus55/defect_trees.py`, all trees n <= 16). Stars: delta(K_{1,m}) = floor((m-1)/2).
* 3-leg spiders: the table max_c delta(S(a,b,c)) (a <= 12, b <= 24, c <= 60) equals, in all 222 entries, a crossing number
  beta(a,b) suggested by a winding argument for the trigonometric form of I (`opus55/beta.py`).
* Held-out: a <= 10, b <= 30, c <= 3b+20 (14,325 polynomials) and a <= 20, 11 <= b <= 40, c <= 2b+20 (26,340): no
  delta > beta. Two pairs did not reach beta in range, (20,34) and (20,38); extending c to 200 they reach it at c = 91
  and 99 (a range artefact, not a counterexample). A third run (a <= 5, 31 <= b <= 60, c <= 2b+30; 11,475 polynomials): no violation, beta attained for all 150 pairs.
* beta = 0 exactly for b = a+1 and (2,4), (2,7), (4,8) (a < b <= 400), matching the independent brute-force search of P4.
* Extension to 4..9 legs (`opus55/multileg.py`, README section 8). First rule (cost floor(k/2) + a sign term): the upper bound held
  everywhere but it was not sharp for 5..8 legs (137 of 456 tuples, gap stays for d up to 160, so not a range effect). Diagnosis: the
  zeros where F_l and F_{l'-1} of two legs vanish together share a factor. Fix: divide it out locally. That fix was built on the
  failing data, so it was then tested on 1,328 new tuples (63,733 spiders): 0 violations; 14 tuples needed free legs up to ~100 to reach beta.

## Dead-end lessons
1. Check OEIS/literature *before* spending compute (P6, P7).
2. A pattern for n <= 13 is not evidence (P7).
3. Property-decision problems with 2-3 integer parameters (P4) produced the first structure that
   looks both new and checkable; prefer them.
4. Write results incrementally; never rely on a single end-of-run save.
