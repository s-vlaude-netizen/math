# A372040 — a(16) = 201 (Erdős problem 587)

A372040(n) = least k such that {1..k} contains an n-element subset none of whose nonempty subsets sums to a perfect square.
Live entry (read 2026-12-08): 13 terms `2, 3, 5, 8, 12, 18, 22, 34, 40, 62, 76, 85, 134`, keywords `nonn,hard,more`.
The canonical session found a(14) = 150 and a(15) = 197 (`oeis-programs/A372040/` on its branch `ccr-dc987561-gkuljz`);
this directory adds

    a(16) = 201

and reproduces the two earlier terms (below).  Nothing has been submitted.

## Result

* **Upper bound a(16) <= 201.** The 16-set `201 198 191 161 171 181 151 124 114 104 94 67 57 47 37 10` lies in {1..201}; `check_witness.py`
  enumerates all 2^16 subset sums explicitly and finds no square (`OK ... max = 201 total sum = 1908`).
* **Lower bound a(16) >= 201.** There is no good 16-set in {1..200}.  (Monotone in K, so this also covers every smaller K.)
  Exhaustive searches by three programs with different pruning, all "none":

  | program | formulation / pruning | nodes | time |
  |---|---|---|---|
  | `sqsum4` (serial) | forbidden-set bitset F, compatibility graph, greedy-colouring bound | 225,048,774 | 222 s, 1 core |
  | `sqsum4p` (parallel, 4 threads) | the same search cut at depth 2 into 11,150 tasks | 225,048,774 (identical) | 55 s |
  | `sqsum2` (16 shares) | forbidden-set bitset F, free-count pruning only | 1,813,933,677 | 4 min on 4 cores |
  | `sqsum_sh` (shares of the plain solver) | **no forbidden-set trick**: keeps the full subset-sum bitset and tests it against the squares directly, candidate filtering only | see below | see below |

  `res_n16.log` has the first two, `res_n16_K200_sqsum2_shares.log` the 16 shares of the third.

## Why the numbers can be trusted (and what they do not show)

* The solvers were first run on the 13 published terms in this container: `sqsum4` reproduces "none at a(n)-1, exists at a(n)" for n = 1..13
  (`regress.sh`), and reproduces the node counts in the canonical branch's own logs exactly (n = 15, K = 181: 109,899,435 nodes).
* `sqsum4p` is `sqsum4` with the top two levels expanded by one thread and the subtrees handed to OpenMP threads.  Its node total equals the serial
  program's on every "none" case tried (n = 10..14 and n = 16, K = 200), so the parallelisation drops or repeats no part of the tree; it can resume
  from a checkpoint file and gives the same total.
* The shard filters of `sqsum2` and `sqsum_sh` were checked the same way: the shares of n = 14, K = 149 (`sqsum2`) and n = 12, K = 84 (`sqsum_sh`) sum to
  the unsharded node count plus exactly one root visit per extra share.
* The pruning rules of `sqsum4` are necessary conditions (read and re-derived: after choosing y only entries of F up to K*(need-1) can still matter;
  two free candidates are compatible iff v is not in F | (F >> u); a completion is a clique in that graph, so the colour count bounds its size).
* `sqsum2` and `sqsum4` share the forbidden-set formulation and one author.  The plain solver does not (see the table); its result is reported below.
* No formal proof and no certificate: a computer search by programs that were checked as described.

## a(14) and a(15) of the canonical session, reproduced here

`res_n14_n15.log` (this container, 2 threads while `res2` ran on the other cores):

| n, K | result here | canonical log | note |
|---|---|---|---|
| 14, 149 | none (`sqsum4p`, 19,221,556 nodes, 7 s) | "none" (plain `sqsum`, 595,031,350 nodes, a different program) | a(14) >= 150 |
| 14, 150 | EXISTS, witness `150 145 140 119 124 114 93 88 83 62 57 52 31 26` | same set | `check_witness.py`: OK, max 150 |
| 15, 196 | none (`sqsum4p`, 265,608,945 nodes, 168 s) | `sqsum4`: none, **265,608,945** nodes | node count identical to the canonical log |
| 15, 197 | EXISTS (`sqsum4`, 141,129,735 nodes), witness `176 197 145 171 140 166 150 119 114 93 88 83 62 57 31` | same witness, **141,129,735** nodes | `check_witness.py`: OK, max 197 |

So a(14) = 150 and a(15) = 197 are reproduced here (same programs, same node counts; the canonical session also checked them with the plain program / `sqsum2`).

## Files

`sqsum.c sqsum2.c sqsum3.c sqsum4.c check_witness.py regress.sh` — copied unchanged from the canonical branch (`oeis-programs/A372040/`);
`sqsum4p.c` (parallel + checkpoint/resume), `sqsum_sh.c` (plain solver plus a 3-line shard filter), `run_split.sh` (shard driver);
`res_n16*.log`, `ck_n16_K200_sqsum4p.txt` (the 11,150 per-task node counts of the parallel run).

Build: `gcc -O3 -march=native -o sqsum4 sqsum4.c`; `gcc -O3 -march=native -fopenmp -o sqsum4p sqsum4p.c` and run with `OMP_STACKSIZE=64M ./sqsum4p n K [threads] [GEN_D] [checkpoint]`.
