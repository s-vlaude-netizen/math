# A397551 — number of repeated subset sums among binomial(n,0), ..., binomial(n,floor((n-1)/2))

Live entry (2026-12-06): offset 0, 57 terms (n = 0..56), keywords `nonn,more`.  The values for n >= 57 (up to n = 141) and the proof that
they follow from the primitive-relation search are in `../A397559/README.md` (the sequences are the same computation: A397551(n) = 0 iff A397559(n) = 0, and
A397551(n) = sum over the "FOUND" supports S of 2^(m+1-|S|) when the exactness conditions hold).  This directory contains the two **direct** enumerations
that confirm the formula for the first few new n.

## Programs

* `binsums.c` (`./binsums n [bucket_millions] [threads]`): all 2^(m+1) subset sums, n <= 64 (sums fit in 64 bits).  Meet in the middle: the index set is split into two halves with
  sorted half-sums; the value range is cut into buckets; for each bucket the sums are generated from contiguous windows of the sorted second half, sorted, and runs of equal values
  of length >= 2 are counted (one per distinct repeated value).
* `binsums_check.c` (`./binsums_check n [threads]`): different organisation: the sums are classified by residue modulo P = 8191 (a repeated value lies in one residue class), each class is generated
  from residue-grouped half-sums and sorted with qsort.  No shared bucket logic with `binsums.c`.
* Build: `gcc -O2 -march=native -fopenmp -o binsums binsums.c`, same for `binsums_check`.

## Results (`run_47_60.log`, `run_61_64.log`, `check_56_64.log`)

| n | a(n) | binsums | binsums_check |
|---|---|---|---|
| 47 | 524288 | yes (published value reproduced) | |
| 48 | 4096 | yes (published) | |
| 49 .. 56 | 0, 32768, 0, 5242880, 0, 0, 0, 0 | yes (published values reproduced) | n = 56: 0 |
| 57 | 0 | yes | yes |
| 58 | 0 | yes | yes |
| 59 | 0 | yes | yes |
| 60 | 512 | yes | yes |
| 61 | 134217728 = 2^27 | yes | yes |
| 62 | 0 | yes | yes |
| 63 | 64 = 2^6 | yes (2^32 sums, 667 s) | yes (786 s) |
| 64 | 0 | yes (2^32 sums, 656 s) | (running when this was written; see `check_56_64.log`) |

(n = 63, 64 need 2^32 subset sums each.  `run_check_57_64.sh` runs `binsums_check` for n = 57..64.)
These agree with `../A397559/a397551_formula.py` for every n = 57..64 (and with the 28 nonzero published terms for n <= 56): the formula predicted 0, 0, 0, 512, 2^27, 0, 64, 0 for n = 57..64 before the direct runs.
