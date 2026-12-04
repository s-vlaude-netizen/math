# L(4) = 7: the computer-assisted proof, step by step

*Written 2026-12-03 as a readable summary of `README.md` (items 1-3 and 13-15), which has the details, numbers, logs and the history of dead ends; updated 2026-12-04 with the results of the audit (README item 17, `LEAN_PLAN.md`). Everything here is computer-assisted and was done by one author; read sections 3 to 5 before relying on it.*

**Notation.** L(k) is the maximum, over k-colourings of the edges of K_{2^k+1}, of the length of the shortest monochromatic odd cycle (the f(k) of Erdős problem 609; every k-colouring has a monochromatic odd cycle of length <= L(k)).
"Odd girth >= g" means no odd cycle of length < g. A k-colouring of K_{2^k+1} has no monochromatic odd cycle of length <= 7 iff every colour class has odd girth >= 9.

## 1. Lower bound L(4) >= 7

`results/k17_4colours_no_mono_C3_C5.txt` is a 4-colouring of K_17 (class sizes 37, 34, 33, 32) in which every class has odd girth exactly 7; `results/k17_circulant_odd_girth7.txt` is a Z_17-circulant one (four classes of 34 edges, odd girth 7).
`python verify_colouring.py FILE` checks both by breadth-first search, independently of every SAT encoding in this directory.

## 2. Upper bound L(4) <= 7: the chain

Suppose a 4-colouring of K_17 has odd girth >= 9 in every class (colours 0-3, the largest class is colour 0). We derive a contradiction.

1. **Small values.** The chain uses only that L(j) <= 7 for j = 1, 2, 3, i.e. every j-colouring of K_{2^j+1} has a monochromatic odd cycle of length <= 7. This is certified by DRUP proofs of fully explicit CNFs (`small_values_cert.py`: one colour per pair, one clause per colour and odd cycle of length 3, 5, 7, no auxiliary variables) accepted by `drup_check.c` and, converted to LRAT, by `lrat_check` (k = 3: 14 556 odd cycles, 1.14 million lemmas). (The exact values L(1) = 3, L(2) = 5, L(3) = 5, by hand and by SAT with five solvers plus the counting argument `l3_by_counting.py`, are not needed for the chain.)
2. **Pigeonhole lemma (README item 1).** Every class is non-bipartite: if b classes were bipartite, the 2^b sign patterns of their bipartitions cut the 17 vertices into 2^b cells, each cell a clique coloured with the other 4-b colours, and some cell has >= 2^(4-b)+1 vertices, which contradicts L(4-b) <= 7 (for b = 4: 17 > 16 cells).
   The same argument gives the clauses used below: every set of 2^j+1 vertices (j = 1, 2, 3) uses more than j colours.
3. **Edge counts (README items 2 and 17).** (a) *No non-bipartite graph on 17 vertices with odd girth >= 11 has >= 34 edges* (a bipartite graph has no odd cycle at all, and K_{8,9} has 72 edges, so non-bipartite is essential; the classes of the colouring are non-bipartite by step 2). Such a graph has an induced shortest odd cycle of length 11, 13, 15 or 17: four SAT instances (`edgebound_cert.py 17 11 34`, built by `edgebound.py`), all UNSAT, DRUP proofs accepted by `drup_check.c` (the same for >= 33 edges, which is the bound 32 of the literature). (b) The pullback of a labelling of the 17 vertices by Z_9 that uses all nine labels (all pairs with adjacent labels) has sum_a n_a n_(a+1) <= 41 edges: `check_profiles.py` evaluates the maximum 41 over all 12 870 compositions of 17 into 9 positive parts. The edge-extremal theorem of Caccetta-Jia / Lin-Ning-Wu (non-bipartite, odd girth >= 9: at most 41 edges; odd girth >= 11: at most 32), quoted in earlier versions of this file, agrees with (a) and (b) but is no longer used.
4. **The largest class.** It has at least 136/4 = 34 edges. It is non-bipartite (step 2); with odd girth >= 11 it would have at most 33 edges (3a); so its shortest odd cycle has length exactly 9, and a shortest odd cycle is induced. Number its vertices 0..8; the class is G_0.
5. **Lemma (README item 13, `lemma_hom_cegar.py`).** Every graph on 17 vertices with an induced 9-cycle 0..8, odd girth >= 9 and >= 34 edges has a homomorphism to the 9-cycle C_9 that is the identity on the cycle (a homomorphism of a 9-cycle to C_9 is a rotation or reflection, so composing with its inverse makes it the identity).
   Proved by CEGAR: a SAT instance for "such a graph exists", every graph found is mapped to C_9 by a second SAT call, and the clause "G has an edge between vertices whose labels are not adjacent in C_9" is added; the loop ends UNSAT after 7 993 blocking clauses. The clauses hold for every graph without such a homomorphism, so the final CNF (`results/lemma_hom_cegar_final.cnf.gz`) is itself the proof.
   *Consequence: every class has at most 41 edges.* A class has odd girth >= 9 and is non-bipartite (step 2). If it has >= 34 edges, its shortest odd cycle cannot be >= 11 (3a), so it is an induced 9-cycle and the lemma puts the class inside a pullback, which has <= 41 edges (3b).
