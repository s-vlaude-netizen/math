# Erdős problem 617 — Erdős–Gyárfás balanced colourings

**Conjecture (Erdős–Gyárfás 1999).** For r ≥ 3, every r-colouring of the edges of K_{r²+1} has r+1 vertices that
miss a colour (equivalently: K_{r²+1} has no *balanced* r-colouring, one in which every (r+1)-set sees all r colours).
Known: r = 3, 4 (Erdős–Gyárfás), and — **found during this session, after my problem database had been cached** —
**r = 5**: Xia and Szeider, "Erdős–Gyárfás Balanced Five-Colorings", arXiv:2610.24484 (17 Oct 2026): no balanced
5-colouring of K₂₆, by SAT modulo symmetries plus cube-and-conquer (reported ≈ 2 500 core-hours of enumeration and ≈ 8 900
core-hours of certified refutation, DRAT proofs checked with drat-trim). I have read the abstract page and most of the HTML
version through a fetch agent, not the proof; treat it as the authors' claim. The general conjecture is still open
(r = 6, i.e. K₃₇, and beyond; whether K₃₆ has a balanced 6-colouring is stated as open in that paper's discussion).

So **r = 5 was not a target** for this repository any more; the work below was done before I found the paper and is kept
because it is small, reproducible, and calibrates the SAT tools.

## Files

* `sat617.py` — SAT encoding (pysat/CaDiCaL: `python3 -m venv v && v/bin/pip install python-sat`).
  `python sat617.py r [--n N]`. Variables x[e][c]; clauses: each edge exactly one colour, every (r+1)-set contains an edge of every colour;
  light symmetry breaking (colour order along vertex 0).
  Results here: r = 2: K₄ and K₅ satisfiable (K₅ = pentagon/pentagram, the reason for r ≥ 3); r = 3: K₉ satisfiable
  (balanced colouring, e.g. from AG(2,3)), **K₁₀ unsatisfiable in 42 s** (reproduces the Erdős–Gyárfás r = 3 case; no proof
  certificate was produced here). For r = 4 (K₁₇) the plain encoding is far too slow; Xia–Szeider report that kissat and CP-SAT also
  fail on it within an hour.
* `circ_balanced.c` — exact search for balanced colourings of K_N that are **circulant** (colour depends only on the
  difference ±d): partition the N/2 difference classes into r classes each with independence number ≤ r (branch and bound,
  exact cover). Result: none for (r, N) = (3, 9), (3, 10), (4, 16), (4, 17), (5, 25), (5, 26), (2, 5) has {1}{2}.
  (K_{r²} for r = 3, 4, 5 *does* have balanced colourings — AG(2,r) with two parallel classes merged — they are just not circulant.)
  `gcc -O3 -march=native -o circ_balanced circ_balanced.c; ./circ_balanced r [N]`.

## K₃₆ and r = 6: structured searches (this session, 2026-12-03)

Question: does K₃₆ have a balanced 6-colouring? (K_{r²} has one for every prime power r via AG(2,r); there is no plane of order 6.)
A balanced r-colouring of K_{r²} is the same as a decomposition into r graphs G_c each with α(G_c) ≤ r. Turán gives e(G_c) ≥ T = r²(r−1)/2 (= 90 for r = 6),
with equality iff G_c is r disjoint K_r ("tight"); the colour classes have total slack Σ(e(G_c) − T) = T. Two tight colours are two orthogonal partitions,
so t tight colours form a t-net of order r; for r = 6 at most t = 3 (no pair of MOLS of order 6, Tarry).

**What I did not find:** a balanced 6-colouring of K₃₆. **What was ruled out** (each statement is "no balanced 6-colouring of K₃₆ with this symmetry"):

| symmetry assumed | scope | method | result |
|---|---|---|---|
| Cayley colouring (colour of {x,y} depends only on {x⁻¹y, y⁻¹x}) | all 14 groups of order 36 | exhaustive C search `cayley/cayley_balanced.c`; independent SAT `cayley/cayley_sat.py` | none; C search complete in ≤ 61 s per group, SAT UNSAT in ≤ 4 s per group |
| invariant under a semiregular group Γ (2 orbits) | all 5 groups of order 18 | `cayley/semireg_sat.py` | none (UNSAT, ≈ 10 s each) |
| invariant under a semiregular group Γ (3 orbits) | Z₁₂ | `cayley/semireg_sat.py` | none (UNSAT, 282 s). Z₂×Z₆: stopped after 24 min without an answer. A₄, D₆, Dic₃ and the two groups of order 9 (4 orbits): not run yet |
| three tight colours = rows, columns, symbols of the Latin square of Z₆ (`latin_n6_0.txt`), the other 3 colours free | 1 of the 12 isomorphism classes of nets of order 6 | `cegar/net_sat2.py latin_n6_0.txt` (25 M clauses, two-stage, 4.5 GB) | **no answer**: CaDiCaL 1.5.3 ran about 2 h 05 min (09:55-12:00 UTC on 2026-12-03) and was then killed by me to free the cores for the Erdős 609 runs (neither SAT nor UNSAT; not proven UNSAT). The variant with 2 fixed colours (rows+columns; 33 M clauses, 5 GB) was killed by the kernel for lack of memory when three of these jobs ran together, and with 1 fixed colour was stopped; the other 11 nets were not run |

Cayley case in detail: Caro–Wei gives α ≥ N/(d+1), so every colour has degree ≥ r−1; the degrees sum to N−1 = r²−1, hence some colour has degree exactly r−1,
and α ≤ r then forces it to be r disjoint K_r, i.e. H∖{1} for a subgroup H of order r (equality case of Caro–Wei). The C search therefore fixes colour 0 = H∖{1} for each
subgroup H of order r and assigns the remaining inverse-closed classes to r−1 colours, each of degree ≤ 2r−2, pruning when a colour class *plus every unassigned class*
still has an independent (r+1)-set. The SAT check uses none of this: variables x[class][colour], one colour per class, and for every (r+1)-set containing the identity
(vertex-transitivity) and every colour the clause "some pair of the set has a class of that colour". Both programs reproduce the known small cases —
balanced Cayley colourings exist on Z₃², Z₂⁴, Z₄², Z₅² and not on Z₉, Z₁₆, Z₂₅ — and every colouring found is re-checked by `cayley/verify_balanced.py`
(brute force over all C(N, r+1) subsets, no symmetry used). The group tables (`cayley/groups.py`) were checked for the group axioms and for 14 pairwise distinct invariants
(element-order statistics, centre size, class number).

**Balanced colourings of K_{r²} are not all affine-plane colourings** (`tight_sat.py`, results in `results/`, each re-verified by brute force):
K₉ has balanced 3-colourings with 0, 1, 2 tight colours (edge counts 11/13/12, 9/12/15, 9/9/18); K₁₆ has balanced 4-colourings with 0, 1, 2, 3 tight colours
(e.g. 29/30/28/33, 24/26/31/39, 24/24/41/31, 24/24/24/48). For K₂₅ the cyclic 3-net (rows, columns, symbols of the Latin square of Z₅) completes to a balanced
5-colouring with colour sizes 50/50/50/68/82 — three tight colours and two irregular ones, so not an AG(2,5) colouring — while the other Latin square of order 5 (not a group table)
admits no completion (`cegar/net_sat2.py`, UNSAT in 1 s). Fixing only the rows and columns of the 5×5 grid (2 tight colours) leaves a completion with colour sizes 50/50/78/63/59 (SAT in 2 s), and fixing only the rows (1 tight colour) one with 50/78/56/59/57 (SAT in 9 s);
so K₂₅ has balanced 5-colourings with exactly 1, 2, 3 and (AG) 4 tight colours. A plain CDCL run for a K₂₅ colouring with no tight colour did not finish in 12 minutes (stopped; inconclusive).

**Literature check (2026-12-03, a handful of web searches and the two MathWorld pages "Balanced Edge Coloring" and "Erdős–Gyárfás Balanced Coloring Conjecture", both updated 2 Dec 2026; not a literature review):**
none of them says whether K₃₆ has a balanced 6-colouring (they stop at r = 5: "K₂₅ … is the largest complete graph admitting one"), none mentions balanced colourings of K_{r²}
that are not affine-plane colourings, and none mentions SAT searches other than Xia–Szeider. So I cannot say that the K₃₆ question or the non-rigidity observation above is new, only that I did not find it stated.

## Remark on K_{r²} and affine planes (hand argument, not computer checked)

If a balanced r-colouring of K_{r²} is built from AG(2,r) by merging two parallel classes, it does not extend by one vertex: a new vertex v
would need, for each of the r−1 untouched parallel classes, a full line of that class in its colour (to block every transversal), and the rest of its
edges (a single line of one of the two merged classes) cannot be completed — contradiction. This is only the affine-plane colouring, not a proof of the conjecture.
