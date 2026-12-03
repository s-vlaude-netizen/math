# L(4) = 7: the computer-assisted proof, step by step

*Written 2026-12-03 as a readable summary of `README.md` (items 1-3 and 13-15), which has the details, numbers, logs and the history of dead ends. Everything here is computer-assisted and was done by one author; read section 7 before relying on it.*

**Notation.** L(k) is the maximum, over k-colourings of the edges of K_{2^k+1}, of the length of the shortest monochromatic odd cycle (the f(k) of Erdős problem 609; every k-colouring has a monochromatic odd cycle of length <= L(k)).
"Odd girth >= g" means no odd cycle of length < g. A k-colouring of K_{2^k+1} has no monochromatic odd cycle of length <= 7 iff every colour class has odd girth >= 9.

## 1. Lower bound L(4) >= 7

`results/k17_4colours_no_mono_C3_C5.txt` is a 4-colouring of K_17 (class sizes 37, 34, 33, 32) in which every class has odd girth exactly 7; `results/k17_circulant_odd_girth7.txt` is a Z_17-circulant one (four classes of 34 edges, odd girth 7).
`python verify_colouring.py FILE` checks both by breadth-first search, independently of every SAT encoding in this directory.

## 2. Upper bound L(4) <= 7: the chain

Suppose a 4-colouring of K_17 has odd girth >= 9 in every class (colours 0-3, the largest class is colour 0). We derive a contradiction.

1. **Small values.** L(1) = 3, L(2) = 5 (by hand), L(3) = 5 (SAT, five solvers; also a counting argument, `l3_by_counting.py`). So L(j) <= 7 for j = 1, 2, 3.
2. **Pigeonhole lemma (README item 1).** Every class is non-bipartite: if b classes were bipartite, the 2^b sign patterns of their bipartitions cut the 17 vertices into 2^b cells, each cell a clique coloured with the other 4-b colours, and some cell has >= 2^(4-b)+1 vertices, which contradicts L(4-b) <= 7 (for b = 4: 17 > 16 cells).
   The same argument gives the clauses used below: every set of 2^j+1 vertices (j = 1, 2, 3) uses more than j colours.
3. **Edge bounds (README item 2).** A non-bipartite graph on 17 vertices with odd girth >= 9 has at most 41 edges, and with odd girth >= 11 at most 32 edges (SAT, `edgebound.py`; both agree with the Caccetta-Jia / Lin-Ning-Wu theorem (n-2k+1)^2/4 + 2k-1 as quoted in arXiv:2508.16199, Thm 1.4; I did not read the original papers).
4. **The largest class.** It has at least 136/4 = 34 edges, more than 32, so its shortest odd cycle has length exactly 9 (not >= 11), and a shortest odd cycle is induced. Number its vertices 0..8; the class is G_0. Every class has <= 41 edges.
5. **Lemma (README item 13, `lemma_hom_cegar.py`).** Every graph on 17 vertices with an induced 9-cycle 0..8, odd girth >= 9 and >= 34 edges has a homomorphism to the 9-cycle C_9 that is the identity on the cycle (a homomorphism of a 9-cycle to C_9 is a rotation or reflection, so composing with its inverse makes it the identity).
   Proved by CEGAR: a SAT instance for "such a graph exists", every graph found is mapped to C_9 by a second SAT call, and the clause "G has an edge between vertices whose labels are not adjacent in C_9" is added; the loop ends UNSAT after 7 993 blocking clauses. The clauses hold for every graph without such a homomorphism, so the final CNF (`results/lemma_hom_cegar_final.cnf.gz`) is itself the proof.
6. **Profiles (README item 14).** Let phi: G_0 -> C_9 be the homomorphism, n_a = |phi^(-1)(a)| >= 1 (cycle vertex a has label a), and c = sum_a n_a n_(a+1). G_0 lies inside the "pullback" (all pairs with adjacent labels), so 34 <= |E(G_0)| <= c <= 41 (the pullback maps to C_9, is non-bipartite, so has <= 41 edges).
   Vertices whose labels form an independent set of C_9 are pairwise non-adjacent in the pullback, so all their pairs have colours 1-3, so there are at most 8 of them (L(3) = 5 < 9). Up to the dihedral group of the 9-cycle this leaves **21 profiles** (n_0, ..., n_8) (`python oddcycle_c9_cubes.py --list`).
