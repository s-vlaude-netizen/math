# Compacting the Lean proof of the Riemann hypothesis further (2026-12-07/08)

**In one paragraph.** Starting from `grh-compacter` (the authors' `grh-compact`, commit `72fead10`, with comments and blank lines removed), I shortened the text
once more with Lean as the judge of every edit: 4,511,710 to 4,503,490 non-whitespace characters (-8,220 characters, 0.18 % fewer). That is small. The edits only change notation
(shorter names where a namespace is already open, one `noncomputable section` per file instead of `noncomputable` on every definition, a few dropped `end`s
and merged `open`s); the mathematics, the declarations and the proofs are the same. The line count went **up** by 150 lines, because of the added `noncomputable section`
lines. **Status when this file was generated:** the build, the axiom check and the export passed. One `lake comparator` run (statement comparison against `Challenge`, axiom check, nanoda 0.4.33, Lean's own kernel) ended with `Your solution is okay!`, and con-ron, con-leche and lean4lean accepted the new export; only the complete comparator run with all kernels in one was still running. This paragraph is rewritten when it ends.

## 1. What was asked, and the rules I followed

Make the proof shorter by legitimate means only: use existing Mathlib lemmas where they replace project lemmas, pull repeated sequences of steps out into reusable lemmas,
delete what is not needed. Not legitimate, and not done: writing everything on one line, removing line breaks, replacing `fun` by `λ` or `↦` by `=>` (or the reverse) to move a count,
renaming identifiers to shorter ones. The measure is the number of characters that are not whitespace; build time is secondary; correctness must not be lost.

## 2. Sizes (characters are Unicode code points; whitespace = anything `str.isspace()` accepts)

| edition | files | lines | characters | non-whitespace characters | pages (50 lines) | pages (60 lines) | pages (3,000 characters) |
|---|---|---|---|---|---|---|---|
| `grh` (readable, the authors) | 803 | 477,124 | 28,605,259 | 22,273,475 | 9,542 | 7,952 | 9,535 |
| `grh-compact` (the authors) | 794 | 112,827 | 7,036,056 | 5,676,486 | 2,257 | 1,880 | 2,345 |
| `grh-compacter` (comments, blank lines removed) | 794 | 76,159 | 5,589,740 | 4,511,710 | 1,523 | 1,269 | 1,863 |
| **this run** | 794 | **76,309** | **5,581,372** | **4,503,490** | **1,526** | **1,272** | **1,860** |

Pages are my own estimate (monospace code; the 1,900 in the question is the 60-lines-per-page figure for `grh-compact`: 1,880). "Under 1,900 pages": yes, by every convention in the table (1,272 at 60 lines per page; the upstream edition with comments is at 1,880). "Under 1,000 pages": no at 50 or 60 lines or 3,000 characters per page; it would take 77 or more lines per page (a small font: 954 pages at 80 lines).
Most of the reduction against the authors' `grh-compact` (1,172,996 non-whitespace characters, 20.7 %) comes from deleting the comments, which carry no formal content;
this run adds the 0.18 % described below. Whether this is "the smallest Lean proof of the Riemann hypothesis" I cannot say beyond this: I know of no other complete formal
proof of the statement, so the comparison is with the authors' own editions. The authors' README describes its compact edition as "about 76,000 lines of code; 95,000 non-blank lines with comments; 113,000 lines in all", so by their own measure (lines of code) the comparison starts from the same 76,000 that this run (76,309 lines) ends at.

## 3. What shortened the text

All edits were found by trying them with Lean (a trial compile of the edited file, accepted only if it compiles and its constants equal the original's, section 5; section 6 says what that does not cover).

| kind | what | non-whitespace characters saved |
|---|---|---|
| `ns`, `nsS`, `nsD`, `opn` | drop a namespace prefix that the file has already opened (`Algebra.norm` to `norm` where `open Algebra` is in force), in proofs, in statements, in headers; the `opn` edits of pass 2 first add one `open X` line (its cost is counted) and then strip `X.` | 5,144 |
| `nc` | one `noncomputable section` after the imports instead of `noncomputable` in front of each definition (147 files get the section line, 462 `noncomputable` modifiers go) | 3,066 |
| `end`, `open` | drop an `end` at the end of a file (2 files); merge consecutive `open` lines (1 file) | 10 |
| total | 341 of 794 files changed | 8,220 |

Pass 1 looked at all 792 files below the two root files (354 changed, 8,619 characters, counted before the revert below). Pass 2 (`opn`) looked at 15 of the 200 files with the largest estimated potential, changed 6 of them and saved 245 characters; I stopped it there because it yielded about 6 characters a minute and the container restarted at 01:42 UTC anyway. Together the two passes saved 8,864 characters; 644 of them were taken back again by `revert_dangerous.py` (section 6a), which leaves the 8,220 of the table. Per-file results: `compact-log/results.tsv`, `compact-log/results_opn.tsv`; the complete change: `compact-log/golf.patch` (a `git diff` of `src/` against `grh-compacter`; apply with `patch -p1` inside a copy of `grh-compacter-src/`).

## 4. What I measured and what gave nothing (all on `grh-compacter`)

* About 500 trial variants of existing proofs (delete a `simp` argument, delete a line, replace a whole proof by `grind`, `simp`, `omega`, ...): 0 accepted. The authors had already golfed this way.
* Statements that occur twice (up to alpha-equivalence): 2 groups only, project against project or against Mathlib.
* Library search (`exact?`: does one Mathlib or core lemma, applied to the theorem's own hypotheses, prove it?) on 570 theorems with at least 150 non-whitespace characters: 0 hits (`compact-tools/LibScan.lean`).
* Imports: 1,400 `import` lines (55,286 characters), none implied by another import of the same file.
* Repeated header lines (`open`, `variable`, `attribute`, `set_option`) that occur three or more times: about 10,000 characters in all. Binder lists that two consecutive declarations share and that a `variable` line could carry: at most 6,206 characters (an upper bound before the cost of the `variable` and `include` lines). The authors already use `variable` (1,848 lines) and `include` (373).
* Size distribution: 10,933 declarations, median 170 and mean 392 non-whitespace characters, the largest 8,601; the 1,000 largest hold half of the text, so there is no single place to attack. `set_option` occurs 45 times in all.
* `fun x ↦ ...` that could be `(· ...)`: a few hundred characters at most. `lemma` is already used instead of `theorem` (6,194 against 14), and `↦` instead of `=>`.
* Dead declarations: 0.15 %, and they are needed at elaboration (`KERNEL_CHECK.md` section 5).
* Candidates that I measured and did not pursue, because the possible gain is below what a further complete verification round (rebuild, export, kernels: about 7 hours here) is worth, or because the certificate cannot see their effect:
  `open` namespaces that no declaration of the file refers to (956 name tokens in 468 files, at most 10,332 characters; but an `open` can decide which constant a global `attribute [simp] name` command names, section 6a, and 480 of the 794 files have such commands);
  `local`/`scoped` attribute items that no declaration refers to (215 tokens in 152 files, at most 2,973 characters); repeated import sets that one extra module could import for them (7 consecutive pairs occur in two files each, at most 409 characters);
  merging Mathlib imports into `import Mathlib` (the project files import no Mathlib module at all, only project modules: 1,398 `import` lines, 55,260 characters, none redundant). Their sum is a few thousand characters, about 0.1 %.

Reading: the authors' text is already at a local optimum for cheap mechanical shortening. What remains needs mathematics (a different proof of a lemma, a generalisation that merges two lemmas), not search.

## 5. How the result was checked

1. **Every accepted edit** was compiled as the real module (private source tree, same module path, same options as the build) and its constants were compared with the ones of the original build (`compact-tools/OleanDiff.lean`): the same constants (apart from auxiliary `_proof_N`, `match_N`, ... below a theorem), alpha-equivalent types for all of them, and equal values for all non-theorems. For the namespace edits the elaborated proof terms were alpha-equal as well (`proofterm-differences=0` in every log). An edit that failed was reverted. **This certificate has a gap, see section 6.**
2. **Full rebuild** of the edited tree with `lake build` in a clean environment: `lake build` in a clean environment (the project's Lake, no cache for the project modules) ended with `Build completed successfully (9843 jobs)`. The log of that last Lake run replays the stored messages of all modules: 0 errors, no `sorry`, 292 warning lines (264 of them deprecations; the original build had 298 and 264). The run was interrupted twice by restarts of the container and resumed (Lake keeps the finished modules and recompiles what its traces mark stale). The first attempt had failed in `Lib.General.LinearAlgebra.ValuedMatrix` (section 6a); after the revert it went through.
3. **Axioms:** `#print axioms` (`scripts/PrintAxioms.lean`) for `riemannHypothesis`, `riemannZeta_eq_zero_re`, `LFunction_ne_zero_of_half_lt_re`, `LFunction_eq_zero_re`, `LFunction_eq_zero_re_of_isPrimitive`: `[propext, Classical.choice, Quot.sound]` for all five, no `sorryAx`.
4. **Export and kernels.** The comparator-style export of `Challenge` is byte-identical to the stored one (sha256 `20eb99a04b40f6afe1b44931e7ee82b15208542517dc588ace9634acffc41694`). The export of `Main` is **not** byte-identical to the compacter's: 5,172,303,047 bytes, sha256 `fb0458d66e3a076854eb6d21bf11f0180e4ffd521c3bf5757dcda1c1ebf7c741`, against 5,172,274,527 bytes, `6edf436ec099902b16121dd7cd193fc0a3c871e311d479ee053f5ac47596749b`. The sets of declared constants agree except for 52 auxiliary names (`_simp_N_M`, `_proof_N_M`, `match_N_M`) that belong to 10 declarations: 29 only in the old file, 23 only in the new one (`compact-log/export_names_diff.txt`); the numbers of definition, inductive, opaque, quotient and axiom records are equal, the new file has 6 fewer theorem records (aux lemmas). After the first differing place the two files are shifted line against line, so a plain line diff is useless. Therefore the kernels were run again on the new file. Kernel runs: `KERNEL_CHECK.md` section 8 and `compact-log/final_result.txt`.
5. `Statements.lean`, `Main.lean` and `Challenge.lean` are byte-identical to `grh-compacter`'s (the campaign never touched them), so the five statements the comparator compares are literally the same files.

## 6. Two findings about the method

**(a) The constants-only certificate misses edits that change what a module registers in the environment.** The first full rebuild failed in `Lib.General.LinearAlgebra.ValuedMatrix`, a file the campaign had not touched. Cause: in `Lib.General.Groups.ValuationPair` the campaign had shortened `scoped[MatMul] attribute [simp] Matrix.mul_assoc Matrix.mul_add ...` to `mul_assoc mul_add ...`. `Matrix.mul_assoc` is protected, so the short name means the root `mul_assoc`: the file compiles, defines the same constants, and registers a different set of simp lemmas, which the downstream file did not survive. An edit like that is invisible to a comparison of constants (simp sets, instances, reducibility, notations and the tactic syntax stored in auto-parameters are not constants), and downstream modules had been checked only against the *original* oleans of their imports. Had the downstream file not failed, the kernel would still have checked every proof, so correctness was never at stake, but the build would have broken or the proofs changed silently. Remedy: `compact-tools/revert_dangerous.py` puts the original text back for every changed hunk that lies in an `attribute` command (also with `scoped`/`local`/`open ... in`), in any command that is not a plain declaration, in `structure`/`class`/`inductive` commands, and in the signature of a declaration where a binder has a default `:= by ...` (the tactic syntax is stored and re-elaborated at the caller). 60 hunks in 50 files went back, which costs 644 characters; the rebuild then went through (section 5, step 2). What stays is edits in `lemma`/`theorem`/`def`/`abbrev`/`instance` text outside such defaults, where the constants are all that downstream modules see.

**(b) The comparison is up to alpha-equivalence, so it does not see binder names or the names of auxiliary constants.** A stricter comparison (`compact-tools/OleanStrict.lean`: names of all constants, binder names and binder annotations, exact equality of types and values) on the 14 modules with the largest savings gave 5 strictly identical and 9 not: the differences were macro-scope numbers in binder names (`h._@....._hyg.154` against `..._hyg.159`: editing a file shifts the hygiene counter, the same effect that made 99 lines of the compacter's export differ from the original's), different numbering of auxiliary `_proof_N`/`_simp_N` lemmas, and in one module the syntax tree stored in an `_auto_N` definition (the tactic of an auto-parameter, which contains the edited identifier; that case is among the ones now reverted). None of this is a change of statement or proof, but it means that **the export of this tree is not byte-identical to the compacter's**, so the earlier kernel verdicts do not carry over by hash and the kernel chain had to be run again on the new export (section 5, step 4).

## 7. Side effects and remaining doubts

* **More lines.** `noncomputable section` adds one line to each of 147 files: the line count rose from 76,159 to 76,309 although the number of characters fell. By the metric asked for (non-whitespace characters) this is a gain; by lines it is a small loss.
* **`noncomputable section` instead of `noncomputable def`.** In a `noncomputable section` Lean still compiles every definition that can be compiled and marks only the others noncomputable, so definitions that were computable stay computable; a definition that was computable and is now compiled differently would show up in the kernel-visible constants, and there was none (step 1). Nothing the kernel sees depends on it.
* **Same trust base as before** (`README.md`, `KERNEL_CHECK.md`, `STATEMENTS_AUDIT.md`): the type theory that all kernels share, the three standard axioms, Mathlib as downloaded (prebuilt), the human reading of the statements, and the fact that no mathematician has read the proof through. A shorter text makes none of these stronger.
* **What "record" means here.** Smaller than the authors' `grh-compact` by 20.7 % in non-whitespace characters, of which 0.18 percentage points from this run; not a shorter proof, and not smaller than the authors' own "about 76,000 lines" by line count.

## 8. Reproducing

`compact-tools/` holds everything: `golf.py` (the trial-and-check engine), `campaign.py` (runs it over all files, resumable), `OleanDiff.lean`, `OleanStrict.lean`, `strict_check.py`, `metrics.py`, `checkpoint.sh`, `final_pipeline.sh` (rebuild, axioms, export, kernels). The final source tree is `grh-record-src/` next to `grh-compacter-src/`. Build it like the other copies: `lake exe cache get && lake build`, then `lake env lean scripts/PrintAxioms.lean`.
