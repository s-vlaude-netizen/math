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
| 3 | 9 | **L(3) = 5**: a 3-colouring of K₉ without monochromatic triangles exists; UNSAT for "no monochromatic odd cycle of length ≤ 5" with the explicit-cycle encoding (CaDiCaL, ≈ 190 s) and, independently, with the walk encoding (`oddcycle_walk.py`) on five solvers: CaDiCaL 0.5 s, MiniSat 0.7 s, Glucose4 1.3 s, Lingeling 2.8 s, MapleChrono 3.4 s; without the symmetry-breaking clauses CaDiCaL needs 313 s (all UNSAT; no proof certificates). **Also without SAT** (`l3_by_counting.py`, 3 s): by the pigeonhole lemma (item 1 below) all three classes of a colouring with no mono odd cycle <= 5 would be non-bipartite with odd girth >= 7; all 1897 triangle-free graphs on 9 vertices (count matches A006785) are generated, the maximum number of edges of a non-bipartite one with no pentagon is 12 (a unique graph, the blow-up of C_7 with two adjacent vertices doubled; this is also the Caccetta-Jia value (n-2k+1)^2/4+2k-1 = 12), so the three classes would each be this graph (3 * 12 = 36 = C(9,2)); of the 188 labelled copies of it edge-disjoint from a fixed first copy, none has an edge complement that is again this graph, so no such decomposition of K_9 exists |
| 4 | 17 | **L(4) ≥ 7**: explicit 4-colouring of K₁₇ with no monochromatic triangle or pentagon, `results/k17_4colours_no_mono_C3_C5.txt`, all four classes have odd girth exactly 7 (checked by `verify_colouring.py`, independent of the SAT code) |

`python oddcycle_sat.py k L` (all cycles of length ≤ L as clauses), `python oddcycle_cegar.py k L` (lazy cycle constraints) and
`python oddcycle_walk.py k L` (walk encoding, much smaller and faster, see below) decide
"is there a k-colouring of K_{2^k+1} with no monochromatic odd cycle of length ≤ L".

**Walk encoding** (`oddcycle_walk.py`): per colour c and length l < L a Boolean W_l(u,v) = "a walk of length l from u to v in colour c exists", with only the
implications edge ⇒ W₁ and W_l(u,v) ∧ edge_c(v,t) ⇒ W_{l+1}(u,t); the unit clauses ¬W_l(u,u) for odd l ≤ L forbid every monochromatic odd closed walk, which exists iff a monochromatic
odd cycle of length ≤ L exists. About 2·L·N³·k ternary clauses (112 737 clauses for k = 4, N = 17, L = 7) instead of all cycles (7·10⁶ heptagons per colour in K₁₇).
Symmetry breaking at vertex 0: its colour sequence to vertices 1..N−1 is non-decreasing, starts at 0 and rises by at most one per step (relabelling).
Sanity checks: k = 2: L = 3 SAT, L = 5 UNSAT; k = 3: L = 3 SAT, L = 5 UNSAT; k = 4, L = 5 SAT in 0.9 s, and that colouring is confirmed by the independent `verify_colouring.py` (shortest monochromatic odd cycle 7).

## k = 4: L(4) is 7 or 9 (2026-12-03; SAT-assisted, not a certified proof)

Notation: "odd girth ≥ g" = no odd cycle of length < g. A 4-colouring of K₁₇ with no monochromatic odd cycle of length ≤ L has odd girth ≥ L+2 in every colour class.

1. **Pigeonhole lemma.** Suppose a k-colouring of K_{2^k+1} has no monochromatic odd cycle of length ≤ L and L ≥ L(j) for all j < k. Then **every colour class is non-bipartite.**
   Proof: let B be the set of colours whose class is bipartite, b = |B| (fix a bipartition of each such class). The 2^b sign patterns cut the vertex set into 2^b cells; two vertices in the same cell
   cannot be joined by an edge of a colour in B, so each cell is a clique coloured with the k − b remaining colours. Some cell has at least ⌈(2^k+1)/2^b⌉ = 2^{k−b}+1 vertices, i.e. we get a (k−b)-colouring of K_{2^{k−b}+1}
   (impossible for b = k: 17 > 16 cells), which contains a monochromatic odd cycle of length ≤ L(k−b) ≤ L by the smaller cases. For k = 4 this uses L(1) = 3, L(2) = 5 (the 5-vertex case is easy by hand) and L(3) = 5 (SAT, above).
   As a by-product every colour class has independence number ≤ 8.
