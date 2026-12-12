# conjectures/ — AI-assisted conjecture lab

**The idea (requested by the repository owner): use an AI agent as an experimental mathematician to
come up with *new* mathematical conjectures** — run many exact-computation probes, keep only the
patterns that survive attempts to break them, check OEIS and the literature for novelty, and write
each survivor down as a precise, honestly-labelled conjecture card. The method, its pitfalls and
a card template are in [`METHOD.md`](METHOD.md); every probe, including the dead ends, is in
[`LAB_NOTEBOOK.md`](LAB_NOTEBOOK.md).

This folder was produced by one Claude Code session on branch `ccr-45aea721-98to3v`. It only *adds*
files under `conjectures/`; no shared file of the repository and no other agent's branch was touched.
Nothing here has been reviewed by a human mathematician.

## Results so far

| ID | What | Status (labels in `METHOD.md`) |
|----|------|-------------------------------|
| **Opus 5.5 Hypothesis** | For the 3-leg spider S(a,b,c), at most beta(a,b) pairs of zeros of the independence polynomial are non-real, for every c, and some c attains beta(a,b). beta(a,b) is an explicit crossing number computed from the zeros of the two path polynomials of legs a and b. This joins Thm 1 (beta(a,a+1) = 0), Conj 2 (the pairs with beta = 0) and a leaf law (beta(1,b) = number of zeros of I(P_b) at or below -1) into one statement | **E2**: exact checks on held-out ranges, 41,231 distinct spiders, 0 violations; heuristic derivation from a winding argument; not proved. A corrected version of the same bound was also tested for spiders with 4 to 9 legs (99,594 distinct spiders, 0 violations of the upper bound; section 8). See [`opus55/README.md`](opus55/README.md) |
| **Thm 1** | The spider S(p, p+1, r) (path on 2p+2 vertices with a pendant path of any length at a middle vertex) has a real-rooted independence polynomial, for all p, r >= 1 | **E3**: proof written out in [`spiders/README.md`](spiders/README.md); ingredients checked numerically for p <= 14, r <= 40; needs an independent human check. Not found in the sources searched, but may follow from known stable-path-tree methods |
| Conj 2 | S(p,q,r) is real-rooted for **every** r iff q = p+1 or {p,q} in {{2,4},{2,7},{4,8}} | E1: held-out exhaustive search over all non-consecutive pairs p <= q <= 100, r <= 250 (only the 3 sporadic pairs survive; all others fail at r <= 7); full 3-leg table to b <= 18, c <= 160 |
| Conj 3 | For b >= 12: S(1,b,c), c >= b, is real-rooted iff c in {b+1, b+4, 2b+8} | E1 (c <= 60 for b <= 24, scan to c <= 160 in progress) |
| Conj 6 | A real-rooted spider has no leg length occurring >= 3 times | E1: all spiders with n <= 40 (exhaustive) |
| Conj 7 | S(k, k+1, ..., k+m-1) is real-rooted for all k when m = 3,4,5,6; for m = 7 only k = 3, 6 (k <= 40); never for m >= 8 | E1: k <= 40 (m <= 7), k <= 14 (m <= 12) |
| Conj 8 | Doubled consecutive legs S(k,k,...,k+j-1,k+j-1): real-rooted for j = 2,3 and all k <= 24; j = 4 only k = 3; j >= 5 never | E1 (k <= 24) |
| Q 4-5 | Finiteness of the exceptional sets for p >= 2; number of legs; counting rule | open questions with data |
| D1 | Number of trees on n vertices (n = 2..15) with real-rooted independence polynomial: 1,1,1,2,3,4,7,14,27,45,87,173,339,691 | data, exact; OEIS (terms only) 0 hits |
| D2 | Real-rooted caterpillars, n = 3..15: 1,1,2,3,4,6,10,15,21,32,52,76,114 | data, exact; OEIS 0 hits |
| D3 | Real-rooted spiders (>= 3 legs), n = 5..40: 1,1,2,3,5,5,7,7,15,11,13,21,17,15,32,22,25,33,29,33,49,34,33,61,48,41,72,38,45,75,54,50,78,53,65,88 | data, exact (n <= 13 cross-checked with an independent implementation); OEIS 0 hits |
| K | Killed or already-known: greedy equation-free sets, subtraction-game periods, polygonal sum-graph Hamiltonicity, class-covering numbers of S_n, OEIS multiplicativity mining, Rowland-type recurrences, ULC / subtree-polynomial claims for trees | see notebook |

Context for the main lead: *which trees have a real-rooted independence polynomial?* is posed as an
open problem (Galvin–Hilyard, "The independent set sequence of some families of trees", Problem 6.1);
families known to be real-rooted are paths, centipedes, caterpillars with two pendant edges per vertex
and Fibonacci trees (Bencs, arXiv:1703.05409). The literature check found no classification of
real-rooted spiders (details and caveats in `spiders/README.md`).

## Layout

    README.md, METHOD.md, LAB_NOTEBOOK.md   the idea, the workflow, the log
    spiders/        main lead: README (theorem, proof, conjectures, data), analyze3.py,
                    check_consecutive_proof.py, crosscheck_independent.py, data/*.jsonl
    opus55/         the Opus 5.5 Hypothesis (zero-defect law for 3-leg spiders): README, beta.py,
                    verify_beta.py, sharp_check.py, multileg.py (4 to 9 legs), defect_*.py, leaf_law.py, data/*.jsonl
    probes/         all probe scripts (trees, caterpillars, spiders, sum-graphs, class covering, ...)
    mining/         OEIS bulk-data loaders (bulk files are NOT stored here)
    tools/oeis.py   small OEIS client (search by terms / text; caches under tools/.oeis_cache, git-ignored)

## Reproducing

    pip install python-flint sympy numpy        # plus nauty (`nauty-gentreeg`) for the tree probes
    python3 tools/oeis.py 1,1,1,2,3,4,7,14,27,45,87,173,339,691     # novelty check
    cd probes/spiders && python3 spiders.py 4 17 13                  # spiders by order
    cd ../../spiders && python3 check_consecutive_proof.py 14 40     # proof ingredients
    python3 analyze3.py data/scan3_30_160.jsonl                      # summary of the 3-leg scan

Privacy note for reuse: only sequence terms and generic search words were sent to external services.
