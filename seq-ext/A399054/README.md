# A399054 — distinct resistances of series-parallel circuits of exactly n resistors, each 1 or 2 ohm

Live entry (read 2026-12-08): offset 1, 15 terms `2, 6, 18, 52, 160, 520, 1752, 5942, 20458, 71492, 252322, 895248, 3196698, 11457038, 41226568`,
keywords `nonn,more`.  Definition and the entry's own program: `S_1 = {1, 2}`, `S_n = { x + y, x*y/(x+y) : x in S_k, y in S_{n-k}, 1 <= k <= n/2 }`, `a(n) = |S_n|`.

The canonical session (`oeis-programs/A399054/` on branch `ccr-dc987561-gkuljz`) computed **a(16) = 148814488**.  This directory adds

| n | a(n) | `res.c` (hash table, P passes) | `rsp.cpp` (value-interval partition) |
|---|---|---|---|
| 16 | 148814488 | 148814488 (P = 2, 3 threads, 210 s; here and in the canonical session) | 148814488 (23 s on 4 threads) |
| 17 | **538606442** | 538606442 (P = 3, 3 threads, 899 s) | 538606442 (153 s on 2 threads) |
| 18 | **1953467712** | `res2.c` (count-only, 8 passes) is running, result below | 1953467712 (303 s on 4 threads, count only) |

Growth ratios a(n)/a(n-1): 3.598 (n=15), 3.610 (16), 3.619 (17), 3.627 (18).

## Two programs that share nothing but the definition

* `res.c` — copy of the canonical branch's program, unchanged.  Candidate (x, y) pairs of all S_k x S_{n-k} are generated, both values reduced with a
  binary gcd and inserted into an open-addressing hash table with compare-and-swap; the table is bounded by splitting the key hash into P passes.
* `rsp.cpp` — new.  Every S_k is kept as an array of reduced fractions *sorted by value*.  The value range is cut into disjoint intervals
  [c/2^40, c'/2^40); for one interval and one x, "x + y >= c/2^40" and "x*y/(x+y) >= c/2^40" are monotone in y, so the y whose series (parallel) value falls
  in the interval are a contiguous block of the sorted S_{n-k}, found by binary search with exact 128-bit arithmetic.  Only those pairs are generated,
  reduced, sorted and de-duplicated (v = floor(p*2^40/q) identifies a fraction because q < 2^20); the interval counts add up, and S_18 is *counted, never
  stored*.  An interval whose exact pair count (known from the binary searches before anything is generated) exceeds 4e7 is split in two.

## Checks of `rsp`

* Reproduces all 15 published terms and the canonical session's a(16) (counts for n = 1..13 in 0.9 s, up to 16 in 57 s on 2 threads).
* **Set equality**: `S_9` computed by `rsp` equals the set computed by the entry's own Python program (`fractions.Fraction`), 20,458 fractions.
* The number of generated candidate pairs equals `2 * sum_k |S_k| |S_{n-k}|` exactly for n = 15, 16, 17 (and 18, see log), i.e. every (k, x, y, operation) is
  generated once and only once; the program aborts if the pair count of an interval differs from the count predicted by the binary searches, if two
  different fractions have the same `v`, if a value falls outside its interval, or if a numerator needs more than 22 or a denominator more than 20 bits.
* For n = 16 and 17 it agrees with `res.c`, which uses a different partition, dedup, arithmetic and memory scheme.

What this does not show: a(18) rests on `rsp` alone (the only program here that can reach it); a(16) and a(17) rest on two programs each.
The confirmation of a(18) by a second, differently built program (`res2.c`, below) was started at 06:09 UTC; this paragraph is updated when it ends.

## Observation about `res.c` (not a bug)

`res.c` ran at about 110 % CPU on 3 threads: the OpenMP loop over `A[i]` uses `schedule(dynamic, 256)`, so for k <= 5 (|S_k| <= 160) it is a single chunk and
one thread does 70 % of the pair generation.  Chunk size 1 (or a collapse over (i, j) blocks) would give about 3x.  Values and memory are unaffected.

## Files

`res.c` (canonical, unchanged), `rsp.cpp`, `res_17.log/.err/.start` (the P = 3 run), `res_17_P4T4.*` (a second `res` run with P = 4 on 4 threads, stopped by me
after n = 16 because the independent program had already confirmed a(17) and the memory was needed for a(18)), `rsp_17.*`, `rsp_18.*`.

Build: `gcc -O2 -march=native -fopenmp -o res res.c` ; `g++ -O2 -march=native -fopenmp -o rsp rsp.cpp`.  Run: `./res 17 3 3` ; `./rsp 18 4`
(needs about 11 GB for N = 18: S_1..S_17 are stored, 4.3 GB of them for S_17).
