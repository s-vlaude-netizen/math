# Third round of shortening, 2026-12-09 and 2026-12-10

What was done to `grh-record-src/` after the second round (`COMPACT_LOG_ROUND2.md`), what it saved, what went wrong, and what the checking covers. Numbers are as in the earlier rounds: non-whitespace characters with comments blanked
and the token score (`compact-tools/tokenscore.py`), both over the files that `Main` reaches.

**Result.** 1,451,641 tokens (round 2: 1,452,238; 597 fewer, 0.04 %), 4,498,225 characters (round 2: 4,499,128; 903 fewer, 0.02 %), xz size 1,408,332 bytes (round 2: 1,408,344), and **119 more lines** by the challenge's scorer (76,393 against 76,274):
the `variable` and `section` lines that carry the hoisted binders cost more lines than the removed binders saved. The round is small because the mechanical ideas were used up (section 5 of `COMPACT_LOG_ROUND2.md` lists those that gave nothing), and its
checking cost far more than its gain. The tree is verified (section 4) and replaces that of round 2 in `grh-record-src/`; the old one stays in git (commit `7538525`).

## 1. Rules of this round

The rules of the earlier rounds (content ideas only: library lemmas, shared lemmas, notation edits, dropping unused things; no renaming, no merging of files, no line packing, no `fun`/`λ` swaps), and one more: an edit that can change how a declaration is
*elaborated* (binder annotations, scope) is checked statically (`compact-tools/scope_check.py`) before it is compiled.

## 2. What was done

* **Three proofs of the computerality edition** (`computerality/trailmark-grh-lean`, commit `8c828ed0`) staged on top of the round-2 tree: shorter proof bodies for three lemmas (alone: 68 fewer tokens).
* **Binder hoisting** (`compact-tools/hoist.py`, kind `hoist`): binders that every declaration of a stretch of a file repeats are written once in a `variable` line.
* **Shared prefixes** (`hoist.py --kind omit`): runs of identical `omit`/`include` prefixes are written once in a `section`.
* The three together, after the reverts of section 3: 597 fewer tokens. The complete change is `compact-log/round3/round3.patch` (88 files, 341 insertions, 221 deletions).

## 3. What went wrong

The build started five times (`compact-log/round3/final-verify/pipeline.log`): the first (2026-12-09 21:18) failed after 1 h 43 min in three modules that I had not edited, the third (00:13) failed after 25 min, two were cut by restarts of the container (00:09 and about
00:52 UTC), the fifth finished at 02:11 UTC. Three classes of edit changed the meaning of a declaration without being visible to the equivalence check of the earlier rounds:

* **D1** a `section ... end` placed around scope commands (a `local` attribute or an `open` ended with the section);
* **D2** a hoisted `variable` that rebound a name which a later binder used;
* **D3** a hoisted type-less `variable {D}` that changed the annotation of an `D` bound earlier (`{D}` against `(D)`).

The reason is in the checker: `OleanDiff.lean` compares the elaborated declarations with `Expr.eqv`, which ignores binder annotations, so `{x}` and `(x)` look equal. The build found the changes as errors in the *importing* modules, not in the edited file.
`compact-tools/scope_check.py` finds all three classes statically and was run over every stage; 22 files were returned to their round-2 text (17 in `ad03cb0`, 5 in `0d58ed9` of the working copy). `OleanStrict.lean`, which compares annotations, is the right
certificate for a hoisting stage and was not the stage's certificate in this round; it has to be for the next one.

## 4. Checking

`lake build` (exit 0 at 2026-12-10 02:11:22 UTC, 9,843 jobs), `#print axioms` on the five theorems (`propext`, `Classical.choice`, `Quot.sound` only), the export (`Challenge` byte-identical to the earlier ones, `Main` new: `4ea53551...`), then the kernels: nanoda 0.4.33 with
Lean's own kernel through `lake comparator` (statement comparison and axiom check), con-ron, con-leche and lean4lean in separate runs (02:17 to 04:46 UTC), and one `lake comparator` run with all six kernels that ended with `Your solution is okay!` at 09:58:15 UTC
(started 04:46, cut by a restart of the container, repeated from the start at 07:06:46). Details: `KERNEL_CHECK.md` section 10 and `compact-log/round3/final-verify/`.

## 5. What this round shows about the measures

The token score had a blind spot that this round's survey of the competing entries exposed (`RECORD_STATUS.md`, section 0): a respelling that merges tokens (one character for `by simp [ * ]`) lowers the count without shortening the proof. `compact-tools/expandmap.py` writes such a
tree out again from the entry's own map, and `compact-tools/xzscore.py` adds a measure that a respelling hardly moves (compressed size, white space normalised).
