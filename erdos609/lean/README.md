# Lean 4 part of the L(4) = 7 verification (LEAN_PLAN.md, parts A.2, B, C)

Started 2026-12-04 after the owner's permission to download and run the official Lean 4 toolchain (and Mathlib). Toolchain: Lean 4.36.0 (`lean-4.36.0-linux.zip` from releases.lean-lang.org, 947 MB, unpacked 3.3 GB); Mathlib: shallow clone of the tag `v4.36.0` plus `lake exe cache get` (7.3 GB on disk).
Nothing else in this repository depends on any of this.

| file | what it is | status |
|---|---|---|
| `LratCheck.lean` | command-line checker: DIMACS CNF + LRAT proof -> `Std.Tactic.BVDecide.LRAT.check` (Lean's formally verified LRAT checker, `check_sound : check proof cnf -> cnf.Unsat`) | works; results below |
| `Pullback.lean` | step 3b of `L4_PROOF.md` (every composition of 17 into 9 positive parts has at most 41 pairs with adjacent labels, and 41 is attained) by `decide +kernel` | checks in 13 s, 2 GB; `#print axioms` lists no axiom for `pb_le_41` and `pb_not_le_40` |
| `Statement.lean` | the formal statement of L(k) <= l with Mathlib's `SimpleGraph` (`Walk.IsCycle`), the definitions of `f` copied from formal-conjectures (commit 9eff2f0), and the link theorem `f4_eq_7_iff : f 4 = 7 <-> LeBound 4 7 /\ ¬ LeBound 4 5` | compiles (2 s, 0.8 GB; two `sorry` warnings): the link theorem is **proved** (axioms `propext`, `Classical.choice`, `Quot.sound`; no `sorryAx`), the two target theorems `L4_le_7`, `L4_not_le_5` are **not proved** (`sorry`) |
| `diff_test_lrat.py` | differential test of `lrat_check.c` against `LratCheck.lean` on mutated proofs | see below |
| `setup_lean.sh` | re-installs the toolchain, Mathlib and the compiled checker on a fresh machine (see below) | tested as described below |

About `Statement.lean`: the definitions in `namespace FC` and `namespace SimpleGraph` are copies of `FormalConjectures/ErdosProblems/609.lean` and `FormalConjecturesForMathlib/Combinatorics/SimpleGraph/Circumference.lean` of https://github.com/google-deepmind/formal-conjectures at commit 9eff2f0c9a99a20a3509096edee655025c1c44f1 (2026-12-04), not imports (their repository pins Lean/Mathlib v4.33.1; this file is compiled with v4.36.0), so a later change there is not noticed. `hasMono_iff` shows that their "monochromatic odd cycle of length <= m" is my `HasMonoOddCycle`; `f4_eq_7_iff` handles the infimum in `f` (the set is closed upwards, odd cycle lengths exclude 6, and a nonempty set is needed because `sInf ∅ = 0`). What it does not do: judge whether their `f` is what Erdős meant (that is their review), or prove either bound.

## Where the installation lives, and how to get it back

On the machine of the 2026-12-04 session (none of this is in git): the toolchain is `/home/user/lean-4.36.0-linux` (3.3 GB), Mathlib v4.36.0 with its cache is `/home/user/leanprover-community/mathlib4` (7.3 GB), the compiled checker is `/home/user/lean-tools/lratcheck`.
The container of that session had been restarted at 13:21 UTC, and files from 2026-11-22 and a Lean 4.35.0 + Mathlib installation from 2026-11-27 (20 GB, `/home/user/lsernau`, a different project, not used here) were still intact: so far a container restart has kept the disk and lost only running processes. That is an observation over 12 days, not a guarantee; a new session starts on a fresh machine.

`bash setup_lean.sh [PREFIX]` re-creates the toolchain, the checker and Mathlib (idempotent; about 7 minutes for everything, about 1 minute for the toolchain alone with `SKIP_MATHLIB=1`). The toolchain zip is checked against the SHA-256 of the file that was used on 2026-12-04.
Tested: on the existing installation (all steps skipped except building the checker; both smoke tests passed), and with `SKIP_MATHLIB=1` on an empty directory (download, hash check, unzip, build and smoke test passed in about a minute; same Lean commit 611c117 as the installed one). Not tested on an empty directory: the Mathlib clone and `lake exe cache get`, which were run by hand on 2026-12-04 (the log shows 9 117 cache files).

## Build and run

```
# toolchain and Mathlib: bash setup_lean.sh (see above); by hand: unzip lean-4.36.0-linux.zip from releases.lean-lang.org (no installer script is run), then
LEAN=/home/user/lean-4.36.0-linux
$LEAN/bin/lean -c LratCheck.c LratCheck.lean && $LEAN/bin/leanc -O3 -o lratcheck LratCheck.c      # the checker, about 10 seconds
./lratcheck FILE.cnf FILE.lrat                                                                    # exit 0 = VERIFIED
python ../small_values_cert.py --dir D ; ../drup2lrat D/small_k3_L7.cnf D/small_k3_L7.drup > D/small_k3_L7.lrat ; ./lratcheck D/small_k3_L7.cnf D/small_k3_L7.lrat
$LEAN/bin/lean Pullback.lean                                                                       # the kernel computation of step 3b
# Statement.lean needs Mathlib: in a checkout of mathlib4 at v4.36.0 after `lake exe cache get`:  lake env lean /path/to/Statement.lean
```

## What "VERIFIED" means here

`LratCheck.lean` runs the checker as a compiled program (`lean -c`, `leanc`). The soundness of the checker is a theorem of Lean's library (`Std.Tactic.BVDecide.LRAT.check_sound`), so what is trusted is: the Lean kernel (for that theorem), the Lean compiler and runtime
(that the compiled `check` computes what the kernel-checked definition says; the same trust as `bv_decide`, which uses `ofReduceBool`), my DIMACS reader (30 lines at the top of `LratCheck.lean`), and the generators that write the CNF files (tested separately, see README item 17).
It does not produce a Lean theorem about the cubes; it is a second, independent checker with a formally verified core. The checker numbers the lemmas by position and ignores the ids in the file, so it rejects an LRAT proof with gaps in its ids; `drup2lrat` writes dense ids.

## Results (`results/audit/lean_lrat_checks.log`)

All checks: Lean 4.36.0, the 4-core / 16 GB machine of the session. "check" is the time of `LRAT.check` alone; reading the proof and the CNF is listed separately in the log. Every line of the log says VERIFIED; nothing was rejected.

| proof | clauses | proof steps | check |
|---|---|---|---|
| L(1) <= 7 (`small_values_cert.py`) | 4 | 1 | 0.0 s |
| L(2) <= 7 (`small_values_cert.py`) | 64 | 32 | 0.0 s |
| L(3) <= 7 (`small_values_cert.py`) | 43 812 | 1 327 886 | 6.0 s |
| step 3a: no non-bipartite graph on 17 vertices, odd girth >= 11, >= 34 edges, shortest odd cycle 11 (`edgebound_cert.py 17 11 34`) | 43 711 | 1 042 835 | 8.0 s |
| step 3a: no non-bipartite graph on 17 vertices, odd girth >= 11, >= 34 edges, shortest odd cycle 13 (`edgebound_cert.py 17 11 34`) | 43 734 | 56 358 | 0.2 s |
| step 3a: no non-bipartite graph on 17 vertices, odd girth >= 11, >= 34 edges, shortest odd cycle 15 (`edgebound_cert.py 17 11 34`) | 43 761 | 8 035 | 0.0 s |
| step 3a: no non-bipartite graph on 17 vertices, odd girth >= 11, >= 34 edges, shortest odd cycle 17 (`edgebound_cert.py 17 11 34`) | 43 792 | 1 | 0.0 s |
| lemma of step 5 (final CNF of `lemma_hom_cegar.py`) | 45 960 | 755 752 | 8.9 s |

The cubes of step 7 (CNFs and DRUP proofs written by `cube_proof.py` with CaDiCaL 1.5.3, converted by `drup2lrat`; **14 of the 21**: cubes 0, 1, 2, 3, 4, 6, 7, 8, 9, 11, 13, 15, 17, 18):

| cube | clauses | proof steps | LRAT file | read proof | check | peak memory | SHA-256 of the CNF |
|---|---|---|---|---|---|---|---|
| 0 | 257 457 | 2 664 019 | 517 MB | 4.6 s | 17.3 s | 1.6 GB | `cbb54afa85d21ef3...` |
| 1 | 257 757 | 2 739 244 | 552 MB | 5.1 s | 21.8 s | 2.1 GB | `06e3bb64915d27e4...` |
| 2 | 258 657 | 2 515 687 | 482 MB | 6.3 s | 18.7 s | 1.9 GB | `b89c469d341bd421...` |
| 3 | 256 858 | 2 640 283 | 547 MB | 4.8 s | 17.2 s | 2.1 GB | `e9814094cd1f94c1...` |
| 4 | 256 559 | 2 889 744 | 604 MB | 6.0 s | 21.7 s | 2.0 GB | `d79bec2b82ceb9c3...` |
| 6 | 255 961 | 2 632 214 | 594 MB | 5.6 s | 20.2 s | 2.1 GB | `2cc941d36987fe3f...` |
| 7 | 256 261 | 2 823 789 | 672 MB | 7.4 s | 25.6 s | 2.4 GB | `16f43c6285f3ea19...` |
| 8 | 256 261 | 2 915 055 | 640 MB | 6.6 s | 25.2 s | 2.4 GB | `ac327a6023c62b3d...` |
| 9 | 256 262 | 2 767 605 | 548 MB | 5.6 s | 21.2 s | 1.9 GB | `6a0f3db8b157210d...` |
| 11 | 255 663 | 2 733 644 | 697 MB | 6.3 s | 25.9 s | 2.6 GB | `b959b2dfafe651cf...` |
| 13 | 256 263 | 2 472 982 | 501 MB | 4.5 s | 18.1 s | 1.9 GB | `ef9651fd95cc4bcb...` |
| 15 | 256 263 | 2 543 194 | 530 MB | 5.1 s | 21.3 s | 1.9 GB | `aacdb4340ae8e090...` |
| 17 | 256 863 | 2 637 094 | 555 MB | 6.3 s | 21.4 s | 1.8 GB | `1be7a37533658c0c...` |
| 18 | 255 664 | 2 704 583 | 654 MB | 6.5 s | 24.8 s | 2.4 GB | `e7aaf48ba0aff1a6...` |

Not run through the Lean checker in the time available: cubes 5, 10, 12, 14, 16, 19, 20 (their LRAT files are 0.70-1.42 GB; the memory of the Lean checker grew with the file, about 3.9 times its size, so the largest should need about 5 GB: untested). `lrat_check` accepted all 21 (README item 14), `drup_check` all 21 DRUP proofs.
The CNF of a cube is a deterministic function of its index (`oddcycle_c9_cubes.py`); the SHA-256 values identify the files that were checked, so a later run of `cube_proof.py IDX` can be compared with them. The Lean check was run directly on the files `cube_proof.py` writes and on the LRAT file `drup2lrat` writes from its DRUP proof; all of these are scratch files that are not stored (0.3-1.4 GB each).

Differential test (`diff_test_lrat.py`, `results/audit/lean_lrat_differential.log`): seed 7, three proofs (L(2) <= 7, and the edge-count proofs for shortest odd cycles 15 and 13), 277 mutated proofs (a literal flipped, a hint replaced, a hint dropped, a whole lemma line dropped, a literal dropped; one truncated file per proof; mutations that do not apply to a short lemma were skipped) were given to `lrat_check` and to the Lean checker. The three unmutated proofs are accepted by both. **249 mutants got the same verdict** (248 rejected by both, 1 accepted by both, a mutation that left the proof valid) and **28 got different verdicts**, all explained: 25 are lemma lines that were dropped without anything referring to them later: the ids then have a gap, `lrat_check` uses the ids of the file (standard LRAT) and accepts, Lean's checker numbers the lemmas by position, ignores the ids in the file, and rejects (35 other dropped lemmas were referenced later and rejected by both); 3 are truncated files, which Lean's parser reports as malformed input (exit code 2, counted as ERR) while `lrat_check` rejects the proof. There was no mutant that `lrat_check` rejected and Lean accepted. So on these mutants Lean's checker was never more lenient than `lrat_check`, and stricter only through the id convention and its parser. The mutants are random and few; this is a consistency check of two checkers, not a proof of either.

## Not done, and what is the next step

* The case list of step 6 (the 21 profiles) is not checked in Lean: a first version with lists of lists (`comps`, `eraseDups`, `decide +kernel`) ran out of memory in the kernel (more than 7 GB; a Boolean recursion like `Pullback.lean` needs 2 GB for the 12 870 compositions of step 3b alone).
  It is still checked only by independent Python code (`check_profiles.py`). A proof that the recursion in `Pullback.lean` enumerates exactly the compositions is also missing (it is a short recursion; read it).
* Part B (that the CNF of a cube encodes the problem) and part C (the chain as Lean theorems) are not started beyond `Statement.lean`. The next steps are in `../LEAN_PLAN.md`; the order I would take: (1) the lower bound `L4_not_le_5` (explicit colouring; the bridge from Mathlib's `Walk.IsCycle` to a decidable check of closed walks of length <= 5 is the work);
  (2) soundness of the walk encoding in Lean; (3) the pullback lemma; (4) the lex-leader symmetry clauses, which are the hardest part (alternative: the cubes without symmetry clauses, which were also solved).
