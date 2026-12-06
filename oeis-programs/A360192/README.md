# A360192 — number of distinct means of nonempty subsets of the points {(x,y) : 1 <= x,y <= n}

Live entry (2026-12-06): 17 terms (n = 1..17, last a(17) = 147314445; a(10)..a(17) by Zachary DeStefano, Jan 2023), keywords `nonn,more`;
"Two-dimensional analog of A135342".  `gridmeans.c` computes a(n) *without enumerating subsets*, in time O(n^7) per n, and gives
a(18) = 232788441, a(19) = 358866613, a(20) = 541054165, a(21) = 799544649, a(22) = 1160231333, ... (all terms in `b360192.txt`).

## Why it works (exact, each step is elementary)

Write a subset as a vector of row counts c_y (0 <= c_y <= n) plus the choice of the x-positions inside each row.

1. *One row.*  c points chosen from {1..n} have x-sum equal to **every** integer between c(c+1)/2 and c(2n-c+1)/2.
2. *Independent rows.*  For fixed counts (c_1..c_n) with m = sum c_y, Sy = sum y*c_y, Q2 = sum c_y^2, the total x-sum Sx takes **every** integer in
   [L, H], L = (Q2+m)/2, H = (2nm+m-Q2)/2 (a Minkowski sum of integer intervals).
3. *Nesting.*  All these intervals have the same centre m(n+1)/2, so for fixed (m, Sy) the attainable Sx form the single interval belonging to
   Q2min(m, Sy) = min{ sum c_y^2 : sum c_y = m, sum y c_y = Sy, 0 <= c_y <= n }, computed by a DP over the rows (states (m, Sy)).
4. *Counting distinct means.*  The mean is (Sx/m, Sy/m); distinct means correspond to reduced triples (X, Y, m') = (Sx, Sy, m)/gcd(Sx, Sy, m), and a reduced
   triple occurs iff for some t >= 1 with t*m' <= n^2 the triple (tX, tY, t*m') is attained.  For fixed (m', Y') the attained X (over all t) are the union of
   concentric intervals, i.e. the largest one: those with |X - m'(n+1)/2| <= max_t (n m' - Q2min(t m', t Y')/t)/2.  Count the X in it that are coprime to
   gcd(Y', m') with a precomputed prefix function.  Total counting work O(n^5).

## Checks

* `gridmeans` reproduces **all 17 published terms**, which exercises every step above (including t > 1 and the coprimality filter).
* `gridmeans_check.c` is a second, independent program that does not use steps 1-3: bitset DP over all n^2 grid points
  (table[m][Sx] = bitset of Sy), then per reduced denominator m' a bitmap over (X, Y) filled from all attained triples (t | Sx, t | Sy,
  gcd(Sx/t, Sy/t, m') = 1) and counted by popcount.  `check_gridmeans.log`: agreement with `gridmeans` for every n = 11..20 (and with the published terms for n <= 17); n = 18, 19, 20 give 232788441, 358866613, 541054165 in both programs.
  It also reproduces the published terms for n = 1..10 (run by hand).
* Memory/time: `gridmeans` needs ~n^5 * 8 bytes (3.2 GB at n = 60); n = 45 took 188 s on 2 threads of a loaded machine, n = 60 about 2840 s (see `err46_60.txt`).
* Results: a(18)..a(60) (`b360192.txt`, n = 1..60); a(n)/n^8 = 0.021135 (n = 20), 0.021171 (40), 0.021177 (60).

Files: `gridmeans.c` (`gcc -O3 -march=native -fopenmp -o gridmeans gridmeans.c`; `./gridmeans NMAX [threads [NMIN]]`), `gridmeans_check.c`,
`out22.txt`, `out45.txt`, `out46_60.txt` (raw output), `b360192.txt` (assembled b-file).
