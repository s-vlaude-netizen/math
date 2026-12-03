# Handoff (kept current; last updated 2026-12-03)

Canonical session: `session_012fG6WaCYEpznhJh1aAQAFu`, branch `ccr-dc987561-gkuljz` (see `SESSIONS.md`).
Nothing below has been submitted to the OEIS; submitting needs the owner's account.

## Results, in order of how ready they are

| Sequence | Status | Where |
|---|---|---|
| A389839 (Erdős 854) | a(13)..a(24) computed here and equal to Ziller's published table (arXiv:2007.01808); a(25)..a(44) are transcribed from that table. Draft ready. Prior work exists, so it is an entry extension, not a new result. | `SUBMISSIONS.md`, `erdos854/` |
| A402186 (Erdős 160) | **N_6 = 53**: exhaustive search shows no 6-colouring of {1..54} (4.25e9 nodes, one program, no certificate). 7-colourings verified up to N = 74 (`erdos160/found_7_*.out`; N = 75 not found in about 880 seeds x 25 s over four copies, while N = 72, 73, 74 needed 1, 23 and 35 seeds, so it is probably out of reach for this search). So h(n) = 7 for 54 <= n <= largest N found. Drafts written (`SUBMISSIONS.md`: terms 54..74, b-file `erdos160/b402186.txt`, companion sequence 3, 3, 12, 22, 35, 53). | `erdos160/` |
| A401861 (Erdős 272) | **a(13) = 82 (new term, finished 2026-11-28 01:03 UTC):** exhaustive search found no family of 83 sets (all four shares `none >= 83`), and an explicit 82-family is verified; one program, about 5e8 nodes, validations listed in `erdos272/README.md`. Draft ready. Exact side results (star families, non-star families) are comment drafts. | `erdos272/`, `SUBMISSIONS.md` |
| Kelvin, `quantumalgorithms` (Results 102, 103) | **Result 103 (rewritten 2026-12-01):** for n = 13..21 the best first-kind lattices found are unit-weight cubic graphs of girth 6, and the best are NOT the symmetric ones. Complete enumerations (1, 1, 5, 32 graphs on 14, 16, 18, 20 vertices, matching the known counts): exact log Iso ratios (1e-3) Heawood -5.0686 (n = 13), Moebius-Kantor -6.6333 (15), best of 5 -9.4466 (17; Pappus is second, -9.3957), best of 32 -11.9354 (19; Desargues is 26th, -10.4469), n = 21: all 385 graphs enumerated, best -14.3364 (exact -14.336390, non-bipartite, |Aut| 16); free weights improve n = 17, 19 by about 0.03-0.08 (-9.4747, -12.0142 float). Even n by deleting a vertex of the odd-n winner and re-optimising (float): n = 16 -7.1736, n = 18 -9.7301 (circulants -4.7504, -6.6570); n = 12, 14 not better than circulants. Not a proof of minimality; the quotient formula is validated against numerical Voronoi cells only to n = 7. Written up in `RESEARCH_LOG.md`, `README.md`, `NEXT_STEPS.md`. | `quantumalgorithms/experiments/exp050..064` |
| Erdős 743, Gyárfás tree packing conjecture (2026-12-03, after the owner asked for an attack on a real Erdős problem, not another sequence) | **Verified for n = 10 (all 45 376 056 collections of trees T_2..T_10 pack into K_10; every packing re-checked by an independent C++ checker) and, if `erdos743/RESULTS.md` exists, n = 11 (10.66e9 collections).** Previously cited frontier: n <= 9 (Fishburn 1983, as quoted in formal-conjectures). This is a range extension, not a solution; a 2024 preprint (arXiv:2410.13840) claims a full proof that I have not assessed. | `erdos743/` |
| Erdős 617 (Erdős-Gyárfás balanced colourings) | **Not a target any more:** Xia-Szeider (arXiv:2610.24484, 17 Oct 2026) prove the r = 5 case (no balanced 5-colouring of K_26) with about 11 000 core-hours of SAT-modulo-symmetries plus DRAT checking; my cached copy of the Erdős database (statuses last updated before Oct 2026) still listed it as open/falsifiable. What exists here: CaDiCaL encoding `sat617.py` (reproduces r = 3: K_9 SAT, K_10 UNSAT in 42 s) and an exact circulant search `circ_balanced.c` (no circulant balanced colouring of K_10, K_17, K_26; K_25 has none either). | `erdos617/` |
| Erdős 609 (Erdős-Graham function L(k)) | Exact small values from SAT: L(1) = 3, L(2) = 5, **L(3) = 5** (UNSAT for K_9 and odd cycles <= 5, CaDiCaL ~190 s, needs a second-solver cross-check), **L(4) >= 7** (explicit 4-colouring of K_17 with odd girth 7 in every colour, independently verified). Whether L(4) = 7 is being decided by a lazy-clause search (`erdos609/oddcycle_cegar.py 4 7`, output `k4_L7.out`). Neither recent paper (Girao-Hunter, Janzer-Yip) lists small values. Data points only; the asymptotic question is wide open. | `erdos609/` |
| A399720 (Erdős 817) | a(7) not reachable with the current search. | `erdos817/STATUS.md` |
| A105206 (Erdős 1016) | k = 7 row (N(7) = 114) still not reproduced by a second search program; the other session's partial work is merged. | `erdos1016/`, `SESSIONS.md` |

