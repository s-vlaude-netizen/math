# A382382 — least k such that {0..k} contains an n-subset all of whose subsets of size >= 2 have pairwise distinct variances

Live entry (2026-12-06): offset 1, 8 terms `0, 1, 3, 6, 11, 17, 27, 48` (Pontus von Broemssen, Mar 2025), keywords `nonn,more`; "0 and a(n) necessarily belong to the set X".
The entry shows no program; a(n) >= A003022(n) (optimal Golomb ruler length), because the 2-subsets force all differences to be distinct.

**New terms found here: a(9) = 75, a(10) = 129.**

* a(9) = 75: a set of span 75 exists and no set of span k exists for 49 <= k <= 74 (`res_n9_v4.log`; every valid 9-set has span >= a(8) + 1 = 49 because
  deleting its largest element leaves a valid 8-set of smaller span).
* a(10) = 129: the set X = {0, 4, 58, 60, 79, 92, 106, 109, 121, 129} works (exact check `check_witness.py`: the 1013 subsets of size >= 2 have 1013 distinct variances, Fractions), and
  no valid 10-set has span k for any 76 <= k <= 128 (`res_n10_v4_low.log` k = 76..109, `res_n10_v4_mid.log` k = 110..112, `res_n10_v4.log` k = 113..128).
  Spans <= 75 are impossible: deleting the largest element of a valid 10-set of span k leaves a valid 9-set of span < k, so k > a(9) = 75.

**Exact existence is not monotone in k**: for n = 9 the exact spans k = 75, 76, 78, 80 exist but k = 77 does not (`res_n9_v4.log`), so every exact k in the range had to be tested (a(10): 53 values).

## Search (`var4.c`, `./var4 n k`)

Depth-first search over X = {0 = x_0 < x_1 < ... < x_{n-1} = k} (translation invariance: 0 and k belong to X).  For a subset Y with m = |Y| elements, sum S1 and sum of squares S2, the variance is
(m S2 - S1^2)/m^2; the integer key (m S2 - S1^2) (L/m)^2, L = lcm(1..n), equals variance * L^2, so equal variances <=> equal keys (all values stay below 2^63).  Adding an element x
creates the keys of all 2^depth new subsets; a hash table with undo list (rollback on backtrack) rejects duplicates immediately.  Pruning (all sound):

1. Golomb pre-check: for |Y| = 2 the variance is (b - a)^2/4, so all pairwise differences must be distinct.
2. Length bounds: validity is hereditary (subsets of valid sets are valid), so the elements x_{depth-1}.. and k still to be chosen form a valid set of size need + 1 of span k - x >= a(need + 1),
   and 0, the chosen middle elements and x form a valid set of size depth and span x >= a(depth) (a(1..9) known).
3. Mirror symmetry x -> k - x preserves variances: the last element is only accepted if the smallest middle element is <= k - (largest middle element).

`var3.c` is the same search without 2 and 3 (about 5 times more nodes); `var.c` is the first version (no length bounds, no mirror reduction); `var_indep.cpp` is a re-implementation with exact reduced
fractions in a `std::set` (no hash keys, no pre-checks), usable only for small n.  `run_k.sh LOG PAR PROG n k1 k2` runs a program for k = k1..k2 with PAR in parallel.
Build: `gcc -O2 -o var4 var4.c`.

## Checks

* `var4` reproduces a(2)..a(8) of the live entry: `none` for a(n-1) < k < a(n) and `EXISTS` at k = a(n) (`regress_2_8.log`).
* `var3` and `var4` agree on every exact k for n = 7 (k = 20..45) and n = 8 (k = 40..65) (no difference in the EXISTS / none pattern).
* a(10): the old `var` (no length bounds, no mirror reduction) independently found `none` for k = 111, 112, 115..118 (`res_n10.log`); `var3` was run on spot values k = 80, 90, 100, 110, 120, 128
  (`res_n10_v3_spot.log`; all six `none`, 2.1e6 to 1.3e8 nodes, up to 1011 s for k = 128).  The exhaustive sweep of all 53 exact values 76..128 was done with `var4` only.
* The witnesses (n = 9: see `res_n9_v4.log`; n = 10: above) are exact; the lower bounds rest on the exhaustive search (no certificate).

a(11) was not attempted (an exact sweep would need spans of about 200 and about 50 times more nodes per k than n = 10).
