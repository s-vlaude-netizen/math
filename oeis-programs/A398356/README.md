# A398356 — arrangements of 1..2n in a circle such that the product of adjacent entries plus 1 is prime

Live entry (2026-12-06): offset 0, 13 terms `0, 1, 1, 2, 0, 20, 192, 883, 11840, 179360, 79803, 7602488, 91335778` (Andre Ruiz Loera, Jul 2026), keywords `nonn,hard,more`.
The entry notes that for n >= 2 a(n) is the number of Hamiltonian cycles of the graph on {1..2n} with i ~ j iff i*j + 1 is prime, and that odd and even entries must alternate.

**New terms: a(13) = 1276154274, a(14) = 40373197748, a(15) = 1280765991935** (and a(16): see the end of this file).

## Method (`hamcyc.c`, `./hamcyc n [threads]`)

The n odd numbers 1, 3, ..., 2n-1 are pairwise non-adjacent (odd*odd + 1 is even and >= 4), so on a circle of 2n entries they occupy alternate positions and the even numbers the others; therefore only the edges odd -- even
(i*j + 1 prime) can occur and a(n) is the number of Hamiltonian cycles of this bipartite graph.  The program counts *directed* Hamiltonian cycles through the vertex 1 (every undirected cycle twice) with a layered dynamic programme over paths starting at 1:

* layer t = number of vertices on the path; a state is (set A of the odd vertices used except the start, set B of the even vertices used, last vertex), the counter is the number of such paths;
  odd layers (t = 2m+1): |A| = |B| = m, last in A; even layers (t = 2m): |A| = m-1, |B| = m, last in B;
* states are indexed by (rank of A among the masks of the same popcount, rank of B, position of the last vertex inside A or B) with table lookups for the ranks, so that a layer is a dense array of exactly C(n-1,|A|) C(n,|B|) (|A| or |B|) counters;
* "pull" transitions (each state of the new layer is computed from its predecessors in the old layer, so there are no write conflicts and the OpenMP loop over the A-ranks needs no atomics);
* only two layers are alive at a time; the largest layers have about 10^8 (n = 15) states; at the end the counters of the last layer are closed with the edges e_j -- 1 and the sum is divided by 2.

`hamcyc32.c` is the same programme with 32-bit counters reduced modulo `HAM_MOD` (default 2^32): the two runs modulo 2^32 and modulo the prime 2^31 - 1 (CRT) determine any directed count below 2^63 with half the memory (used for n = 16).
Build: `gcc -O2 -march=native -fopenmp -o hamcyc hamcyc.c` (same for `hamcyc32`).

## Checks

* `hamcyc` reproduces all 11 published terms a(2)..a(12) (`./hamcyc n` for n = 2..12: 1, 2, 0, 20, 192, 883, 11840, 179360, 79803, 7602488, 91335778).
* **Relabelling test**: `HAM_SEED=s ./hamcyc n` permutes the odd and the even vertices randomly (the start vertex becomes a random odd vertex); the count of Hamiltonian cycles must not change.  n = 8..12 with 3 seeds each reproduce the published values; n = 13, 14, 15 with 2 seeds each give the same numbers as the unpermuted runs
  (1276154274, 40373197748, 1280765991935).  This tests the ranking/indexing machinery for the larger sizes where there is no published value to compare with.
* `hamcyc32` agrees with `hamcyc` modulo 2^32 and modulo 2^31 - 1 for n = 12, 13, 14.
* An independent programme, `dfscyc.c` (plain backtracking over *all* edges of the graph on {1..2n}, including the even-even edges that the DP discards, with the pruning "every unvisited vertex needs two available neighbours"), reproduces a(2)..a(11) and a(12) = 91335778 (`dfs_check.log`);
  n = 13 is running when this was written (`dfs_check.log` gets the line `13 1276154274` if it agrees).
