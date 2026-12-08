# grh-record: `grh-compacter` shortened once more

Derived from `../grh-compacter-src/`, which is `lsernau/grh-lean`, folder `grh-compact`, commit `72fead10` (Apache 2.0; see `LICENSE`, `NOTICE`, `ATTRIBUTION.md`) with
comments and blank lines removed. Changed on 2026-12-07/08 with the trial-and-check tools in `../compact-tools/`: 341 of the 794 files, notation only (shorter names where a
namespace is already open, one `noncomputable section` per file instead of `noncomputable` on each definition, two dropped `end`s, one merged `open`).
The complete change is `../compact-log/golf.patch`; the account, with what did not work and what the method got wrong, is `../COMPACT_LOG.md`. **Read that file before
quoting any number from this one.**

<!-- RECORD-S-BEGIN -->
**Record status, dated: 2026-12-08, 16:10 UTC** (when the public sources were last checked; the tree was made and fully kernel-checked earlier the same day: last edit 02:02 UTC, last kernel verdict 07:45 UTC). By this project's measure, non-whitespace characters of the Lean source with comments blanked, `grh-record-src/` has **4,502,928**, the fewest of the complete, machine-checked editions of the five theorems that I found and that keep the authors' file structure and identifiers: 0.18 % fewer than the authors' own compact edition (4,511,148), 0.14 % fewer than the next best (the Astra edition, 4,509,417) and 0.15 % fewer than the first place of the public "Shortest Riemann Hypothesis Proof" challenge (4,509,489). **That is a narrow record, and shorter entries exist by other measures.** By the challenge's own score (lines of at most 100 characters, comments free) this tree has 76,344, the first place 49,372 (merged 2026-11-30) and an open pull request, not yet verified by the challenge, 36,970; the tree of that pull request has 3,287,304 non-whitespace characters (27 % fewer), reached by renaming 9,704 identifiers, aliasing 1,585 Mathlib theorems, merging files and packing lines, which this project's rules exclude (`../COMPACT_LOG.md`, section 1). It is not a shorter proof, and nothing was submitted anywhere. Table, sources, search method, limits and how to renew the claim: `../RECORD_STATUS.md`.
<!-- RECORD-S-END -->

| edition | files | lines | non-blank lines | characters | non-whitespace characters | pages (50 / 60 lines per page) |
|---|---|---|---|---|---|---|
| `grh` (readable) | 803 | 477,124 | 432,527 | 28,605,259 | 22,273,475 | 9,542 / 7,952 |
| `grh-compact` (upstream, with comments) | 794 | 112,827 | 95,030 | 7,036,056 | 5,676,486 | 2,257 / 1,880 |
| `grh-compacter` (comments and blank lines removed) | 794 | 76,159 | 76,150 | 5,589,740 | 4,511,710 | 1,523 / 1,269 |
| **this copy** | 794 | **76,309** | 76,300 | **5,581,372** | **4,503,490** | **1,526 / 1,272** |

(Characters are Unicode code points; whitespace is whatever Python's `str.isspace()` accepts.) Against `grh-compacter` this is 8,220 non-whitespace characters fewer (0.18 %) and
150 lines more (the added `noncomputable section` lines); against the upstream `grh-compact` it is 20.7 % fewer non-whitespace characters, almost all of that from deleting
the comments, which `grh-compacter` already did. It is the same proof: the same 794 files, the same declarations, the same five theorem statements (`src/Statements.lean`,
`src/Main.lean` and `Challenge.lean` are byte-identical to `grh-compacter`'s). It is not a shorter proof and not a new mathematical argument.

Checks (details, numbers and the kernel verdict: `../COMPACT_LOG.md`, `../compact-log/final_result.txt`): `lake build` with Lean v4.35.0 and Mathlib `56a00585`:
`Build completed successfully (9843 jobs)`, no errors, no `sorry`; `#print axioms` on the five theorems: `propext`, `Classical.choice`, `Quot.sound` only; the comparator-style
export of `Challenge` is byte-identical to the stored one, the export of `Main` differs from `grh-compacter`'s only by 52 auxiliary constant names in 10 declarations
(`../compact-log/export_names_diff.txt`), so the independent kernels were run again on it: one complete `lake comparator` run (statement comparison against `Challenge`, axiom check, nanoda 0.4.33, nanoda 0.4.19, con-ron, con-leche, lean4lean and Lean's own kernel) ended with `Your solution is okay!` (`../KERNEL_CHECK.md` section 8, logs in `../compact-log/final-verify/`).

`src/` tree hash (sha256 of the sorted list of `sha256sum` lines of the 794 files): `dfe8434a0b512e65e7cc0c6e97c3f2f11b33362d59de83a958959a477a0d57a0`.

Build: `lake exe cache get && lake build`, then `lake env lean scripts/PrintAxioms.lean`.
