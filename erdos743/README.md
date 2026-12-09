# Erdős problem 743 — Gyárfás' Tree Packing Conjecture, finite verification

**Conjecture (Gyárfás 1976; Erdős problem #743).** If T₂, …, Tₙ are trees with Tₖ having k vertices (so the
edge counts 1 + 2 + … + (n−1) add up to C(n,2)), then K_n is the edge-disjoint union of copies of T₂, …, Tₙ.

Known (as cited in `google-deepmind/formal-conjectures`, `ErdosProblems/743.lean`): true if all trees are stars or
paths (Gyárfás–Lehel 1978), if all but two are stars, for bounded degree and large n (Joos–Kim–Kühn–Osthus 2019,
Allen et al. 2021), for the largest cn trees (Janzer–Montgomery 2024), and by Fishburn (1983) for **n ≤ 9**.
A 2024 arXiv preprint (2410.13840, Chalise–Clark–Gnang, polynomial method) claimed a proof of the whole conjecture, but
**arXiv now lists it as withdrawn**: v3 of 1 Sep 2026 carries the comment "Withdrawn due to an error in the proof of Lemma 3.10
(Composition Lemma)" (read on 2026-12-03 from the abstract page and again from the arXiv API entry, through a fetch tool that
returns a summary of each page, so the wording was not checked against the raw page; a web search I ran afterwards still showed
only the old v1/v2 text). The conjecture is therefore treated as open here (the Erdős-problems database also lists it as open).

## What was done

Exhaustive computer verification: **for every collection (T₂, …, Tₙ) of isomorphism types of trees a packing into K_n
exists**.

| n | collections (∏ t(k), k = 2..n) | packings found | without packing |
|---|---|---|---|
| 4–9 | 2 … 428 076 | all | 0 |
| 10 | 45 376 056 | all | **0** (13 s on 4 cores; every packing re-verified by an independent C++ checker) |
| 11 | 10 663 373 160 | all | **0** (1.8 h on 4 cores; every packing verified in-process, a hashed 1/1000 sample (10 663 355 packings) re-checked by the independent C++ checker, 0 bad; details in `RESULTS.md`) |

(t(k) = number of unlabelled trees on k vertices: 1, 1, 2, 3, 6, 11, 23, 47, 106, 235, 551 for k = 2..12.)

n = 12 has 5.9·10¹² collections (≈ 170 core-days at the n = 11 speed, more because each collection is harder) and was not attempted.

## Method

* `gen_trees.py` generates all unlabelled trees on 2..12 vertices (checked against A000055) and writes `trees.h`
  (parent arrays in BFS order); `check_trees.py` re-reads `trees.h` and verifies with separate code that for every k the table holds
  exactly t(k) pairwise non-isomorphic trees (AHU canonical form, minimum over all roots).
* `tpc.c` enumerates the collections by mixed radix and, for each, searches for a packing by depth-first search, largest tree first.
  Symmetry reductions that lose nothing: Tₙ is spanning, so its embedding can be fixed to the identity (K_n is vertex transitive);
  two leaf children of the same parent are placed in increasing order. First attempt in natural order with a node budget, then
  randomised restarts, finally an exhaustive search without budget (so a collection with no packing would be reported, not skipped).
* Every packing found is re-verified in `tpc.c` (`verify`): each embedding injective, each of the C(n,2) edges of K_n covered exactly once.
* `check_tpc.cpp` is a separately written checker that reads the binary records `tpc` dumps (index + vertex images of every tree),
  decodes the collection from the index, and re-verifies injectivity and exact edge cover; it also checks that the indices of a
  dump are strictly increasing, so a complete dump covers every collection exactly once. For n = 10 all four dumps were piped
  through it (45 376 056 records, 0 bad, index ranges 0..45 376 055 contiguous). For n = 11 a hashed 1/1000 sample was checked (10 663 355 records, 0 bad; `RESULTS.md`). `export_par.py --check` confirms that the checker's tree table `trees_par.txt` equals `trees.h`.

```
python3 gen_trees.py 12 && python3 check_trees.py && python3 export_canon.py     # tables
gcc -O3 -march=native -o tpc tpc.c && g++ -O2 -o check_tpc check_tpc.cpp
./tpc 10 0 1 out/dump10.bin 1                  # all of n = 10, full dump
./check_tpc 10 < out/dump10.bin
./run_n11.sh                                    # n = 11 in 4 parts (about 1.5 h on 4 cores)
```

## What this does and does not show

* It extends the range in which the conjecture is known to hold, from n ≤ 9 (Fishburn) to n ≤ 11.
  It does not prove or disprove the conjecture for general n, and it is not peer reviewed.
* I searched for a published verification beyond n = 9 and found none (searches on 2026-12-03: the only claimed proof of the whole conjecture, Chalise–Clark–Gnang arXiv:2410.13840, "A Proof of the Tree Packing Conjecture" (polynomial method), was withdrawn by its author on 1 Sep 2026 because of an error in Lemma 3.10; I found no 2025–2026 preprint settling the conjecture), but the search was a handful of web queries, not a literature review.
* The result rests on this code; the checkers are independent programs but not formally verified.
