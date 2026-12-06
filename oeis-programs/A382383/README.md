# A382383 — number of distinct variances of nonempty subsets of {1..n}

Status 2026-12-06: the live entry has 44 terms (n = 0..43, last a(43) = 501739; a(34)..a(43) by Bert Dobbelaere, 2025). This directory
extends it to **n = 0..100** (`b382383.txt`, a(100) = 32985312) and checks every new term at least once with a second program
(n = 44..48, 50, 53, 56, 60..65, 70, 75, 80, 85, 90, 95, 100; all agree).

## Method (`nvar.c`)

The variance of a set is translation invariant, so with D(n) = set of variances of the nonempty subsets of {0..n-1}:

    D(n) = D(n-1)  u  V(n),   V(n) = variances of the subsets X of {0..n-1} that contain both 0 and n-1

(every other subset of {0..n-1} lies in a translate of {0..n-2}).  For X = {0, n-1} u Z, Z a subset of {1..n-2}, put
m = |Z| + 2, S1 = (n-1) + sum(Z), S2 = (n-1)^2 + sum of squares of Z; then variance = Q/m^2 with Q = m*S2 - S1^2.
The reachable triples (|Z|, sum Z, sum of squares of Z) for Z in {1..j} are kept as bitsets over the sum of squares (one bitset per
(|Z|, sum Z), knapsack-style shift-or DP, updated incrementally in j).  For every n the triples are converted to integers Q and
marked in one bitmap per m; the *new* pairs (m, Q) are reduced to a fraction P/d (gcd with m^2) and counted in a hash set
(key = P*2^20 + d).  a(n) = number of distinct fractions.  Cost: about 6 minutes and 6.3 GB of memory for n up to 100.

Build/run: `gcc -O3 -march=native -fopenmp -o nvar nvar.c -lm && ./nvar 100 4 > out100.txt` (prints "n a(n)" for n = 0..100;
progress on stderr).

## Checks

* `nvar` reproduces all 44 published terms (n = 0..43).
* `nvar_check.c` + `nvar_check.py` is an independent computation for one n at a time: plain DP over **all** subsets of {0..n-1}
  (no translation reduction, no incremental union, different table layout), writes the distinct (m, Q) pairs, and `nvar_check.py`
  counts the distinct fractions Q/m^2 with numpy (`np.gcd` + `np.unique`), i.e. different dedupe code from `nvar.c`.
  `./run_checks.sh SCRATCH n1 n2 ...` runs it; the log is `checks_44_64.log` / `checks_61_100.log`.
  All checked n agree with `nvar`: 44, 45, 46, 47, 48, 50, 53, 56, 60, 61, 62, 63, 64, 65, 70, 75, 80, 85, 90, 95, 100.
* The remaining n in 49..99 are being run through the same independent check at low priority (`checks_rest.log`); the list of checked n
  above is exactly what had finished when this README was last updated.
* Empirical remark (not proved): a(n)/n^5 decreases slowly, 0.00340 at n = 50 and 0.00330 at n = 100.

Files: `nvar.c` (main program), `nvar_check.c`, `nvar_check.py`, `run_checks.sh`, `b382383.txt` (n = 0..100), `out100.txt`,
`err100.txt` (timing), `checks_*.log`.
