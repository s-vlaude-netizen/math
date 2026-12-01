# Handoff (kept current; last updated 2026-11-28)

Canonical session: `session_012fG6WaCYEpznhJh1aAQAFu`, branch `ccr-dc987561-gkuljz` (see `SESSIONS.md`).
Nothing below has been submitted to the OEIS; submitting needs the owner's account.

## Results, in order of how ready they are

| Sequence | Status | Where |
|---|---|---|
| A389839 (Erdős 854) | a(13)..a(24) computed here and equal to Ziller's published table (arXiv:2007.01808); a(25)..a(44) are transcribed from that table. Draft ready. Prior work exists, so it is an entry extension, not a new result. | `SUBMISSIONS.md`, `erdos854/` |
| A402186 (Erdős 160) | **N_6 = 53**: exhaustive search shows no 6-colouring of {1..54} (4.25e9 nodes, one program, no certificate). 7-colourings verified up to N = 74 (`erdos160/found_7_*.out`; N = 75 not found in about 880 seeds x 25 s over four copies, while N = 72, 73, 74 needed 1, 23 and 35 seeds, so it is probably out of reach for this search). So h(n) = 7 for 54 <= n <= largest N found. Drafts written (`SUBMISSIONS.md`: terms 54..74, b-file `erdos160/b402186.txt`, companion sequence 3, 3, 12, 22, 35, 53). | `erdos160/` |
| A401861 (Erdős 272) | **a(13) = 82 (new term, finished 2026-11-28 01:03 UTC):** exhaustive search found no family of 83 sets (all four shares `none >= 83`), and an explicit 82-family is verified; one program, about 5e8 nodes, validations listed in `erdos272/README.md`. Draft ready. Exact side results (star families, non-star families) are comment drafts. | `erdos272/`, `SUBMISSIONS.md` |
| Kelvin, `quantumalgorithms` (Results 102, 103) | **Result 103 (rewritten 2026-12-01):** for n = 13..21 the best first-kind lattices found are unit-weight cubic graphs of girth 6, and the best are NOT the symmetric ones. Complete enumerations (1, 1, 5, 32 graphs on 14, 16, 18, 20 vertices, matching the known counts): exact log Iso ratios (1e-3) Heawood -5.0686 (n = 13), Moebius-Kantor -6.6333 (15), best of 5 -9.4466 (17; Pappus is second, -9.3957), best of 32 -11.9354 (19; Desargues is 26th, -10.4469), n = 21: 344 of 385 graphs found, best -14.3364 (float); free weights improve n = 17, 19 by about 0.03-0.08 (-9.4747, -12.0142 float). Even n by deleting a vertex of the odd-n winner and re-optimising (float): n = 16 -7.1736, n = 18 -9.7301 (circulants -4.7504, -6.6570); n = 12, 14 not better than circulants. Not a proof of minimality; the quotient formula is validated against numerical Voronoi cells only to n = 7. Written up in `RESEARCH_LOG.md`, `README.md`, `NEXT_STEPS.md`. | `quantumalgorithms/experiments/exp050..064` |
| A399720 (Erdős 817) | a(7) not reachable with the current search. | `erdos817/STATUS.md` |
| A105206 (Erdős 1016) | k = 7 row (N(7) = 114) still not reproduced by a second search program; the other session's partial work is merged. | `erdos1016/`, `SESSIONS.md` |

## Jobs that may be running and how to resume them (the container can restart at any time; checkpoints are committed)

* **A401861 n = 13, bound 83: finished, nothing to resume** (all four shares printed `n=13 none >= 83`, see `erdos272/README.md`).
  If a search of this kind has to be resumed: `gcc -O3 -march=native -o clique5 clique5.c`, then for r in 0..3
  `SPLIT0=1 S1M=4 S1R=$r CKPT=n13b_w$r.ckpt CKPT1=n13b_w$r.ckpt1 CKPTR=<earlier .ckpt files, colon separated> ./clique5 13 83 4 $r >> n13b_w$r.out 2>> n13b_w$r.err`,
  each as a registered background task (`run_in_background`), not with `&`: see "Why background jobs die" in `SESSIONS.md`.
* **Kelvin, running at 2026-12-01 13:50 UTC:** the n = 21 enumeration of girth-6 cubic graphs on 22 vertices (385 expected, 344 found): `python3 experiments/exp063_girth6_cubic.py --graph gp:11:3 --steps 400000 --seed 3 --move-girth 5 --load results/exp063_n21_seed2_mg5.json --restart 1000`
  (a registered background task; writes `results/exp063_n21_seed3_mg5.json` only at the end, about 1 h; each new class costs about 15 s of evaluation). When it ends, if the count is below 385 run it again with `--load` of the newest file, then
  update the n = 21 row of Result 103 (value, count, exact certificate with `exp064_certify_graph.py --graph json:<file>:0`, about 20 min), README, NEXT_STEPS and the Kelvin row above.
  Ideas not done: n = 23 and beyond (about 7 GB per evaluation at n = 22, 14 GB at n = 23: too much for this container), girth-7 cubic graphs (McGee, 24 points), non-cubic sparse graphs, even n beyond vertex deletion, weights on the n = 21 winner, an independent check of the quotient formula beyond n = 7.
* **A402186 7-colourings**: `cd erdos160; ./ladder7.sh 7 <N> 95 40 25 <seed_offset>` (several copies with different offsets race on the same N).

## Decisions by the owner (2026-11-28)

* Keep the three tracked ELF binaries (`erdos1016/arcform/arcdfs2`, `erdos1016/arcform/gentypes`, `erdos817/ternary`); do not remove them.
* Do not attempt a(14) for A401861 (estimated 100 to 300 CPU-hours) yet.
* Kelvin beyond n = 20: the owner said "go on" on 2026-12-01 after being told n = 21 would need 3 shards (about 3 h, 10 GB); started, then paused by me after 40 min because the n = 15 all-class result showed that the two-class family is not the whole story. n = 22 is not practical here.

## Constraints met in this environment

Memory: the container's limit is about 16 GB in total; four `Problem.value_grad` processes at n = 20 (3.5 GB each) plus a merge were OOM-killed (exit 137), so exp053 now uses `Problem.value` (1.6 GB at n = 20).

No scipy, sympy, mpmath, SAT solver or network installs (installs were refused), so the Kelvin experiments in
`quantumalgorithms` (exp050..054) were rewritten to use numpy and exact integer arithmetic only; everything else uses C and numpy only.