2. **Edge bound (SAT, `edgebound.py`).** The maximum number of edges of a non-bipartite graph on n vertices with odd girth ≥ g is, in all cases computed, n − 1 + ⌊(n−g+2)²/4⌋ (blow-up of C_g in which two adjacent vertices are replaced by independent sets of sizes ⌊(n−g+2)/2⌋, ⌈(n−g+2)/2⌉);
   computed by SAT for (n, g) = (7,5), (8,5), (9,7), (10,7), (11,7), (12,7) and (17,11); for (17,11): 32 edges exist, 33 do not (UNSAT for each possible shortest odd cycle 11, 13, 15, 17; 75 s). For (17, 9) the maximum is **41**: 41 edges exist (the blow-up of the 9-cycle with two adjacent classes of size 5; SAT instantly) and 42 is UNSAT when the shortest odd cycle has length 9 (`edgebound.py`, one SAT call, 1147 s); a shortest odd cycle of length >= 11 gives at most 32 by the (17, 11) result. So every non-bipartite graph on 17 vertices with odd girth >= 9 has at most 41 edges. **Both values (41 and 32) agree with the published edge-extremal theorem** for non-bipartite graphs without short odd cycles (Caccetta-Jia, Graphs Combin. 18 (2002); independently Lin-Ning-Wu, Combin. Probab. Comput. 30 (2021)), which I know only in the form quoted as Theorem 1.4 of Wang-Wang, arXiv:2508.16199 (page 3, read on 2026-12-03): a non-bipartite n-vertex graph with more than (n-2k+1)^2/4 + 2k-1 edges contains an odd cycle of length at most 2k+1. For n = 17 this gives 41 (k = 3, no odd cycle of length <= 7) and 32 (k = 4, no odd cycle of length <= 9); no condition on n is stated in that quotation, and I did not read the original papers. So these two bounds do not rest on my SAT runs alone. (A first attempt that looped over increasing thresholds for all cycle lengths at once timed out after 10 minutes.)
   *Warning:* I first wrote the bound down from memory as ⌊(n−g+2)²/4⌋ + g − 2, the SAT runs for n = 9..12 contradicted it; the formula stated in this item is what they support (it is also what the blow-up construction gives).
3. **Consequence: L(4) ≤ 9.** A 4-colouring of K₁₇ with odd girth ≥ 11 in every class would have four non-bipartite classes (item 1) of at most 32 edges each (item 2), i.e. at most 128 < 136 = C(17,2) edges. So L(4) ∈ {7, 9}, given L(3) = 5 and the SAT edge bound.
4. For odd girth ≥ 9 the same counting gives 4 · 41 = 164 ≥ 136 (41 is now SAT-verified, item 2), so it does **not** decide L(4) = 7 versus L(4) ≥ 9 (that is the SAT instance `oddcycle_walk.py 4 7`): L(4) = 7 iff it is UNSAT.
   Item 2 (the SAT-verified part) already shows that in a solution at least one class has shortest odd cycle exactly 9: four classes with shortest odd cycle ≥ 11 would have at most 4 · 32 = 128 < 136 edges.
5. **Making the SAT instance easier.** (`--cap 41` additionally bounds every colour class by 41 edges, which is valid by items 1 and 2.) The bipartite-class cases that item 1 excludes are pigeonhole-type and hard for CDCL solvers, so `oddcycle_walk.py --implied` adds them as clauses: for every set S of 2^j+1 vertices (j = 1, 2, 3) and every set J of j colours, some pair of S has a colour outside J
   (137 088 clauses for k = 4). Valid whenever the smaller L(j) are known (they are used only for L(j) ≤ L). Sanity checks: k = 3, L = 5 stays UNSAT (0.1 s); k = 4, L = 5 stays SAT (4.4 s).
6. `hom_cycle_sat.py n k m`: restricted search in which each colour class is required to map homomorphically to the odd cycle C_m (every pair has a colour c with φ_c(u) − φ_c(v) = ±1 mod m); SAT for (5,2,5), (9,3,5), (17,4,7) (58 s), no answer for (17,4,9) within 250 s. It decides nothing about the general question and was slower than the walk encoding, so it was not pursued.

