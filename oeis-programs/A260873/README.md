# A260873 — lexicographically first sequence of positive integers such that every nonempty subset has a distinct mean

Live entry (2026-12-06): 18 terms `1, 2, 4, 8, 16, 32, 104, 321, 1010, 3056, 9477, 29437, 91060, 286574, 919633, 2967499, 10043936, 40000426`
(a(16), a(17) by Michael S. Branicky Aug 2023, a(18) Branicky Aug 22 2023), keywords `nonn,more,hard`.

New terms found here: **a(19) = 115370650, a(20) = 439284730, a(21) = 1525404652**
(`sieve_a20.log`: wall 394 s; `sieve_a21.log`: wall 2321 s on a heavily loaded 4-core machine).  a(22) was started on 2026-12-06 16:01 UTC
(`run_a22.sh`, bitmap R = 5*a(21), about 1 GB, expected ~2.6 h loaded; result in `sieve_a22.log` if it has finished).

## Method: forbidden-value sieve (`lexmean.c`)

Let T = {t_1 < ... < t_n} be the first n terms (all nonempty subsets of T have distinct means).  For an integer k > t_n, T u {k} fails iff two
different nonempty subsets of T u {k} have the same mean.  Such a pair cannot lie inside T, so at least one of the two contains k.  If exactly one
contains k we are in case (B) below, if both contain k in case (C):

* (B) mean(W) = (S_Y + k)/(|Y|+1) for a nonempty W <= T and any Y <= T (Y may be empty):  k = j*S_W/m - S_Y  with j = |Y|+1, m = |W|;
* (C) (S_Y + k)/(|Y|+1) = (S_Y' + k)/(|Y'|+1) for Y, Y' <= T with |Y| = a < b = |Y'|:  k = ((a+1) S_Y' - (b+1) S_Y)/(b-a)
  (equal sizes would force S_Y = S_Y', i.e. a collision inside T).

(Subsets of T u {k} not containing k are subsets of T; subsets containing k are Y u {k}.)  The program lists the subset sums of T by size,
and for every pair of sums that gives an integer k in (t_n, R] marks it in a bitmap (R = factor * t_n); the next term is the smallest
unmarked k.  Work is about 4^n / (small factor); n = 19 (for a(20)) takes ~6 minutes on a loaded 4-core machine, n = 20 four times as much.

## Checks

* The sieve reproduces a(7)..a(18) of the live entry from the preceding terms (`python3` driver in the session log; run
  `./lexmean 8 <first n terms>` for n = 6..17: prints exactly the published next term).
* `check_valid.py t1 .. tn`: exact definition check that all 2^n - 1 subsets have distinct means (reduced fractions in a dict).
  It confirms that {a(1)..a(19)}, {a(1)..a(20)} and {a(1)..a(21)} are valid (524287, 1048575 resp. 2097151 subsets).  So the terms are *valid*;
  minimality is the part that depends on the sieve.
* Soundness of the sieve's marks: every marked k comes with an explicit pair of different subsets of T u {k} having the same mean (case (B):
  W and Y u {k} are different because k > t_n is not in W; case (C): the two subsets have different sizes), so a mark can only be wrong through an
  implementation error (overflow: all intermediate values stay below 2^63, the largest is about 22 * 3e10 for n = 21).  The completeness of the marks
  (no k below the reported term is valid) is exactly what the reproduction of a(7)..a(18) and the independent scan test.
* `lexmean_scan.c`: independent definition-level scan: for each candidate k in (t_n, U] it looks for a collision between some mean of Y u {k}
  and the hash set of all means of T (step 1), then runs a full duplicate check for the survivors (step 2).  Self-tested on a(10), a(11)
  (finds exactly the published term as the only VALID survivor).  The full scan of (40000426, 115370650] for a(19) is `scan_a19.log`
  (long: ~1e11 hash probes); an empty log means it had not finished when this README was written.
