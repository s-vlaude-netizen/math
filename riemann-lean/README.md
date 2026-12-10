# Machine check of the Lean proof of the Riemann hypothesis (compact edition)

Done on 2026-11-27 in a cloud container with 4 cores and 16 GB RAM. This folder holds the scripts and the
results only, not the authors' Lean source (see "Reproduce"). **Follow-up of 2026-12-06 (independent kernels, the toolchain's
Comparator, a compacter copy): `KERNEL_CHECK.md`.**

<!-- RECORD-S-BEGIN -->
**Record status, dated: 2026-12-10 10:21 UTC** (when the public sources were last checked; the tree was made, rebuilt in full and kernel-checked earlier the same day: last edit 2026-12-10 00:40:25 UTC, last kernel verdict 09:58:15 UTC). Three statements, each with its own measure, and all narrow. **(1) Lean tokens in ordinary Lean spelling** (`compact-tools/tokenscore.py`: a name, numeral, string or operator counts one; comments, whitespace and `;` do not count, so renaming, packing lines, line breaks for `;` and `fun`/`λ` swaps cannot move it): `grh-record-src/` has **1,451,641**, the lowest of the 10 such trees I measured, but by a margin that I read as a tie (my own measure, computed with a regular-expression lexer): 817 fewer (0.056 %) than the nearest (Ahalikai, 1,452,458), 936 fewer (0.064 %) than the Astra edition and 1,506 fewer (0.10 %) than the authors' own compact edition (1,453,147). The first place of the public "Shortest Riemann Hypothesis Proof" challenge (1,459,937) and pull request #3 (36,970 lines, 1,465,727) have more tokens than the authors' edition. Pull request #4 (25,643 lines claimed, opened 2026-12-10, not built by me) counts 1,149,146 tokens, but only because it spells keywords that stand for several tokens as single characters; written out again with its own map (`compact-tools/expandmap.py`) it has 1,563,804, so that count is not comparable (`RECORD_STATUS.md`, section 0). **(2) Fewest non-whitespace characters among the editions that keep the authors' file structure and identifiers** (comments blanked): **4,498,225**, 12,923 fewer (0.29 %) than the authors' edition (4,511,148), 11,192 fewer (0.25 %) than Astra and 11,264 fewer (0.25 %) than the first place; pull requests #3 and #4, dimatr and Ahalikai have fewer, by merging files, packing lines, renaming or respelling, which this project's rules exclude (`COMPACT_LOG.md`, section 1). **(3) Compressed size** (`compact-tools/xzscore.py`: xz of the comment-free text with white space normalised, which a respelling of keywords hardly moves): 1,408,332 bytes, 0.10 % under the authors' edition (1,409,700); every edition that keeps the names is within 0.25 % of that edition, pull request #3 is 3.2 % under (renamed identifiers) and pull request #4 3.5 % under (names and respelling together). **Not claimed:** the challenge's own score (lines of at most 100 characters, comments free): this tree has 76,393 (round 2: 76,274; baseline 76,194), the first place 49,372 (merged 2026-11-30), pull request #3 36,970 and pull request #4 25,643, not yet verified by the challenge; their lead is spelling and layout (renamed identifiers, aliased Mathlib theorems, merged files, packed lines, one-character keywords), not a shorter proof, and nothing was submitted anywhere. Table, sources, search method, limits and how to renew the claim: `RECORD_STATUS.md`.
<!-- RECORD-S-END -->

**Compacter source, kept in git (2026-12-07):** `grh-compacter-src/` holds the full source of the shortened copy (76,159 lines, comments and blank lines removed; about 1,520 pages at 50 lines per page). It is the same proof as the authors' `grh-compact`, only without comments, and it passed the full `lake comparator` chain. See its README for sizes and what this does and does not mean.