7. **Split on structure (`oddcycle_c9.py`).** By items 1-3 at least one class has an induced 9-cycle (its shortest odd cycle has length exactly 9), so one may fix an induced 9-cycle 0-1-...-8-0 in colour 0 (27 chords not colour 0) and break the remaining symmetry
   (permutations of the 8 other vertices, the dihedral group of the 9-cycle, colours 1-3) with lex-leader constraints; this is an exact case split of the L = 7 instance (SAT = L(4) >= 9, UNSAT = L(4) = 7). Sanity checks: k = 4, L = 5 with a 7-cycle: SAT in 1.8 s (colouring verified by `verify_colouring.py`: all four classes odd girth 7); k = 3, L = 5, cycle 7: UNSAT.
   The L = 7 instance is the hard part: the plain, `--implied`, and fixed-9-cycle versions (CaDiCaL 1.5.3, Kissat 4.0.4) had all run for 40 to 90 minutes without an answer and were stopped. Four runs with the proven class-size cap (`--cap 41`: walk encoding and fixed-9-cycle split, each with CaDiCaL and Kissat) were started at 12:03 and 12:20 UTC on 2026-12-03 and had not answered at 12:50 UTC.
8. **Dead end: cubes by the largest class.** The largest class has >= 34 edges, so it is a dense non-bipartite graph with odd girth 9 and alpha <= 8 containing an induced 9-cycle. `enum_g0.py` enumerates these graphs (SAT with lex-leader, de-duplicated with pynauty) and `solve_cubes.py` would solve the 3-colouring of the complement for each. Not feasible: after 9 minutes the enumeration had produced more than 67 000 isomorphism classes
   and was still growing (labelled/class ratio about 2), and a test run of `solve_cubes.py` (building the instance plus the first five cubes) printed nothing within 200 s, so the cubes are not trivially easy either.
9. **Cyclic colourings.** A brute force over all 4^8 colourings of the 8 difference classes {±d} of Z_17 (`circ_odd9.py`; odd girth by BFS on (vertex, parity)) gives best odd girth 7: no Z_17-circulant 4-colouring of K_17 reaches odd girth 9.

10. **Prescribed automorphisms (`oddcycle_sym.py`, `sym_scan.py`).** Colourings invariant under a permutation sigma of the 17 vertices (optionally combined with a colour permutation pi, i.e. colour(sigma u, sigma v) = pi(colour(u, v))), SAT on one variable per pair orbit.
    Calibration: sigma = 17-cycle: L = 5 SAT, L = 7 UNSAT (agrees with item 9); sigma = 16-cycle + fixed point: L = 5 and L = 7 UNSAT. Scan for L = 7 over all 288 cycle types with order >= 3 and all 5 conjugacy classes of pi (1440 instances, 60 s each): **1427 UNSAT, 0 SAT, 13 timeouts**,
    all 13 with pi = identity and sigma of order 4 or 8 (cycle types 8,1^9; 4,4,2,2,2,2,1; 4,4,2,2,2,1^3; 4,4,2,2,1^5; 4,4,2,1^7; 4,4,1^9; 4,2^6,1; 4,2^5,1^3; 4,2^4,1^5; 4,2^3,1^7; 4,2,2,1^9; 4,2,1^11; 4,1^13). So a colouring with odd girth >= 9 in every class has no automorphism of order >= 3 outside these weakly constrained types (if it exists at all). The 13 timed-out instances were not re-run with a longer limit.

11. **Dead end: simulated annealing (`sa_oddcycle.c`).** Recolour one edge at a time, cost = number of monochromatic odd cycles of length <= L. It finds the k = 3, N = 9, L = 3 colouring but on the solvable k = 4, N = 17, L = 5 case every run ended at cost 1 (never 0) in 20 runs of 3·10⁶ moves and in 3 runs of 3·10⁷ moves with two temperature schedules, whereas SAT solves that case in about 2 s; so it was not used for L = 7.

These are data points, not progress on the asymptotics: the gap between the Day–Johnson lower bound and the Janzer–Yip upper bound is enormous.
