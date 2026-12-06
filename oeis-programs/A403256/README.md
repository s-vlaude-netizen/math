# A403256 — permutations p of [n] with pairwise distinct sums i + p(i) and pairwise distinct products i * p(i)

Live entry (2026-12-06): offset 0, 17 terms a(0)..a(16) = `1, 1, 1, 3, 7, 21, 61, 299, 1417, 8169, 48755, 374919, 2554873, 23240879, 202949613, 1872649985, 18646486557`
(Vladeta Jovovic, Dec 05 2026), keywords `nonn,hard,more,new`; no program.  (The sums condition alone is A099152 = 1, 1, 1, 3, 7, 23, 83, 405, ...; the product condition makes the counts smaller from n = 5 on.)

## Method (`permsp2.c`)

Exact depth-first search over the rows i = 1..n; bitmasks for the values already used, the sums i + p(i) already used and the products i * p(i) already used; a candidate value v is allowed in row i iff
v is unused, i + v is unused and i * v is unused.  The count of complete permutations is the answer (no heuristics, no sampling).

**Inversion symmetry** (halves the work): p -> p^-1 maps the pairs (i, p(i)) to (p(i), i), so it preserves the multiset of sums and of products, hence validity.  With c = p(1) and d = p^-1(1) (the row holding the value 1) inversion swaps c and d, so
total = 2 * #{valid p : c < d} + #{valid p : c = d}.  "c < d" is enforced by forbidding the value 1 in rows 2..c-1 and in row c (row c must not hold 1 unless c = d, which is the separate class c = d: p(1) = c and p(c) = 1, c = 1 meaning p(1) = 1).
The search is split into independent tasks (c, mode, values of rows 2..PREF) which are distributed over OpenMP threads and over `CHUNKS` restartable chunks (`run_chunks.sh`).

Variants: `permsp.c` (plain DFS, no symmetry, configurable row order, used as the reference), `permsp2.c` (main solver, with `nosym` option for the plain count), `permsp3.c` (same as permsp2 with the last two rows finished in bulk).

## Checks

* `regress.log`: for every n = 1..14 `permsp2` (with symmetry), `permsp2 ... nosym`, `permsp3` and `permsp` (plain DFS) all agree with each other and with the published a(1)..a(14).
* a(15) = 1872649985 (`res_n15.log`, 169 s) and **a(16) = 18646486557** (`res_n16.log`, four chunks 4870900506 + 4595822711 + 4602069313 + 4577694027) reproduce the published terms.
* **a(17)**: 12 chunks (`res_n17.log`, `run_chunks.sh res_n17.log 17 4 12 2`); chunk 0 alone is 18296095756 (1457 s on a loaded 4-core machine).