6. **Profiles (README item 14).** Let phi: G_0 -> C_9 be the homomorphism, n_a = |phi^(-1)(a)| >= 1 (cycle vertex a has label a), and c = sum_a n_a n_(a+1). G_0 lies inside the "pullback" (all pairs with adjacent labels), so 34 <= |E(G_0)| <= c <= 41 (3b).
   Vertices whose labels form an independent set of C_9 are pairwise non-adjacent in the pullback, so all their pairs have colours 1-3, so there are at most 8 of them (step 1: a 3-colouring of K_9 has a monochromatic odd cycle of length <= 7). Up to the dihedral group of the 9-cycle this leaves **21 profiles** (n_0, ..., n_8) (`python oddcycle_c9_cubes.py --list`).
7. **The 21 SAT instances.** For a profile: cycle vertices 0..8, the 8 other vertices get the remaining labels in sorted order; cycle edges have colour 0; pairs with non-adjacent labels do not have colour 0; colours 1-3 have no odd closed walk of length <= 7 (walk encoding); at least 34 pairs of colour 0, at most 41 of each of colours 1-3 (consequence of step 5);
   the pigeonhole clauses of step 2; lex-leader symmetry breaking for outside vertices with equal labels and for the colour swaps (1 2), (2 3). About 19 000 variables and 256 000 clauses each. A solution of any instance would be a 4-colouring of K_17 with odd girth >= 9 in every class.
8. **Result.** All 21 instances are UNSAT (CaDiCaL 1.5.3: 4875 s of CPU in total; Kissat 4.0.4: all 21 UNSAT as well, 5295 s; with a different encoding, `cube_mitm.py`: 4 of 21 UNSAT so far). Contradiction, so L(4) <= 7, and with section 1, **L(4) = 7**.

## 3. What was checked, and how

| Part | Method | Certificate |
|---|---|---|
| L(1), L(2) | by hand | none |
| L(j) <= 7, j = 1, 2, 3 (what step 2 and step 6 use) | explicit CNFs without auxiliary variables, `small_values_cert.py` | DRUP proofs accepted by `drup_check.c` and, converted to LRAT, by `lrat_check` (k = 3: 14 556 odd cycles, 1.14 million lemmas) |
| exact values L(3) = 5 (not needed for the chain) | SAT with five solvers; `l3_by_counting.py` (enumerates the 1 897 triangle-free graphs on 9 vertices) | none (the counting program is code, not a certified proof) |
| no non-bipartite graph on 17 vertices with odd girth >= 11 and >= 34 edges (step 3a) | 4 SAT instances, `edgebound_cert.py 17 11 34` | DRUP proofs accepted by `drup_check.c` (also for >= 33 edges), and the same proofs as LRAT accepted by `lrat_check.c`; the generator `edgebound.py` is audited by `test_edgebound_cnf.py` (oracle comparison on 37 780 graphs) and `mutation_test_edgebound.py` (all 16 mutants that change the solutions detected) |
| maximum pullback size 41 (step 3b) | enumeration of all 12 870 compositions, `check_profiles.py` | none (a short computation) |
| lemma of step 5 | CEGAR; final CNF UNSAT for CaDiCaL, Kissat, Glucose 4, MapleChrono | DRUP proofs of CaDiCaL and Glucose 4 accepted by `drup_check.c` (my own checker), the CaDiCaL proof also as LRAT by `lrat_check.c`; `test_lemma_cnf.py`: the shipped CNF starts with exactly the clauses the current `lemma_hom_cegar.py` generates, all 7 993 blocking clauses are complements of pullbacks of labellings that are the identity on the cycle, the base clauses and the symmetry clauses agree with independent oracles (5 520 graphs against the oracle for the base clauses, 880 for the symmetry clauses, 0 mismatches); `mutation_test_lemma.py`: all 15 mutants of the generator that change the solutions and all 3 sound variants of the symmetry clauses are detected |
| the 21 instances | CaDiCaL and Kissat, all UNSAT; CaDiCaL with no symmetry-breaking clauses: 17 of the 21 cubes UNSAT so far, 0 SAT, 4 not finished at the time of writing (15716 s of CPU for those finished). CaDiCaL on a third encoding (meet-in-the-middle walks, totalizer cardinalities, no symmetry clauses; `cube_mitm.py`): 4 of 21 UNSAT at the time of writing, none SAT The independent solving path (`cube_indep_solve.py`) has not been run to an answer on a real cube yet. | DRUP proofs accepted by `drup_check.c` for 21 of 21, and as LRAT by `lrat_check.c` for 21 of 21 (table in README item 14) |
| encoding of the 21 instances | calibration: the same code with 7-cycles has 38 profiles, all SAT, colourings verified by `verify_colouring.py`; k = 3 versions; an oracle and a second CNF written separately (`cube_spec.py`); tests of the clause families of the real instance; 47 mutation tests | tests only (list below) |
| the chain of steps 1-8 | by hand | none; not formalised |