## Jobs that may be running and how to resume them (the container can restart at any time; checkpoints are committed)

* **A401861 n = 13, bound 83: finished, nothing to resume** (all four shares printed `n=13 none >= 83`, see `erdos272/README.md`).
  If a search of this kind has to be resumed: `gcc -O3 -march=native -o clique5 clique5.c`, then for r in 0..3
  `SPLIT0=1 S1M=4 S1R=$r CKPT=n13b_w$r.ckpt CKPT1=n13b_w$r.ckpt1 CKPTR=<earlier .ckpt files, colon separated> ./clique5 13 83 4 $r >> n13b_w$r.out 2>> n13b_w$r.err`,
  each as a registered background task (`run_in_background`), not with `&`: see "Why background jobs die" in `SESSIONS.md`.
* **Erdős 743 n = 11 (started 2026-12-03 08:05 UTC, about 90 min on 4 cores):** `cd erdos743 && ./run_n11.sh` runs four `./tpc 11 <part> 4 out/dump11_part<part>.bin 1000` processes; each prints `RESULT n=11 part p/4: ... 0 without packing ...` when it finishes (logs `out/n11_part*.log`). There is no checkpoint: after a restart run it again (compile first: `gcc -O3 -march=native -o tpc tpc.c`). When all four parts are done, run the independent checker on the sampled dumps: `for p in 0 1 2 3; do ./check_tpc 11 < out/dump11_part$p.bin; done` (needs `g++ -O2 -o check_tpc check_tpc.cpp`), then write `erdos743/RESULTS.md` and update the README table.
* **Erdős 609:** `erdos609/oddcycle_cegar.py 4 7` (low priority background run, output `erdos609/k4_L7.out`): decides L(4) >= 9 vs L(4) = 7. It may need hours; no checkpoint.
* **Kelvin:** nothing is running (2026-12-01 14:10 UTC). The n = 21 enumeration of the girth-6 cubic graphs is complete (385, best -14.3364e-3); Result 103, README, NEXT_STEPS are final for that.
  Ideas not done: weights on the n = 21 winner (float re-optimisation: `exp061_local_checks.py perturb --graph json:results/exp063_n21_seed5_mg5.json:0 --sigma 0 --trials 1`, about 1 h, 7 GB), even n beyond vertex deletion (n = 20 from the 22-vertex winner needs about 3.5 GB per evaluation: feasible),
  n = 23 and beyond (about 14 GB per evaluation at n = 23: too much for this container), girth-7 cubic graphs (McGee, 24 points), non-cubic sparse graphs, an independent check of the quotient formula beyond n = 7.
* **A402186 7-colourings**: `cd erdos160; ./ladder7.sh 7 <N> 95 40 25 <seed_offset>` (several copies with different offsets race on the same N).

## Decisions by the owner (2026-11-28)

* Keep the three tracked ELF binaries (`erdos1016/arcform/arcdfs2`, `erdos1016/arcform/gentypes`, `erdos817/ternary`); do not remove them.
* Do not attempt a(14) for A401861 (estimated 100 to 300 CPU-hours) yet.
* Kelvin beyond n = 20: the owner said "go on" on 2026-12-01 after being told n = 21 would need 3 shards (about 3 h, 10 GB); started, then paused by me after 40 min because the n = 15 all-class result showed that the two-class family is not the whole story. n = 22 is not practical here.

## Constraints met in this environment

Memory: the container's limit is about 16 GB in total; four `Problem.value_grad` processes at n = 20 (3.5 GB each) plus a merge were OOM-killed (exit 137), so exp053 now uses `Problem.value` (1.6 GB at n = 20).

On 2026-11-28 scipy, sympy, mpmath, a SAT solver and network installs were not available (installs were refused), so the Kelvin experiments in
`quantumalgorithms` (exp050..054) were rewritten to use numpy and exact integer arithmetic only; everything else uses C and numpy only.

**Update 2026-12-03:** PyPI *was* reachable in this session: `python3 -m venv v && v/bin/pip install python-sat` gives CaDiCaL 1.5.3, Glucose and others (venv used here: `/tmp/claude-0/-home-user/d2b279bd-d4f4-5072-be7f-ccaf61d9a5f6/scratchpad/satenv`, not persistent). The hand-written `sat/sat.c` is therefore no longer the only option; prefer CaDiCaL where a UNSAT answer matters.
Lesson from the Erdős triage: the cached database (`survey/`, statuses as of about Sep 2026) lags the literature; check recent arXiv before investing in any 'open' problem.
