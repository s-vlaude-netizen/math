# Erdős problem 609 — the Erdős–Graham function

**Problem.** L(k) (called f(n) in the formal-conjectures file, ErdosProblems/609.lean) is the smallest ℓ such that every
k-colouring of the edges of K_{2^k+1} contains a monochromatic odd cycle of length ≤ ℓ. Equivalently
L(k) = max over k-colourings c of K_{2^k+1} of the length of the shortest monochromatic odd cycle of c.
The question is to estimate L(k). (Erdős–Graham 1975; Chung's problem 75.)

Known (read from the abstracts/introductions by a fetch agent; I did not check the proofs): L(k) ≥ 2^{Ω(√log k)} (Day–Johnson 2017),
L(k) = O(2^k / k^{1−o(1)}) (Girão–Hunter, arXiv:2412.07708), L(k) = O(k^{3/2} 2^{k/2}) (Janzer–Yip, arXiv:2506.14910). Neither of the
two recent papers states any exact small value.

## Small values computed here (SAT, `oddcycle_sat.py`, `oddcycle_cegar.py`)

| k | N = 2^k+1 | result |
|---|---|---|
| 1 | 3 | L(1) = 3 |
| 2 | 5 | L(2) = 5 (the pentagon colouring has no monochromatic triangle; every 2-colouring of K₅ has an odd cycle ≤ 5) |
| 3 | 9 | **L(3) = 5**: a 3-colouring of K₉ without monochromatic triangles exists; UNSAT (CaDiCaL, ≈ 190 s, no certificate) for "no monochromatic odd cycle of length ≤ 5" |
| 4 | 17 | **L(4) ≥ 7**: explicit 4-colouring of K₁₇ with no monochromatic triangle or pentagon, `results/k17_4colours_no_mono_C3_C5.txt`, all four classes have odd girth exactly 7 (checked by `verify_colouring.py`, independent of the SAT code) |

`python oddcycle_sat.py k L` (all cycles of length ≤ L as clauses) and `python oddcycle_cegar.py k L` (lazy cycle constraints) decide
"is there a k-colouring of K_{2^k+1} with no monochromatic odd cycle of length ≤ L". The UNSAT for k = 3, L = 5 should be
cross-checked with another solver before it is quoted (see `RESULTS.md` when that is done).

These are data points, not progress on the asymptotics: the gap between the Day–Johnson lower bound and the Janzer–Yip upper bound is enormous.
