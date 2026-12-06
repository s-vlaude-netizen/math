# A397559 and A397551 — relations among binomial(n, 0), ..., binomial(n, floor((n-1)/2))

Live entries (2026-12-06): **A397559** (offset 1, 88 terms, `nonn`): number of inclusion-minimal balanced supports among b_i = binomial(n,i), 0 <= i <= m = floor((n-1)/2)
(Felix Huber, Jul 2026); **A397551** (offset 0, 57 terms, n = 0..56, `nonn,more`): number of repeated subset sums among b_0..b_m (same author).

New here (all exact, see "Evidence"):

* **A397559(n) for n = 89..150** (one search per n, `primrel256`): zero except a(97) = a(103) = a(118) = a(141) = 1 (`b397559.txt`, n = 1..150).
* **A397551(n) for n = 57..150**: zero except
  a(60) = 512, a(61) = 134217728, a(63) = 64, a(73) = 167772160, a(74) = 268435456, a(78) = 34359738368, a(84) = 4096,
  a(97) = 35184372088832, a(103) = 562949953421312, a(118) = 36028797018963968, a(141) = 147573952589676412928 (`b397551.txt`, n = 0..150).
  n = 57..64 were also computed *directly* (all 2^(m+1) subset sums, two programs, `../A397551/`).

## Definitions and the search (`primrel.c`, `primrel256.c`)

A set S of indices is *balanced* if S = A u B (disjoint, not both empty) with sum_A b = sum_B b; a balanced S is *primitive* (A397559) if no proper subset is balanced.
DFS from the top index m downwards; d = sum_A - sum_B; the first chosen index goes to A (A <-> B symmetry); prune when |d| > r[k] = b_0 + ... + b_k;
when d = 0 after at least one chosen index, the support is recorded and the branch is not extended.  Every minimal balanced support is found (it has no
balanced top-down prefix); the recorded supports ("FOUND") that contain another recorded support are discarded at the end.  Nodes: 1.4e6 at n = 88, 3.4e7 at n = 110,
about 1.156x per extra n (6e8 at n = 130, 5e9 at n = 141, 1.2e10 at n = 150).  `primrel.c`: 128-bit (n <= 126); `primrel256.c`: 256-bit two's complement, OpenMP, n <= 241.

**Evidence for the A397559 values.**
(1) `primrel` reproduces all 88 published terms (`out_1_88.txt`, `published.txt`; 0.7 s in total).
(2) `primrel256` agrees with `primrel` for all n <= 110.
(3) `primrel_py.py`, an independent Python re-implementation with exact big integers, gives the same count *and the same node count* as the C program on every n tried (12, 22, 34, 35, 41, 52, 60, 61, 63).
(4) Every non-empty support list found for n >= 57 (n = 60, 61, 63, 73, 74, 78, 84, 97, 103, 118, 141: 13 supports) is re-verified exactly: `verify_support.c` (128-bit integers, meet in the middle; n <= 130) finds the partition (A, B) with equal sums
and checks for every element that the remaining ones admit no relation with coefficients in {-1, 0, 1}, i.e. that no proper subset is balanced (`verify_supports_c.log`: 12 supports, 0 problems); the n = 141 support (size 4) is checked with exact Python integers
(`run_verify_supports.py`).  (The pure-Python checker `verify_relations.py` is only usable for supports of size up to about 22: its subset-sum sets need 2^(size-1) entries.)  Example n = 141: C(141,63) + C(141,66) = C(141,64) + C(141,65).
(5) The zeros (and the completeness of the lists) rest on the exhaustiveness of the DFS, i.e. on (1)-(3); there is no certificate.

## From relations to A397551 (`a397551_formula.py`)

For a value sigma with at least two representations as a subset sum of b_0..b_m choose two different representations X1, X2 whose symmetric difference D has the smallest possible top index.
If D = A u B (A = X1 \ X2, B = X2 \ X1) had a balanced proper top-down prefix P, replacing B n P by A n P in X2 would give a third representation that agrees with X1 above a lower index,
contradicting the choice.  So D is a recorded support (a "FOUND" support: balanced, no balanced top-down prefix for this partition), and sigma = sum_X + h_D with X = X1 n X2 a subset of the complement
of D and h_D = (1/2) sum_{i in D} b_i.  Conversely every sum_X + h_S (S FOUND, X subset of the complement of S) has two representations.  Hence

    A397551(n) = | union over S in FOUND(n) of F_S |,   F_S = { sum_X + h_S : X subset of the complement of S },

and A397551(n) = sum_{S in FOUND(n)} 2^(m+1-|S|) as soon as (i) the sums over subsets of the complement of S are distinct for every S, which holds if no two FOUND supports are disjoint
(a balanced subset of the complement of S contains a FOUND support), and (ii) the families F_S are pairwise disjoint; (ii) is checked exactly for each pair by a second DFS
(F_S n F_T is non-empty iff sum e_i b_i = 0 has a solution with e_i = +-1 on S xor T, e_i = 0 on S n T, e_i in {0, +-2} elsewhere).
`a397551_formula.py n` prints the value and says whether (i), (ii) were verified.  For n with FOUND(n) empty the value is 0 (exact: a(n) = 0 iff A397559(n) = 0), for a single FOUND support it is 2^f exactly.

**Checks of the formula.**  It reproduces **all 28 non-zero published terms** (n <= 56, `formula_cache.json`), also at n = 34, 35, 41, 52 where several supports overlap
(3, 2, 4, 2 FOUND supports); and it agrees with the direct enumerations at n = 57..61 (and 62..64: see `../A397551/README.md`).
Remark for the entry: with *minimal* supports only, sum 2^f gives 2048, 8, 10240, 4194304 instead of the published 2560, 12, 15360, 5242880 at n = 34, 35, 41, 52;
the missing summands come from the non-minimal FOUND supports (n = 34: {8,...,15}, f = 9, 2^10 + 2^10 + 2^9 = 2560).

## Files

`primrel.c`, `primrel256.c` (+ `primrel256b.c`, which also prints all FOUND supports), `primrel_all.c`, `primrel_py.py`, `verify_relations.py`, `verify_support.c`, `run_verify_supports.py`, `a397551_formula.py`, `make_bfiles.py`,
`run_sweep.sh`, logs `out_1_88.txt`, `out_89_110.txt`, `out_256_111_160.log` (n = 111..150), `supports_nonzero.log`, `verify_supports_c.log`, `formula_cache.json`, b-files `b397559.txt`, `b397551.txt`.
Build: `gcc -O2 -o primrel primrel.c`; `gcc -O2 -march=native -fopenmp -o primrel256b primrel256b.c`.  Run: `./primrel N [-v]`, `./primrel256b N THREADS -v`.
