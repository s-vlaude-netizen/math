# Handoff (kept current; last updated 2026-11-28)

Canonical session: `session_012fG6WaCYEpznhJh1aAQAFu`, branch `ccr-dc987561-gkuljz` (see `SESSIONS.md`).
Nothing below has been submitted to the OEIS; submitting needs the owner's account.

## Results, in order of how ready they are

| Sequence | Status | Where |
|---|---|---|
| A389839 (Erdős 854) | a(13)..a(24) computed here and equal to Ziller's published table (arXiv:2007.01808); a(25)..a(44) are transcribed from that table. Draft ready. Prior work exists, so it is an entry extension, not a new result. | `SUBMISSIONS.md`, `erdos854/` |
| A402186 (Erdős 160) | **N_6 = 53**: exhaustive search shows no 6-colouring of {1..54} (4.25e9 nodes, one program, no certificate). 7-colourings verified up to N = 74 (`erdos160/found_7_*.out`; N = 75 not found in about 880 seeds x 25 s over four copies, while N = 72, 73, 74 needed 1, 23 and 35 seeds, so it is probably out of reach for this search). So h(n) = 7 for 54 <= n <= largest N found. Drafts written (`SUBMISSIONS.md`: terms 54..74, b-file `erdos160/b402186.txt`, companion sequence 3, 3, 12, 22, 35, 53). | `erdos160/` |
| A401861 (Erdős 272) | **a(13) = 82 (new term, finished 2026-11-28 01:03 UTC):** exhaustive search found no family of 83 sets (all four shares `none >= 83`), and an explicit 82-family is verified; one program, about 5e8 nodes, validations listed in `erdos272/README.md`. Draft ready. Exact side results (star families, non-star families) are comment drafts. | `erdos272/`, `SUBMISSIONS.md` |
| Kelvin, `quantumalgorithms` (Results 102, 103) | **Result 103 (written 2026-12-01):** for odd n = 13..21 the best first-kind lattices found are unit-weight cubic graphs, exact log Iso ratios (1e-3): Heawood -5.0686 (n = 13), Moebius-Kantor -6.6333 (15), Pappus -9.3957 (17), Desargues GP(10,3) -10.4469 (19), GP(11,3) -13.1415 (21), all far below the best circulants of Result 102 (-3.5093, -4.5671, -6.5346, -7.6977); even n: Pappus minus a vertex -7.0012 at n = 16 (circulant -4.7504), but -2.7753 (n = 12) and -4.2989 (n = 14) are slightly worse than circulants. Local-minimum checks (non-edge gradients, perturbed re-optimisation, all cubic switch neighbours) support Heawood, Moebius-Kantor, Pappus, Desargues; random searches never find them (n = 13: 100 starts, best -3.94). Not a proof of minimality; the quotient formula is validated against numerical Voronoi cells only to n = 7. Written up in `RESEARCH_LOG.md`, `README.md`, `NEXT_STEPS.md`. | `quantumalgorithms/experiments/exp050..061` |
| A399720 (Erdős 817) | a(7) not reachable with the current search. | `erdos817/STATUS.md` |
| A105206 (Erdős 1016) | k = 7 row (N(7) = 114) still not reproduced by a second search program; the other session's partial work is merged. | `erdos1016/`, `SESSIONS.md` |

## Jobs that may be running and how to resume them (the container can restart at any time; checkpoints are committed)

* **A401861 n = 13, bound 83: finished, nothing to resume** (all four shares printed `n=13 none >= 83`, see `erdos272/README.md`).
  If a search of this kind has to be resumed: `gcc -O3 -march=native -o clique5 clique5.c`, then for r in 0..3
  `SPLIT0=1 S1M=4 S1R=$r CKPT=n13b_w$r.ckpt CKPT1=n13b_w$r.ckpt1 CKPTR=<earlier .ckpt files, colon separated> ./clique5 13 83 4 $r >> n13b_w$r.out 2>> n13b_w$r.err`,
  each as a registered background task (`run_in_background`), not with `&`: see "Why background jobs die" in `SESSIONS.md`.
* **Kelvin, running at 2026-12-01 11:25 UTC (each is a registered background task; results appear in `quantumalgorithms/results/` when it ends, nothing is saved before):**
  annealing over cubic graphs `python3 experiments/exp060_cubic_graph_search.py --mode anneal --n 15 --steps 4000 --seed 1` and `--n 17 --steps 3000 --seed 1` (does anything beat Moebius-Kantor / Pappus?);
  `exp061_local_checks.py perturb --graph gp:10:3` (Desargues re-optimised in the full space); `exp052_circulant_scan.py --n 19 --group 10,2 --starts 10 --seed 3 --certify` (Z_10 x Z_2).
  If the container was reset, rerun the ones that matter (all start from scratch; minutes to 2 h). Then: update the Result 103 text (table rows n = 15, 17) if annealing finds something better, and the Kelvin row above.
  Ideas not done: weights on the n = 19 and n = 21 graphs (the cyclic Haar graph at n = 19 improves with weights, -9.9969 to -10.4286; the arc-transitive ones are stationary), Desargues minus a vertex (n = 18) and a 22-vertex cubic graph minus a vertex (n = 20),
  annealing at n = 19 and 21 (6 s and 11 s per evaluation), n = 23 (about 7 GB and a minute per evaluation), Haar graphs over Dic_3 / A_4 (order 12). `exp055/056` and the paused n = 21 two-class search (`exp053 --n 21 --shard I/3`, partial files in `results/`) are now of low value.
* **A402186 7-colourings**: `cd erdos160; ./ladder7.sh 7 <N> 95 40 25 <seed_offset>` (several copies with different offsets race on the same N).

## Decisions by the owner (2026-11-28)

* Keep the three tracked ELF binaries (`erdos1016/arcform/arcdfs2`, `erdos1016/arcform/gentypes`, `erdos817/ternary`); do not remove them.
* Do not attempt a(14) for A401861 (estimated 100 to 300 CPU-hours) yet.
* Kelvin beyond n = 20: the owner said "go on" on 2026-12-01 after being told n = 21 would need 3 shards (about 3 h, 10 GB); started, then paused by me after 40 min because the n = 15 all-class result showed that the two-class family is not the whole story. n = 22 is not practical here.

## Constraints met in this environment

Memory: the container's limit is about 16 GB in total; four `Problem.value_grad` processes at n = 20 (3.5 GB each) plus a merge were OOM-killed (exit 137), so exp053 now uses `Problem.value` (1.6 GB at n = 20).

No scipy, sympy, mpmath, SAT solver or network installs (installs were refused), so the Kelvin experiments in
`quantumalgorithms` (exp050..054) were rewritten to use numpy and exact integer arithmetic only; everything else uses C and numpy only.