The tests of the encoding of the 21 instances (README item 17 has the details):

* `test_cube_symmetry.py`, `test_cube_walk.py`, `test_cube_cardinality.py` compare the lex-leader, walk and cardinality clauses of the real instance with independent oracles (0 mismatches).
* `test_cube_full.py`: an oracle written separately in `cube_spec.py` and a second CNF with explicit odd cycles agree with the real `build()` on the complete solution sets of three tiny analogues (1, 352 and 0 solutions; compared as sets), all 50 160 completions of freely chosen pairs in 360 cells around valid colourings of ten analogues (1 494 of them valid) and 4 220 sampled colourings at the real size N = 17, k = 4 (401 valid, all in the M = 7 analogue; the real M = 9 instance has no valid colouring), with 0 mismatches; the constants of `configure()` agree with the specification for 11 combinations of (k, N, M).
* The case list (21 profiles, maximum pullback size 41) was re-derived by independent code, `check_profiles.py`.
* `mutation_test_cubes.py` (47 deliberate faults of the generator and of the profile list): all 39 mutants that change the set of solutions or the case list were detected (by the first test that failed: the calibrations 19, the whole-instance test 14, the profile checks 5, the symmetry test 1), and 2 of the 8 equivalent ones as well (the walk-slice test asserts the layout of the clauses, the symmetry test the lex order); the 6 that survived change neither the solutions nor the case list (pigeonhole clauses for j = 1 dropped or for sets one element larger, which are implied by the rest; totalizer instead of sequential counter; fixed cells of a symmetry not skipped; inverse of a colour permutation replaced by the permutation; the minimum instead of the maximum as the representative of a profile orbit).

`drup_check.c` (about 200 lines, forward RUP checking with two watched literals) was tested on the proofs of four solvers for a pigeonhole instance, rejects a non-implied lemma, a truncated proof, and 20 of 30 proofs with a literal deleted from one lemma (the other 10 deleted literals left an implied clause).
It accepts a lemma only if unit propagation from its negation yields a conflict, and keeps only clauses implied by the formula, so mishandling deletions can make it reject a correct proof but not accept a wrong one.

## 4. What this does not show

* Nothing about L(k) for k >= 5 (the edge-count argument that forces an induced 9-cycle does not carry over) or about the asymptotics; the problem asks for the growth of L(k), which is open (Day-Johnson lower bound 2^(Omega(sqrt(log k))), Janzer-Yip upper bound O(k^(3/2) 2^(k/2)), the two as read from abstracts only).
* L is non-decreasing (glue two copies of a good colouring at a vertex, give the K_{2^k,2^k} between them a new colour), so L(k) >= 7 for all k >= 4; this is the only consequence for larger k.

## 5. Trust base