<!-- RECORD-A-BEGIN -->
**Further compacted source, kept in git (2026-12-08 and 2026-12-09):** `grh-record-src/` is `grh-compacter` shortened further in two rounds, with Lean as the judge of every edit: 4,511,710 to 4,499,690 non-whitespace characters (0.27 % fewer; 20.7 % fewer than the authors' own `grh-compact`, nearly all of that being the comments that `grh-compacter` had already dropped), 76,239 lines (80 more than `grh-compacter` had at the start: `noncomputable section` lines added in the first round, minus lines that the second round removed with unused imports), about 1,525 pages at 50 lines per page (1,271 at 60). The first round (2026-12-08) made notation edits only; the second (2026-12-09) merged seven proof bodies of the Astra edition and removed unused imports, `open` names, simp arguments and superfluous `noncomputable` modifiers (`COMPACT_LOG_ROUND2.md`): the same declarations, the same five statements. It was rebuilt in full (0 errors), the axioms are unchanged, and the comparator's kernels were run again on its own export: the complete `lake comparator` run (statement comparison against `Challenge`, axiom check, then nanoda 0.4.33, nanoda 0.4.19, con-ron, con-leche, lean4lean and Lean's own kernel) ended with `Your solution is okay!`. Account, including weaknesses of the checking method that I found on the way: `COMPACT_LOG.md`, `COMPACT_LOG_ROUND2.md`.
<!-- RECORD-A-END -->

## Bottom line

In the formal sense this is a machine-checked proof: Lean's kernel accepted proofs of the five theorems from the three standard axioms, in a clean build
and again in a module-by-module replay, and the headline statement is Mathlib's `RiemannHypothesis`, whose definition I checked against the standard
statement (below, and `STATEMENTS_AUDIT.md`). Relative to that, `riemannHypothesis` is a theorem. What the first run on 2026-11-27 did not take out of the
trusted base: the Lean kernel itself (both checks used the same kernel code), Mathlib as downloaded (prebuilt, not replayed) and the standard axioms.
**The follow-up on 2026-12-06 (`KERNEL_CHECK.md`) took the first two out: the independent second-kernel check was done.** Three separate re-implementations of
the kernel (nanoda, con-ron, con-leche) accepted the complete dependency closure of the five theorems, 204,579 declarations including the 160,627 Mathlib and
9,340 Lean core declarations the proof uses, and the statement comparison and axiom check of the toolchain's `lake comparator` passed. On a mechanically shortened copy (comments and blank lines removed, 112,827 to 76,159 lines) the whole chain of the comparator's kernels (nanoda 0.4.33 and 0.4.19, con-ron, con-leche, lean4lean and Lean's own replay) ran through and the comparator ended with `Your solution is okay!`. What stays:
the type theory all kernels share, the standard axioms, the human reading of the statements, and the fact that no mathematician has read the proof through
(the authors' README says so).

<!-- RECORD-B-BEGIN -->
**Further compacted copy (2026-12-09, `COMPACT_LOG_ROUND2.md`).** The same chain was run on a copy that is shorter by another 3,800 non-whitespace characters than the one of 2026-12-08 (4,499,128 with comments blanked; 20.7 % below the authors' `grh-compact`, counting their comments): the complete `lake comparator` run (statement comparison against `Challenge`, axiom check, then nanoda 0.4.33, nanoda 0.4.19, con-ron, con-leche, lean4lean and Lean's own kernel) ended with `Your solution is okay!`. On 2026-12-09 18:40 UTC it had the lowest token count of the 10 editions I measured, by a margin that is a tie within the error of the measure, and the fewest non-whitespace characters of those that keep the authors' file structure and names, of those I could find (the dated status, with the shorter entries that exist by other measures: `RECORD_STATUS.md`); it is not a shorter proof, and the gain over `grh-compacter` is small enough that "record" mostly means "comments gone" (`COMPACT_LOG.md`, sections 2 and 7).
<!-- RECORD-B-END -->

## What was checked

* **Source:** <https://github.com/lsernau/grh-lean>, commit `72fead102f663d5c7a407964a13dc0cf9d977207`, directory
  `grh-compact/`: 794 Lean files, 112,827 lines (about 1,900 printed pages at 60 lines per page).
  Lean v4.35.0 (commit `eb6cafb7`), Lake 5.0.0, Mathlib `56a005855ea17e0b0958f73ec801ae140b0a1679`
  (taken from the prebuilt Mathlib cache with `lake exe cache get`; Mathlib itself is 2.34 million lines).
* **Not built:** the 17,374,215-line original (175,187 files, Lean 4.33.1; 14-part tarball from alpo.ge, announced
  in <https://alpo.ge/remark.pdf>). I downloaded and scanned it (the counts match the published ones) but did not build it:
  the verifiers report about 8 h on a 192-core machine, which is roughly 770 thread-hours, and 82-99 GiB of RAM
  for the kernel check.

## Results

| Check | Result |
|---|---|
| `lake build` (clean environment, no credentials) | "Build completed successfully (9843 jobs)": all 794 project modules built, 0 errors, 298 warning lines (264 deprecations), none mentioning `sorry`. About 2 h wall clock on 4 cores; summed module time 7.6 h; slowest module 178 s. See `results/build_summary.txt`. |
| `#print axioms` for the five theorems | `[propext, Classical.choice, Quot.sound]` for all five (`results/axioms.txt`). |
| The headline statement | `riemannHypothesis : RiemannHypothesis`. `RiemannHypothesis` and `riemannZeta` are declared in `Mathlib.NumberTheory.LSeries.RiemannZeta`; `DirichletCharacter.LFunction` in `Mathlib.NumberTheory.LSeries.DirichletContinuation`. The project does not redefine them. The other four statements (GRH for Dirichlet L-functions) are the four definitions in the 16-line `src/Statements.lean`, which imports only Mathlib (`results/statement.txt`). |
| Challenge vs solution | `Challenge.lean` (the five statements with `sorry`) and `Main` give the same five theorem types, as Lean `Expr`s, and the same five definitions (type and value hash). The challenge proofs are `sorry`, the solution proofs contain none (`results/dump_Challenge.txt`, `results/dump_Main.txt`, compared with `diff`). This is a stand-in for the authors' tool Comparator, without its kernel replay. |
| Source scan of `src/` | No `sorry`, `axiom`, `native_decide`, `unsafe`, `implemented_by`, `extern`, `opaque`, `partial def`, `skipKernelTC`, `addDecl`, `addDeclWithoutChecking`, `import Lean`, custom syntax or macros, `IO` file or process calls. Three uses of `decide +kernel`, covered by the axiom check. |
| Kernel replay with `leanchecker` | **794 of 794 modules OK, 0 failures, all logs empty.** Each module is replayed on its own through Lean's kernel against its imports (`scripts/lc_one.sh`, 4 at a time by `scripts/lc_all.sh`); 26.6 min wall clock (`results/leanchecker_results.txt`). |
| Independent kernels (2026-12-06) | The five theorems and everything they depend on, exported by `lean4export` (204,579 declaration records = 209,639 constants, 160,627 of them from Mathlib, 9,340 from Lean core; sha256 `e4e38359...297a`), accepted by **nanoda v0.4.33** (Rust, 11 min), **con-ron** (Rust, 4.5 min) and **con-leche** (Lean, 10 min). All seven checkers I ran reject a mutated export with a bogus `False` theorem. `KERNEL_CHECK.md` sections 1-3. |
| Comparator (2026-12-06) | `lake comparator --paranoid` (Lean 4.35.0) on the unchanged project: statement comparison and axiom check passed, Lean's paranoid kernel replay of its own export accepted; the run was cut short by my own 2-hour task limit (my mistake), so the same comparison and axiom check were repeated standalone with the toolchain's library functions on its two exports: `VERIFY-COMPARE: PASSED` (the five statements equal to `Challenge.lean`'s, the closure of the statements identical, only `propext`, `Classical.choice`, `Quot.sound`). Negative control: the `sorry` version of the statements offered as solution is rejected ("Illegal axiom detected: 'sorryAx'"). A challenge export with one numeral of a statement changed (the 2 of the critical line 1/2) is rejected as well ("Const does not match between challenge and target 'PrimitiveDirichletLZerosOnLine'"). A second run from export files, on the compacter copy, ran through every kernel (nanoda 0.4.33 and 0.4.19, con-ron, con-leche, lean4lean and Lean's own replay) and the comparator ended with `Your solution is okay!`. `KERNEL_CHECK.md` section 4. |
| Compacter copy (2026-12-06) | Comments and blank lines removed from 792 of the 794 files: 112,827 to 76,159 lines (-32.5 %), 7.42 to 5.92 MB (-20.3 %). Removing dead declarations does not work (they are needed at elaboration), see `KERNEL_CHECK.md` section 5. The copy builds (9,843 jobs, 0 errors, the same 290 warning lines as the original's replay), the five theorems have the same axioms, and its export differs from the original's in 99 of 94.9 million lines, all of them names (17 auxiliary constants `_auto_N`, 82 bound-variable names `fwd`/`fwd_1`). All 99 lines come from the module doc comments of eight modules: deleting only the module doc of those eight files reproduces them (`results/comment_bisect.txt`). On its own export the full comparator chain ran through (statement comparison and axiom check, then nanoda 0.4.33 and 0.4.19, con-ron, con-leche, lean4lean and Lean's own replay) and the comparator ended with `Your solution is okay!`. |
| Further compaction (2026-12-08) | `grh-record-src/`: 341 of 794 files changed by notation edits found with Lean as the oracle (namespace prefixes dropped where the namespace is already open, one `noncomputable section` per file, two `end`s, one `open`): 4,511,710 to 4,503,490 non-whitespace characters (-0.18 %), 76,159 to 76,309 lines. The first full rebuild failed in a file that no edit had touched, because an edit in another file had silently changed the simp set that file registers; 60 such hunks in 50 files were reverted (`COMPACT_LOG.md` section 6a). Then: `lake build` ok (9,843 jobs, 0 errors, no `sorry`), axioms unchanged (all five `[propext, Classical.choice, Quot.sound]`), the `Challenge` export byte-identical, the `Main` export different from the compacter's only in 52 auxiliary constant names of 10 declarations (`compact-log/export_names_diff.txt`). Kernels on the new export: `lake comparator` once with all kernels (statement comparison, axiom check, nanoda 0.4.33, nanoda 0.4.19, con-ron, con-leche, lean4lean, Lean's own kernel): **`Your solution is okay!`** (05:41 to 07:45 UTC). Before that, nanoda 0.4.33 and Lean's own kernel in one comparator run, and con-ron, con-leche and lean4lean each directly on the export file, had accepted it as well. |

## What this does not show

* It is one more independent compile on another machine, not a review. The announcement material says that no
  human has read the proof through yet, and nothing here judges the mathematics. What was checked is that Lean's
  kernel accepts the five theorems as stated, and that the headline statement is Mathlib's formulation of the
  Riemann hypothesis.
* `leanchecker` replays through the same Lean kernel. Its own documentation calls it a tool to detect "environment
  hacking" and says it is not an external verifier, so a kernel bug would not be caught. Mathlib's own
  declarations came from the prebuilt cache and were not replayed here. The authors' README says they ran
  Comparator on this folder (its `comparator.json` enables the independent kernel nanoda) and that this needs about
  64 GB of memory and a few hours; that was not run here. **(Superseded on 2026-12-06: independent kernels and the
  toolchain's Comparator were run on 16 GB, see `KERNEL_CHECK.md`; the closure they checked contains the Mathlib and
  core declarations the proof uses.)** What remains is that the kernels all implement the same type theory and read
  the same export format, and that I did not audit their code.
* The three Dirichlet-L theorems say nothing about zeros with real part at most 0 (authors' README).

## Is the headline statement the Riemann hypothesis? (added 2026-11-28)

`riemannHypothesis : RiemannHypothesis`, and `RiemannHypothesis` is Mathlib's, declared in
`Mathlib/NumberTheory/LSeries/RiemannZeta.lean` (the file header says "Authors: David Loeffler", 2023; I did not trace who added
the definition line itself):

    def RiemannHypothesis : Prop :=
      ∀ (s : ℂ) (_ : riemannZeta s = 0) (_ : ¬∃ n : ℕ, s = -2 * (n + 1)) (_ : s ≠ 1), s.re = 1 / 2

Read: every zero of ζ other than the trivial zeros -2, -4, -6, ... (and other than s = 1) has real part 1/2.
Why `riemannZeta` is the real ζ (all proved in the Mathlib revision used here): `differentiableAt_riemannZeta` (holomorphic away from
s = 1), `zeta_eq_tsum_one_div_nat_cpow` (equal to the series for Re s > 1), `riemannZeta_eulerProduct`, `riemannZeta_one_sub`
(functional equation), `riemannZeta_neg_two_mul_nat_add_one` (trivial zeros), `riemannZeta_zero` (ζ(0) = -1/2). A function holomorphic
on the connected set ℂ∖{1} is fixed by its values on Re s > 1, so only the value at s = 1 is a convention; Mathlib sets it to
(γ − log 4π)/2 and proves it is not 0 (`riemannZeta_one_ne_zero`), so the clause `s ≠ 1` is harmless.

Who made what: Mathlib is the Lean community's library, not Anthropic's (35,419 commits in the checked-out history, none with an
anthropic author address, which is weak evidence by itself). The proof repository's own README says its proof is based on
Alpöge's "with Claude" and carries "Copyright 2026 Anthropic, PBC", so the proof and the definition it is measured against come
from different parties. No body certifies a formal statement; the Lean FRO / Mathlib Initiative post
<https://leanprover-community.github.io/blog/posts/riemann-hypothesis/> (2026-11-21) is reported to say that the statement was
vetted by experts in Lean and number theory and compared with the proof by `comparator` and `con-leche` (second-hand summary, not
read directly here, and it is the stewards' own statement). Lean checks proofs, not that a definition means what its name says:
that part is a human reading of the three lines above. The four GRH statements are different: the authors define them in
`src/Statements.lean`, they are not Mathlib's. I read them separately, with Lean cross-checks that use only Mathlib: see
`STATEMENTS_AUDIT.md` (all five theorems follow from the single textbook statement "GRH for primitive Dirichlet characters").

## Reproduce

```bash
git clone https://github.com/lsernau/grh-lean && cd grh-lean && git checkout 72fead102f663d5c7a407964a13dc0cf9d977207
cd grh-compact
# install elan (https://github.com/leanprover/elan); it reads lean-toolchain and fetches Lean v4.35.0
lake exe cache get && lake build                    # about 2 h on 4 cores
lake env lean scripts/PrintAxioms.lean              # the five axiom lists
lake env lean /path/to/scripts/Statement.lean       # statement and where each name is declared
lake build Challenge                                # five `sorry` warnings are expected
lake env lean /path/to/scripts/DumpChallenge.lean   # then DumpMain.lean; compare the THM and DEF lines
lake env leanchecker Statements                     # one module; scripts/lc_all.sh loops over all of them
lake env lean /path/to/scripts/AuditStatements.lean    # the cross-checks of STATEMENTS_AUDIT.md (about 10-30 s)
```

`scripts/run.sh` is the clean-environment wrapper used for every command (paths are those of this container).
The commands of the 2026-12-06 follow-up (exports, nanoda / con-ron / con-leche, `lake comparator`, the compacter copy) are in
`KERNEL_CHECK.md`, section 7, with their scripts in `kernel-check/scripts/`.

## Lessons for reuse of the scripts

* Load one Mathlib-sized environment per process. Two in one `lean --run` process fell back to heap copies of the
  `.olean` files (9.6 GB heap) and thrashed the disk; the two `Dump*.lean` files do one side each.
* `ConstantInfo.value?` returns `none` for theorems unless `allowOpaque := true`.
* A `leanchecker` process shows 6-7 GB resident, but only about 250 MB of that is private heap; the rest is the
  shared `.olean` mapping, so four in parallel are fine on 16 GB.

## Sources

Wikipedia "Riemann hypothesis"; Lean community blog <https://leanprover-community.github.io/blog/posts/riemann-hypothesis/>;
Andrew Sutherland's verification pages <https://math.mit.edu/~drew/grh/> and <https://math.mit.edu/~drew/shortgrh/>;
Alpöge's announcement <https://alpo.ge/remark.pdf> (about 4 pages); <https://github.com/lsernau/grh-lean>.
