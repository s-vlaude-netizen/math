# A372040 — smallest k such that {1..k} has an n-element subset with no nonempty subset summing to a perfect square (Erdős problem 587)

Live entry (2026-12-06): 13 terms, `2, 3, 5, 8, 12, 18, 22, 34, 40, 62, 76, 85, 134` (a(13) by Charles R Greathouse IV, Apr 2024),
keywords `nonn,hard,more`.  This directory contains an exact solver and the new terms

    a(14) = 150      a(15) = 197

(see "Status of the evidence" for exactly what has and has not been double-checked).

## Reformulation and solver

A set S is *good* if no nonempty subset of S sums to a square.  a(n) = least K such that {1..K} contains a good n-set; "contains a good n-set"
is monotone in K, so a(n) is the first K at which the exhaustive search finds one, and every K below it must be refuted.

State of the DFS after choosing y_1 < ... < y_t (any order of choice works; the code uses ascending or descending order): the set
F = { q - s : q a positive square, s a subset sum of the chosen elements (including 0), q > s } is exactly the set of integers that
can no longer be added (adding x in F creates the subset sum q).  Adding y not in F gives F' = F | (F >> y) (shift by y).  Entries above
K*(1+remaining) can never fall back into [1, K] and are dropped, so the bitsets have about K*(1+n) bits.  Pruning (all are necessary
conditions, so the search stays exact): the number of still-free candidates must be at least the number still to choose;
two free candidates u, v can coexist only if v is not in F | (F >> u) ("compatibility graph" on the free candidates); the remaining
choices must form a clique in that graph, which gives k-core and greedy-colouring bounds.

* `sqsum.c`   reference version: direct bitset of subset sums, candidate filtering only (slow, simplest, used as the independent check).
* `sqsum2.c`  F-bitset DFS above, free-count pruning only.   `./sqsum2 n K [asc|desc] [R M]`
* `sqsum3.c`  adds the k-core bound.   `sqsum4.c` adds the greedy-colouring bound (fastest).   `./sqsum4 n K [R M]`
* `check_witness.py n K e1 .. en` exact checker for a claimed good set (all 2^n - 1 subset sums are tested for being squares).
* `brute.c` definition-level brute force for small n.  `regress.sh PROG` regression test against the 13 published terms
  (none at a(n)-1, exists at a(n)); logs `regress_sqsum4.log`, `regress_sqsum2.log`: **both pass for n = 1..13**.
* `run_k4.sh`, `run_specs.sh`: sweep drivers.  Logs: `res_n15_v4.log` (sqsum4, n = 15, K = 181..197), `results_n15.log`, `verify_*.log`.

## Results

| n | exhaustive search (no good n-set in {1..K}) | witness (good n-set in {1..a(n)}) |
|---|---|---|
| 14 | sqsum4: none for K = 149 | 150 145 140 124 119 114 93 88 83 62 57 52 31 26: OK (`check_witness.py`, max 150, total sum 1284) |
| 15 | sqsum4: none for K = 181..196 (K = 196 = 14^2 is equivalent to K = 195, because 196 itself is a square) | 176 197 145 171 140 166 150 119 114 93 88 83 62 57 31: OK (max 197, total sum 1792) |

K = 198 also has a witness (198 191 181 171 161 154 151 124 114 104 94 67 57 47 37), found in 17 s by `sqsum2 15 198 desc`.

## Status of the evidence (honest)

* The witnesses are verified exactly by an independent Python checker, so a(14) <= 150 and a(15) <= 197 are certain.
* The lower bounds a(14) >= 150 and a(15) >= 197 rest on exhaustive searches by `sqsum4` (the pruning rules are necessary conditions, argued above,
  and the solver reproduces all 13 published terms in both directions, also with `sqsum2`).
* **a(14) >= 150 independently confirmed** by the simple reference program: `./sqsum 14 149` -> none (5.95e8 nodes, 398 s), `verify_n14_K149_sqsum.log`.
* **a(15) >= 197 independently confirmed** by `./sqsum2 15 196 asc` (different program: F-bitset DFS with only the free-count pruning, no
  clique/colouring bound): none, 1853281876 nodes, 1643 s, `verify_n15_K196_sqsum2.log`.  (K = 196 = 14^2 is equivalent to K = 195.)
  So both new lower bounds are confirmed by two different programs and both upper bounds by explicit witnesses checked in Python.