7. **The 21 SAT instances.** For a profile: cycle vertices 0..8, the 8 other vertices get the remaining labels in sorted order; cycle edges have colour 0; pairs with non-adjacent labels do not have colour 0; colours 1-3 have no odd closed walk of length <= 7 (walk encoding); at least 34 pairs of colour 0, at most 41 of each of colours 1-3;
   the pigeonhole clauses of step 2; lex-leader symmetry breaking for outside vertices with equal labels and for the colour swaps (1 2), (2 3). About 19 000 variables and 256 000 clauses each. A solution of any instance would be a 4-colouring of K_17 with odd girth >= 9 in every class.
8. **Result.** All 21 instances are UNSAT (CaDiCaL 1.5.3: 4875 s of CPU in total; Kissat 4.0.4: all 21 UNSAT as well, 5295 s). Contradiction, so L(4) <= 7, and with section 1, **L(4) = 7**.

## 3. What was checked, and how

| Part | Method | Certificate |
|---|---|---|
| L(1), L(2) | by hand | none |
| L(3) = 5 | SAT with five solvers; `l3_by_counting.py` (enumerates the 1 897 triangle-free graphs on 9 vertices) | none (the counting program is code, not a certified proof) |
| edge bounds 41 and 32 | SAT (CaDiCaL), published theorem as quoted | none |
| lemma of step 5 | CEGAR; final CNF UNSAT for CaDiCaL, Kissat, Glucose 4, MapleChrono | DRUP proofs of CaDiCaL and Glucose 4 accepted by `drup_check.c` (my own checker) |
| the 21 instances | CaDiCaL and Kissat, all UNSAT | DRUP proofs accepted by `drup_check.c` for 21 of 21 (table in README item 14) |
| encoding of the 21 instances | calibration: the same code with 7-cycles has 38 profiles, all SAT, colourings verified by `verify_colouring.py`; k = 3 versions; `test_cube_symmetry.py`, `test_cube_walk.py`, `test_cube_cardinality.py` compare the clauses of the real instance with independent oracles (0 mismatches) | tests only |
| the chain of steps 1-8 | by hand | none; not formalised |

`drup_check.c` (about 200 lines, forward RUP checking with two watched literals) was tested on the proofs of four solvers for a pigeonhole instance, rejects a non-implied lemma, a truncated proof, and 20 of 30 proofs with a literal deleted from one lemma (the other 10 deleted literals left an implied clause).
It accepts a lemma only if unit propagation from its negation yields a conflict, and keeps only clauses implied by the formula, so mishandling deletions can make it reject a correct proof but not accept a wrong one.

## 4. What this does not show

* Nothing about L(k) for k >= 5 (the edge-count argument that forces an induced 9-cycle does not carry over) or about the asymptotics; the problem asks for the growth of L(k), which is open (Day-Johnson lower bound 2^(Omega(sqrt(log k))), Janzer-Yip upper bound O(k^(3/2) 2^(k/2)), the two as read from abstracts only).
* L is non-decreasing (glue two copies of a good colouring at a vertex, give the K_{2^k,2^k} between them a new colour), so L(k) >= 7 for all k >= 4; this is the only consequence for larger k.

## 5. Trust base

My own code (the encoders, `lemma_hom_cegar.py`, `drup_check.c`), the SAT solvers as shipped in python-sat, the arithmetic of the case analysis, and the quoted edge-extremal theorem for the two bounds that are otherwise only SAT results. Nobody else has re-implemented or re-read any of it.
Literature: the arXiv abstracts and introductions of the recent papers on this problem, a web search and a third-party mirror of the erdosproblems.com entry (the original page returned HTTP 403) show no exact value of the function for any k; I found no earlier statement of L(4).

## 6. Reproduction

Needs `python-sat` (pysat) and a C compiler. In this directory:

```
python lemma_hom_cegar.py --min 34 --dump lemma.cnf            # about 1.5 min, UNSAT after 7 993 blocking clauses
python resolve_cnf.py lemma.cnf                                # re-solve with four solvers
gcc -O2 -o drup_check drup_check.c
python prove_cnf.py lemma.cnf lemma.drup glucose4 && ./drup_check lemma.cnf lemma.drup     # prints "s VERIFIED"
python oddcycle_c9_cubes.py --list                             # the 21 profiles
python oddcycle_c9_cubes.py --run 20 --solver kissat404        # one cube, UNSAT (2 to 9 minutes per cube)
mkdir -p /tmp/c && python cube_proof.py 20 --dir /tmp/c && ./drup_check /tmp/c/cube_20.cnf /tmp/c/cube_20.drup   # proof 0.3-0.4 GB, check 5-8 min
python test_cube_symmetry.py 20 6 0 3 --samples 400 ; python test_cube_walk.py 800 ; python test_cube_cardinality.py 300
```
