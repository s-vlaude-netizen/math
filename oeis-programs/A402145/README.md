# A402145 — compositions of n with 1-based restricted growth whose reverse also has 1-based restricted growth

Live entry (2026-12-06): offset 1, 20 terms `1, 1, 1, 2, 3, 5, 8, 13, 22, 38, 67, 120, 217, 395, 722, 1324, 2434, 4485, 8283, 15333` (Gus Wiseman, Nov 21 2026), keywords `nonn,more,new`.
A 1-based restricted growth sequence (RGS) is a sequence with a_1 = 1 and a_i <= 1 + max(a_1..a_{i-1}).

**New here: a(21)..a(400)** (`b402145.txt`; first new terms 28452, 52927, 98705, 184545, 345904, 649941, 1224111, 2310738, 4371312, 8286064, ...), computed in 0.2 s by a polynomial-time DP.

## Characterisation (why a DP is possible)

Let a = (a_1, ..., a_j) be a sequence of positive integers (a composition of n if the sum is n).

* a is a 1-based RGS  <=>  its set of values is {1, ..., M} and the first occurrences satisfy first(1) < first(2) < ... < first(M).
  (=>) The records (values exceeding all earlier ones) are 1 = r_1 < r_2 < ... and each record is at most 1 + the previous maximum, hence exactly 1 + the previous record; so the records are 1, 2, ..., M in this order, occur at the first occurrences,
  and every value <= the current maximum has already occurred.  (<=) At any moment the maximum equals the number of distinct values seen so far, and a new value is exactly maximum + 1.
* Likewise the reverse of a is a 1-based RGS  <=>  the values are {1..M} and last(1) > last(2) > ... > last(M).
* So a qualifies iff the values are {1..M} and first(1) < ... < first(M) <= last(M) < ... < last(1).

DP, reading the composition left to right (`rgcomp.py`): *phase A* (no value is "closed" yet): state mx = current maximum, next part v in 1..mx+1 (v = mx + 1 raises the maximum); the part that is the last occurrence of the final maximum M
(it can be the first occurrence of M as well) may be declared "closing"; this fixes M = mx, since a larger value appearing after last(M) would violate last(M+1) < last(M), and moves to *phase B*.
Phase B: state c = the smallest closed value (values >= c are closed and never occur again); next part v in 1..c-1; the part v = c - 1 may be declared the last occurrence of c - 1 (c -> c - 1).  The composition ends exactly when value 1 is closed,
i.e. with its last part 1.  The DP runs over (sum, state), O(n * sqrt(n)^2 * sqrt(n)) steps for all n <= N (M <= sqrt(2n) because M(M+1)/2 <= n).

## Checks

* The DP reproduces the 20 published terms.
* `brute.c` enumerates directly from the definition (forward growth enforced while building, reverse growth tested on the finished composition, no characterisation used): it agrees with the DP for **all n = 1..34** (`brute_1_34.txt`);
  `rgcomp.py N brute` does the same in Python for n <= 22.
* Files: `rgcomp.py` (DP; `python3 -I rgcomp.py 400`), `brute.c`, `a402145_1_400.txt` (comma separated), `b402145.txt` (n = 1..400), `brute_1_34.txt`.
