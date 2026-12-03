# Tree packing, n = 11: results (run of 2026-12-03, 08:05–09:55 UTC, 4 cores)

**Claim.** For every one of the 10 663 373 160 = 1·1·2·3·6·11·23·47·106·235 collections (T₂, …, T₁₁) of isomorphism
types of trees (T_k has k vertices) the program `tpc` found an edge-disjoint packing into K₁₁ (the C(11,2) = 55 edges of
K₁₁ are covered exactly once). No collection was left without a packing. So Gyárfás' tree packing conjecture (Erdős #743)
holds for n = 11, in addition to n ≤ 9 (Fishburn 1983, as cited in the literature) and n = 10 (this repository, `README.md`).
This is a finite computer check, not a proof of the conjecture for general n, and it is not peer reviewed.

## Per part (`./tpc 11 p 4 out/dump11_part<p>.bin 1000`, logs `out/n11_part<p>.log`)

The index range [0, 10 663 373 160) of the mixed-radix enumeration was cut into four equal parts of 2 665 843 290
(index = Σ_k choice_k · ∏_{2≤j<k} t(j), where choice_k is the row of the tree with k vertices in the table `trees.h`).

| part | index range | collections | without packing | needed a restart or the exhaustive stage | max nodes | avg nodes | time |
|---|---|---|---|---|---|---|---|
| 0 | 0 … 2 665 843 289 | 2 665 843 290 | **0** | 1 723 573 | 70 671 | 203.3 | 6381 s |
| 1 | 2 665 843 290 … 5 331 686 579 | 2 665 843 290 | **0** | 1 774 939 | 95 326 | 211.2 | 6548 s |
| 2 | 5 331 686 580 … 7 997 529 869 | 2 665 843 290 | **0** | 2 045 941 | 255 479 | 206.2 | 6493 s |
| 3 | 7 997 529 870 … 10 663 373 159 | 2 665 843 290 | **0** | 1 786 963 | 238 226 | 210.5 | 6567 s |
| total | | 10 663 373 160 | **0** | 7 331 416 | 255 479 | | |

("Nodes" = nodes of the depth-first search per collection, summed over its attempts. The first attempt uses the natural
vertex order with a budget of 3000 nodes, attempts 1–4 use random orders with budgets 3000·4^a, attempt 5 is an exhaustive
search without budget; 99.93 % of the collections were packed by the first attempt. A collection that fails the exhaustive
search would have been printed as `NO PACKING FOUND`; none was.)

## Checks

1. **In-process verification.** Every packing found is re-verified inside `tpc` (`verify()`: every embedding injective,
   every edge of K₁₁ covered exactly once) before the collection is counted as done.
2. **Independent re-check of a sample.** A hashed 1/1000 sample of the packings (records: collection index and the vertex
   images of all ten trees) was written to `out/dump11_part<p>.bin` and re-checked by `check_tpc.cpp`, a separately written
   program that decodes the collection from the index with its own table, rebuilds the image edges, and verifies injectivity
   and exact edge cover. Result: 2 665 828 + 2 665 842 + 2 665 871 + 2 665 814 = **10 663 355 records, 0 bad**; the indices of each
   dump are strictly increasing and lie inside the part's range (first/last: 0 / 2 665 842 244; 2 665 844 131 / 5 331 684 500;
   5 331 687 033 / 7 997 529 301; 7 997 531 188 / 10 663 372 191). For n = 10 the check was complete rather than sampled
   (all 45 376 056 records, 0 bad).
3. **Tree tables.** `trees.h` (all unlabelled trees on 2..12 vertices) was checked by `check_trees.py` (separate code, AHU
   canonical form over all roots): for every k exactly t(k) pairwise non-isomorphic trees, t = 1, 1, 2, 3, 6, 11, 23, 47, 106, 235, 551
   (A000055). `export_par.py --check` confirms that `trees_par.txt`, the table read by `check_tpc`, is identical to `trees.h`.
   `tpc` and `check_tpc` therefore share the tree tables; an error there would affect both, which is why they are validated separately.

## Limits

* The sample check re-verifies 1 packing in 1000, chosen by a hash of the index; the other 99.9 % rest on the in-process
  `verify()` of the same program that found them. The dumps are not committed (780 MB); the logs are.
* The run was not repeated with a second search program, and neither program is formally verified.
* n = 12 has about 5.9·10¹² collections (551 times more than n = 11; at the n = 11 rate of 1.7·10⁶ collections per second on four
  cores that is about 40 days, and each collection is harder) and was not attempted.
* Literature: I found no earlier published verification beyond n = 9, from a handful of web searches, not a review. The only claimed
  proof of the whole conjecture (arXiv:2410.13840) was withdrawn on 1 Sep 2026 (error in its Lemma 3.10).
