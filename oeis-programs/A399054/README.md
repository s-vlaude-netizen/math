# A399054 — distinct resistances of series-parallel circuits of exactly n resistors, each 1 or 2 ohm

Live entry (2026-12-06): offset 1, 15 terms `2, 6, 18, 52, 160, 520, 1752, 5942, 20458, 71492, 252322, 895248, 3196698, 11457038, 41226568` (Avdhoot Pande, Oct 2026; a(14), a(15) by Sean A. Irvine), keywords `nonn,more`.
The entry has a Python program (all sets S_n of `Fraction`s; exponential memory).

Definition used (identical to the program of the entry): S_1 = {1, 2}; S_n = { x + y, x y/(x + y) : x in S_k, y in S_{n-k}, 1 <= k <= n/2 }; a(n) = |S_n|.

**New term: a(16) = 148814488** (see "Checks" for what supports it).

## Program `res.c`

`./res NMAX [P] [threads]` prints `n |S_n|` for n = 1..NMAX.  Each S_n is stored as a list of 64-bit keys `p << 24 | q` (reduced fraction p/q; observed p <= 2^n and q <= (2^(n+1) - 1)/3, so for n <= 20 both fit easily; `mk()` aborts the program if a numerator needs more than 40 bits or a denominator more than 24 bits).  For each n, all pairs (x, y) of S_k x S_{n-k} (k = 1..n/2) are generated, both the series and the parallel value are reduced with a binary gcd and inserted into an open-addressing hash table with lock-free
compare-and-swap insertion (OpenMP).  The memory is controlled by *passes*: with P passes only the candidates whose key hash falls into pass b (`(h >> 40) % P == b`) are inserted in pass b, so a table for |S_n|/P entries is enough
(the generation, including the gcds, is repeated in each pass).  The distinct keys of all passes are concatenated into S_n.
Build: `gcc -O2 -march=native -fopenmp -o res res.c`.  `ref.py N` is a plain Python version of the entry's program (with integer pairs instead of `Fraction`) that also prints the largest numerator and denominator (n <= 11 or so).

## Checks

* `res` reproduces all 15 terms of the entry (n = 1..15, `res_16.log`); `ref.py` reproduces n <= 11 and the numerator/denominator bounds p <= 2^n, q <= (2^(n+1) - 1)/3 used for the key packing (observed for n <= 11; the program checks the bound at run time for every key it creates).
* a(16): computed with 3 threads and P = 2 passes (`res_16.log`: 148814488, 531 s for n = 16); an independent second run with a different pass count and thread count (P = 3, 2 threads, `res_16_P3.log`) gives the same number 148814488 (664 s for n = 16).
  The two runs use the same generator, so they test the multi-pass hash partition and the lock-free insertion (different partitioning of the keys, different thread interleavings), not the generation of the candidate set itself; the latter is validated by the exact agreement with the 15 published terms (computed by an unrelated program: the entry's `Fraction` code, and Sean A. Irvine's values for a(14), a(15)) and with `ref.py` for n <= 11.
* Growth: the sizes |S_n| grow by a factor of about 3.6 per step (a(16)/a(15) = 3.61), consistent with the ratios of the published terms (a(15)/a(14) = 3.60).
