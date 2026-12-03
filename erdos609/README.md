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
| 3 | 9 | **L(3) = 5**: a 3-colouring of K₉ without monochromatic triangles exists; UNSAT for "no monochromatic odd cycle of length ≤ 5" with the explicit-cycle encoding (CaDiCaL, ≈ 190 s) and, independently, with the walk encoding (`oddcycle_walk.py`) on five solvers: CaDiCaL 0.5 s, MiniSat 0.7 s, Glucose4 1.3 s, Lingeling 2.8 s, MapleChrono 3.4 s; without the symmetry-breaking clauses CaDiCaL needs 313 s (all UNSAT; no proof certificates) |
| 4 | 17 | **L(4) ≥ 7**: explicit 4-colouring of K₁₇ with no monochromatic triangle or pentagon, `results/k17_4colours_no_mono_C3_C5.txt`, all four classes have odd girth exactly 7 (checked by `verify_colouring.py`, independent of the SAT code) |

`python oddcycle_sat.py k L` (all cycles of length ≤ L as clauses), `python oddcycle_cegar.py k L` (lazy cycle constraints) and
`python oddcycle_walk.py k L` (walk encoding, much smaller and faster, see below) decide
"is there a k-colouring of K_{2^k+1} with no monochromatic odd cycle of length ≤ L".

**Walk encoding** (`oddcycle_walk.py`): per colour c and length l < L a Boolean W_l(u,v) = "a walk of length l from u to v in colour c exists", with only the
implications edge ⇒ W₁ and W_l(u,v) ∧ edge_c(v,t) ⇒ W_{l+1}(u,t); the unit clauses ¬W_l(u,u) for odd l ≤ L forbid every monochromatic odd closed walk, which exists iff a monochromatic
odd cycle of length ≤ L exists. About 2·L·N³·k ternary clauses (112 737 clauses for k = 4, N = 17, L = 7) instead of all cycles (7·10⁶ heptagons per colour in K₁₇).
Symmetry breaking at vertex 0: its colour sequence to vertices 1..N−1 is non-decreasing, starts at 0 and rises by at most one per step (relabelling).
Sanity checks: k = 2: L = 3 SAT, L = 5 UNSAT; k = 3: L = 3 SAT, L = 5 UNSAT; k = 4, L = 5 SAT in 0.9 s, and that colouring is confirmed by the independent `verify_colouring.py` (shortest monochromatic odd cycle 7).

These are data points, not progress on the asymptotics: the gap between the Day–Johnson lower bound and the Janzer–Yip upper bound is enormous.
