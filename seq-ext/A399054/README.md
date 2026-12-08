# A399054 — distinct resistances of series-parallel circuits of exactly n resistors, each 1 or 2 ohm

Live entry (read 2026-12-08): offset 1, 15 terms `2, 6, 18, 52, 160, 520, 1752, 5942, 20458, 71492, 252322, 895248, 3196698, 11457038, 41226568`,
keywords `nonn,more`.  Definition and the entry's own program: `S_1 = {1, 2}`, `S_n = { x + y, x*y/(x+y) : x in S_k, y in S_{n-k}, 1 <= k <= n/2 }`, `a(n) = |S_n|`.

The canonical session (`oeis-programs/A399054/` on branch `ccr-dc987561-gkuljz`) computed **a(16) = 148814488**.  This directory adds

| n | a(n) | hash table in P passes (`res.c`; for n = 18 its load-balanced count-only variant `res2.c`) | `rsp.cpp` (value-interval partition) |
|---|---|---|---|
| 16 | 148814488 | 148814488 (P = 2, 3 threads, 210 s; here and in the canonical session) | 148814488 (23 s on 4 threads) |
| 17 | **538606442** | 538606442 (P = 3, 3 threads, 899 s) | 538606442 (153 s on 2 threads) |
| 18 | **1953467712** | `res2.c` (count-only, P = 8): 1953467712 (2926 s on 4 threads, shared with other jobs) | 1953467712 (303 s on 4 threads, count only) |
| 19 | 7098727166 (one program) | not possible here (S_18 does not fit in memory next to a 4 GB table) | 7098727166 (`rsp_disk`, S_18 on disk, 2221 s on 4 threads shared with another job) |

Growth ratios a(n)/a(n-1): 3.598 (n=15), 3.610 (16), 3.619 (17), 3.627 (18), 3.634 (19): a smooth sequence, the differences of consecutive ratios are 0.012, 0.009, 0.008, 0.007.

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

What this does not show: no formal proof; a(16), a(17), a(18) each rest on two programs that share only the definition (and my reading of it, which reproduces the 15 published terms).
**a(18) is confirmed by the second program**: `res2` counted 244,181,332 / 244,169,651 / 244,190,188 / 244,189,762 / 244,175,604 / 244,176,039 / 244,191,985 / 244,193,151 new keys in its eight hash classes, total 1,953,467,712, the number `rsp` found by a completely different partition.  (`res2` also reproduces a(16) and a(17) on the way.)

**a(19) = 7098727166 rests on one program (`rsp_disk`)**, so it is *not* offered at the same level as a(16)..a(18).  What was checked: the run reproduces a(1)..a(18) first
(a(18) = 1953467712 again, this time with S_18 written to disk (15,627,741,696 bytes = 8 * a(18)) and read back through `mmap`, i.e. a third pass over the
n = 18 values through a different storage path); the n = 19 stage generated exactly 39,973,561,184 candidate pairs = 2 * sum_{k<=9} a(k) a(19-k) (every (k, x, y, operation)
once); no abort of the run-time checks (pair count per interval, value inside its interval, injectivity of v, numerators < 2^22 and denominators < 2^20; for
n = 19 the exact maxima are 2^19 and (2^20-1)/3 = 349525, and even the unreduced candidates stay below 2^22 and 2^20).  `rsp_disk` is `rsp` with only the storage changed
(tested at n = 17 with S_14, S_15, S_16 on disk: 538606442).  What would raise the level: an independent count of S_19 inside one value window, or the same count by a second algorithm
on a machine with more memory.

## `res2.c`: `res.c` with two changes that leave the algorithm alone

`res.c` ran at about 110 % CPU on 3 threads: the OpenMP loop over `A[i]` uses `schedule(dynamic, 256)`, so for k <= 5 (|S_k| <= 160) it is a single chunk and
one thread does 70 % of the pair generation (not a bug; values and memory are unaffected).  `res2.c` (diff in its header comment) flattens (i, block of 16384 j) into
one parallel loop (n = 17 in 458 s on 4 threads instead of 899 s on 3), counts but does not collect the last set (S_18 would need 16 GB), and uses 2e8 instead of
1.2e8 table slots per pass for n < NMAX.  It reproduces a(1)..a(17) and gives a(18) with `./res2 18 8 4` (P = 8 passes, about 10 GB, 49 min).

## Files

`res.c` (canonical, unchanged), `res2.c`, `rsp.cpp`, `rsp_disk.cpp`, `res_17.log/.err/.start` (the P = 3 run), `res_17_P4T4.*` (a second `res` run with P = 4 on 4 threads, stopped by me
after n = 16 because the independent program had already confirmed a(17) and the memory was needed for a(18)), `rsp_17.*`, `rsp_18.*`, `rsp_19.*`, `res2_18.*` (per-pass counts in the .err file).

Build: `gcc -O2 -march=native -fopenmp -o res res.c` ; `g++ -O2 -march=native -fopenmp -o rsp rsp.cpp`.  Run: `./res 17 3 3` ; `./rsp 18 4`
(needs about 11 GB for N = 18: S_1..S_17 are stored, 4.3 GB of them for S_17); `./rsp_disk 19 4 18 <dir>` (a(19): about 8 GB of RAM plus 16 GB of disk; 51 min with the cores shared with another job: n = 18 stage 673 s, n = 19 stage 2221 s).