My own code (the encoders, `lemma_hom_cegar.py`, `drup_check.c`, `drup2lrat.c`, `lrat_check.c`, the oracles and tests), the SAT solvers as shipped in python-sat, and the hand-made chain of steps 1-8 (the arithmetic of the case list was re-derived by independent code). No published theorem is used any more (the edge-extremal theorem is replaced by step 3). Nobody else has re-implemented or re-read any of it; a formally verified proof checker (Lean 4 `bv_decide`, `cake_lpr`) has not been used yet, and neither has Lean for the chain itself (LEAN_PLAN.md, parts A.2, B, C: waiting for the owner's permission to download and run the toolchain).
What has been done against my own errors: two independent descriptions of the cube instance (`cube_spec.py`: an oracle by direct computation and a second CNF with explicit odd cycles) a second solving path built on the latter (`cube_indep_solve.py`; not yet run on a real cube) and a third encoding with its own walk clauses (meet in the middle; `cube_mitm.py`; all 21 cubes: 4 of 21 UNSAT at the time of writing, none SAT); mutation tests of all generators (47 + 20 + 19 + 11 deliberate faults, for the cube, lemma, edge-bound and third cube generator; every fault that changes the solutions was detected, and no over-constraining one survived); the cubes also solved without symmetry breaking (17 of 21 done at the time of writing, all UNSAT); and the UNSAT proofs checked by two checkers that share no code: `drup_check.c` (RUP replay with watched literals; all 21 cube proofs) and `lrat_check.c` (replay of the hints that `drup2lrat.c` computes; 21 of the 21 cube proofs and all other certificates). `test_lrat.py` tests the converter and the LRAT checker against a Python reference of the LRAT rules on 17 000 mutated proofs, and 17 deliberate faults of the checker's source were each detected by the tests (`mutation_test_lrat_check.py`).
*Reading list for a reviewer who wants to rely on as little of my testing as possible* (line counts of 2026-12-04): (1) the chain, section 2 above; (2) the specification of a cube, `cube_spec.py` (157 lines), and the list of the 21 profiles, `check_profiles.py` (86); (3) the generators of the three certified ingredients, `small_values_cert.py` (51), `edgebound.py` (85) and `lemma_hom_cegar.py` (160); (4) the proof checker `lrat_check.c` (170; the converter `drup2lrat.c` need not be read, since every hint is checked, so a wrong converter can only make a proof be rejected), or the older `drup_check.c` (207); (5) the encoding used for the certified cube proofs, `oddcycle_c9_cubes.py` (175), which is tied to (2) only by the tests of section 3, and the third encoding `cube_mitm.py` (83), a second short encoding of (2) without proofs; `verify_colouring.py` (29) for the lower bound. That is about 900 lines of code and the chain; the SAT solvers are not trusted for the certified parts (their proofs are checked) but are for the answers without proofs (the third encoding, the runs without symmetry clauses).
Literature: the arXiv abstracts and introductions of the recent papers on this problem, a web search and a third-party mirror of the erdosproblems.com entry (the original page returned HTTP 403) show no exact value of the function for any k; I found no earlier statement of L(4).

## 6. Reproduction

Needs `python-sat` (pysat; version 1.9.dev25 was used, with Python 3.13) and a C compiler (gcc 13.3). In this directory:

```
python run_audit.py                                            # the fast audit in one command (5 minutes; --all adds the heavy runs), see README item 17
python lemma_hom_cegar.py --min 34 --dump lemma.cnf            # about 1.5 min, UNSAT after 7 993 blocking clauses
python resolve_cnf.py lemma.cnf                                # re-solve with four solvers
gcc -O2 -o drup_check drup_check.c
python prove_cnf.py lemma.cnf lemma.drup glucose4 && ./drup_check lemma.cnf lemma.drup     # prints "s VERIFIED"
python oddcycle_c9_cubes.py --list                             # the 21 profiles
python oddcycle_c9_cubes.py --run 20 --solver kissat404        # one cube, UNSAT (2 to 9 minutes per cube)
mkdir -p /tmp/c && python cube_proof.py 20 --dir /tmp/c && ./drup_check /tmp/c/cube_20.cnf /tmp/c/cube_20.drup   # proof 0.3-0.4 GB, check 5-8 min
python test_cube_symmetry.py 20 6 0 3 --samples 400 ; python test_cube_walk.py 800 ; python test_cube_cardinality.py 300
python check_profiles.py --cli ; python check_profiles.py --cli --M 7     # case list re-derived independently (21 and 38 profiles)
python test_cube_full.py ; python test_lemma_cnf.py                       # whole-instance tests against cube_spec.py; audit of the lemma CNF
python mutation_test_cubes.py                                             # 47 mutants of the cube generator, about 40 minutes
python mutation_test_lemma.py ; python test_edgebound_cnf.py ; python mutation_test_edgebound.py     # 20 mutants of the lemma generator (1 min); audit of the edge-bound CNF; 19 mutants of its generator (1 min)
python oddcycle_c9_cubes.py --run 20 --nosym                              # a cube without symmetry-breaking clauses (about 10 minutes)
python edgebound_cert.py 17 11 34 --dir /tmp/c ; python small_values_cert.py --dir /tmp/c   # certificates for step 3a and step 1
gcc -O2 -o drup2lrat drup2lrat.c ; gcc -O2 -o lrat_check lrat_check.c ; python test_lrat.py     # DRUP-to-LRAT converter and LRAT checker with their tests (3 minutes)
./drup2lrat /tmp/c/cube_20.cnf /tmp/c/cube_20.drup | ./lrat_check /tmp/c/cube_20.cnf -     # the same cube proof as LRAT, checked in a pipe (about 5 minutes; the LRAT file would be 0.5 GB)
python cube_indep_solve.py 20                                              # a cube again with the independent CNF and lazily added odd cycles (long)
python cube_mitm.py 20                                                     # a cube again with the third encoding (meet-in-the-middle walks, own cardinalities, no symmetry clauses; 10 to 20 minutes)
python test_cube_mitm.py --quick ; python mutation_test_mitm.py             # tests of the third encoding against the oracle; its 11 mutants (a few minutes)
```
