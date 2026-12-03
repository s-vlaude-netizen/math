# erdos617/cegar — Latin-square nets and completions (K_{r²}, r = 6)

Idea: in a balanced r-colouring of K_{r²}, a "tight" colour is r disjoint K_r (a parallel class); t tight colours form a t-net of order r.
Fix the first colours to the rows (and columns, symbols) of an r×r grid or Latin square and let SAT colour the remaining pairs with the remaining colours.
For r = 6 at most 3 colours can be tight (no pair of MOLS of order 6).

| file | what it does |
|---|---|
| `latin_nets.py` | `python latin_nets.py n` enumerates the reduced Latin squares of order n (4, 56, 9408 for n = 4, 5, 6) and keeps one square per isomorphism class of nets (pynauty; main classes: 2, 2, 12); writes `latin_n<n>_<k>.txt`. For n = 6, k = 0 is the Z₆ table and k = 4 the S₃ table |
| `net_sat2.py` | `python net_sat2.py latin_n6_0.txt [--fixed 3] [--sbl] [--solver kissat404]`: fixes the rows (`--fixed 1`), rows+columns (2) or rows+columns+symbols (3, default) and asks the solver for a balanced colouring with the free colours on the free pairs. Two stages (numpy builds the 8.3M distinct free-pair sets, then the script re-executes itself and feeds the solver from a memory-mapped file); about 3 GB for `--fixed 3` at r = 6. `--sbl` adds lex-leader constraints for the vertex permutations that preserve the fixed classes (fixed = 1, 2). SAT writes the colouring as `.npy`; check it with `../cayley/verify_balanced.py` |
| `net_sat.py` | slower first version of the same encoding (pure Python set handling), kept for r ≤ 5 |
| `cegar_sat.py`, `findviol.c` | lazy-clause (CEGAR) search for a balanced colouring without any fixed structure; **not useful**: for r = 4 it needed 55% of all clauses and was far slower than the direct encoding |
| `core5.py` | unsatisfiable-core extraction used to look at why the non-group Latin square of order 5 has no completion (answer: dozens of local 6-sets, no clean reason) |

Calibration (r = 5, K₂₅): cyclic net completes (SAT, 1 s), the other net of order 5 does not (UNSAT, 1 s); rows+columns only: SAT 2 s; rows only: SAT 9 s (3.6 s with `--sbl`).
Results for r = 6 are in `../README.md` and `../../HANDOFF.md`.
