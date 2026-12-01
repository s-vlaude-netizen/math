# Handoff (kept current; last updated 2026-11-28)

Canonical session: `session_012fG6WaCYEpznhJh1aAQAFu`, branch `ccr-dc987561-gkuljz` (see `SESSIONS.md`).
Nothing below has been submitted to the OEIS; submitting needs the owner's account.

## Results, in order of how ready they are

| Sequence | Status | Where |
|---|---|---|
| A389839 (Erdős 854) | a(13)..a(24) computed here and equal to Ziller's published table (arXiv:2007.01808); a(25)..a(44) are transcribed from that table. Draft ready. Prior work exists, so it is an entry extension, not a new result. | `SUBMISSIONS.md`, `erdos854/` |
| A402186 (Erdős 160) | **N_6 = 53**: exhaustive search shows no 6-colouring of {1..54} (4.25e9 nodes, one program, no certificate). 7-colourings verified up to N = 74 (`erdos160/found_7_*.out`; N = 75 not found in about 880 seeds x 25 s over four copies, while N = 72, 73, 74 needed 1, 23 and 35 seeds, so it is probably out of reach for this search). So h(n) = 7 for 54 <= n <= largest N found. Drafts written (`SUBMISSIONS.md`: terms 54..74, b-file `erdos160/b402186.txt`, companion sequence 3, 3, 12, 22, 35, 53). | `erdos160/` |
| A401861 (Erdős 272) | **a(13) = 82 (new term, finished 2026-11-28 01:03 UTC):** exhaustive search found no family of 83 sets (all four shares `none >= 83`), and an explicit 82-family is verified; one program, about 5e8 nodes, validations listed in `erdos272/README.md`. Draft ready. Exact side results (star families, non-star families) are comment drafts. | `erdos272/`, `SUBMISSIONS.md` |
| Kelvin, `quantumalgorithms` (Result 102) | Exact certificates: weighted 4-regular circulants beat the bipartite families of Result 100 for n = 10..19 (n = 17: -6.535e-3 against -2.197e-3; n = 18: -6.657e-3 with second weight 86446/71669; n = 19: -7.698e-3, weight about 1.005; n = 20: -7.925e-3, weight 1). The same two-generator family with a free second weight is complete for n = 15..20 (all 45 pairs at n = 19 and 20). Not a proof of minimality. Written up in `RESEARCH_LOG.md`, `README.md`, `NEXT_STEPS.md`; tests in `tests/test_first_kind_numpy.py`. A floating-point false start (spurious -4.34e-3 at n = 14) was caught by the exact certifier and is documented. | `quantumalgorithms/experiments/exp050..054` |
| A399720 (Erdős 817) | a(7) not reachable with the current search. | `erdos817/STATUS.md` |
| A105206 (Erdős 1016) | k = 7 row (N(7) = 114) still not reproduced by a second search program; the other session's partial work is merged. | `erdos1016/`, `SESSIONS.md` |

## Jobs that may be running and how to resume them (the container can restart at any time; checkpoints are committed)

* **A401861 n = 13, bound 83: finished, nothing to resume** (all four shares printed `n=13 none >= 83`, see `erdos272/README.md`).
  If a search of this kind has to be resumed: `gcc -O3 -march=native -o clique5 clique5.c`, then for r in 0..3
  `SPLIT0=1 S1M=4 S1R=$r CKPT=n13b_w$r.ckpt CKPT1=n13b_w$r.ckpt1 CKPTR=<earlier .ckpt files, colon separated> ./clique5 13 83 4 $r >> n13b_w$r.out 2>> n13b_w$r.err`,
  each as a registered background task (`run_in_background`), not with `&`: see "Why background jobs die" in `SESSIONS.md`.
* **Kelvin enumerations**: `exp054` (unweighted, exact) is finished for n = 9..20 and `exp053` (second weight optimised) for n = 10..20;
  results in `quantumalgorithms/results/`. **Running (started 2026-12-01 about 07:50 UTC, after the owner's go): the weighted n = 21 search as three shards**
  (55 pairs, about 2.7 h each, 3.4 GB each, so not four): `cd quantumalgorithms; OPENBLAS_NUM_THREADS=1 python3 experiments/exp053_circulant_enumerate.py --n 21 --shard I/3`
  for I = 0..2, each as a registered background task. A killed shard keeps its finished pairs in `results/exp053_n21_shard<I>of3.partial.jsonl` (gitignored): run the same
  command again and it continues. When all three `results/exp053_n21_shard{0..2}of3.json` exist: `... --n 21 --merge 3` (about 20 min; certifies the best three,
  writes `results/exp053_n21.json`), then add n = 21 to the last addendum of Result 102 in `RESEARCH_LOG.md` (the n = 19 and n = 20 text is the model), README and NEXT_STEPS.
  Beyond n = 21 is not practical here (n = 22 needs about 7 GB per shard and about 9 h with two shards).
* **A402186 7-colourings**: `cd erdos160; ./ladder7.sh 7 <N> 95 40 25 <seed_offset>` (several copies with different offsets race on the same N).

## Decisions by the owner (2026-11-28)

* Keep the three tracked ELF binaries (`erdos1016/arcform/arcdfs2`, `erdos1016/arcform/gentypes`, `erdos817/ternary`); do not remove them.
* Do not attempt a(14) for A401861 (estimated 100 to 300 CPU-hours) yet.
* Kelvin beyond n = 20: the owner said "go on" on 2026-12-01 after being told n = 21 would need 3 shards (about 3 h, 10 GB); started. n = 22 is not practical here.

## Constraints met in this environment

Memory: the container's limit is about 16 GB in total; four `Problem.value_grad` processes at n = 20 (3.5 GB each) plus a merge were OOM-killed (exit 137), so exp053 now uses `Problem.value` (1.6 GB at n = 20).

No scipy, sympy, mpmath, SAT solver or network installs (installs were refused), so the Kelvin experiments in
`quantumalgorithms` (exp050..054) were rewritten to use numpy and exact integer arithmetic only; everything else uses C and numpy only.
