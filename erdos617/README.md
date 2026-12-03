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

## Remark on K_{r²} and affine planes (hand argument, not computer checked)

If a balanced r-colouring of K_{r²} is built from AG(2,r) by merging two parallel classes, it does not extend by one vertex: a new vertex v
would need, for each of the r−1 untouched parallel classes, a full line of that class in its colour (to block every transversal), and the rest of its
edges (a single line of one of the two merged classes) cannot be completed — contradiction. This is only the affine-plane colouring, not a proof of the conjecture.
