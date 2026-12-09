# grh-record: `grh-compacter` shortened further (two rounds)

Derived from `../grh-compacter-src/`, which is `lsernau/grh-lean`, folder `grh-compact`, commit `72fead10` (Apache 2.0; see `LICENSE`, `NOTICE`, `ATTRIBUTION.md`) with
comments and blank lines removed. Changed on 2026-12-07/08 with the trial-and-check tools in `../compact-tools/`: 341 of the 794 files, notation only (shorter names where a
namespace is already open, one `noncomputable section` per file instead of `noncomputable` on each definition, two dropped `end`s, one merged `open`). A second round (2026-12-09, `../COMPACT_LOG_ROUND2.md`) merged seven proof bodies of the Astra edition and removed unused imports, `open` names,
simp arguments and superfluous `noncomputable` modifiers, 3,800 further characters in 86 files; the tree of the first round stays in the git history (tree `cf10bd741834`, commit `57f0565`).
The complete change is `../compact-log/golf.patch`; the account, with what did not work and what the method got wrong, is `../COMPACT_LOG.md`. **Read that file before
quoting any number from this one.**

<!-- RECORD-S-BEGIN -->
**Record status, dated: 2026-12-09 18:40 UTC** (when the public sources were last checked; the tree was made, rebuilt in full and kernel-checked earlier the same day: last edit 03:39:28 UTC, last kernel verdict 14:56:55 UTC). Two statements, each with its own measure, and both narrow. **(1) Lean tokens** (`../compact-tools/tokenscore.py`: a name, numeral, string or operator counts one; comments, whitespace and `;` do not count, so renaming, packing lines, line breaks for `;` and `fun`/`λ` swaps cannot move it): `grh-record-src/` has **1,452,238**, the lowest of the 10 trees I measured, but by a margin that I read as a tie (my own measure, computed with a regular-expression lexer): 220 fewer (0.015 %) than the nearest (Ahalikai, 1,452,458), 339 fewer (0.023 %) than the Astra edition and 909 fewer (0.063 %) than the authors' own compact edition (1,453,147). The first place of the public "Shortest Riemann Hypothesis Proof" challenge (1,459,937) and the open pull request that claims 36,970 lines (1,465,727) have more tokens than the authors' edition. **(2) Fewest non-whitespace characters among the editions that keep the authors' file structure and identifiers** (comments blanked): **4,499,128**, 12,020 fewer (0.27 %) than the authors' edition (4,511,148), 10,289 fewer (0.23 %) than Astra and 10,361 fewer (0.23 %) than the first place; pull request #3, dimatr, Ahalikai have fewer, by merging files, packing lines or renaming, which this project's rules exclude (`../COMPACT_LOG.md`, section 1). **Not claimed:** the challenge's own score (lines of at most 100 characters, comments free): this tree has 76,274, the first place 49,372 (merged 2026-11-30) and an open pull request, not yet verified by the challenge, 36,970; the tree of that pull request has 27.13 % fewer non-whitespace characters but 0.87 % more tokens than the authors' edition: its lead is spelling (9,704 renamed identifiers, 1,585 aliased Mathlib theorems, merged files, packed lines). This is not a shorter proof, and nothing was submitted anywhere. Table, sources, search method, limits and how to renew the claim: `../RECORD_STATUS.md`.
<!-- RECORD-S-END -->

| edition | files | lines | non-blank lines | characters | non-whitespace characters | pages (50 / 60 lines per page) |
|---|---|---|---|---|---|---|
| `grh` (readable) | 803 | 477,124 | 432,527 | 28,605,259 | 22,273,475 | 9,542 / 7,952 |
| `grh-compact` (upstream, with comments) | 794 | 112,827 | 95,030 | 7,036,056 | 5,676,486 | 2,257 / 1,880 |
| `grh-compacter` (comments and blank lines removed) | 794 | 76,159 | 76,150 | 5,589,740 | 4,511,710 | 1,523 / 1,269 |
| this copy, first round (2026-12-08) | 794 | 76,309 | 76,300 | 5,581,372 | 4,503,490 | 1,526 / 1,272 |
| **this copy** | 794 | **76,239** | 76,230 | **5,576,838** | **4,499,690** | **1,525 / 1,271** |

(Characters are Unicode code points; whitespace is whatever Python's `str.isspace()` accepts.) Against `grh-compacter` this is 12,020 non-whitespace characters fewer (0.27 %) and 80 lines more (`noncomputable section` lines added in the first round, minus lines that the second round removed with unused imports); against the upstream `grh-compact` it is 20.7 % fewer non-whitespace characters, almost all of that from deleting
the comments, which `grh-compacter` already did. It is the same proof: the same 794 files, the same declarations, the same five theorem statements (`src/Statements.lean`,
`src/Main.lean` and `Challenge.lean` are byte-identical to `grh-compacter`'s). It is not a shorter proof and not a new mathematical argument.

Checks (details, numbers and the kernel verdict: `../COMPACT_LOG_ROUND2.md`, `../compact-log/round2/final-verify/`, `../compact-log/round2/final_result.txt`): `lake build` with Lean v4.35.0 and Mathlib `56a00585`:
`Build completed successfully (9843 jobs)`, no errors, no `sorry`; `#print axioms` on the five theorems: `propext`, `Classical.choice`, `Quot.sound` only; the comparator-style
export of `Challenge` is byte-identical to the stored one, the export of `Main` is not the compacter's (sha256 `3f8d1532563c790c453dfc30017d5e0ae232a7ab9d1d6b58a5c55b3d594dcaa6`), so the independent kernels were run on it: the complete `lake comparator` run (statement comparison against `Challenge`, axiom check, then nanoda 0.4.33, nanoda 0.4.19, con-ron, con-leche, lean4lean and Lean's own kernel) ended with `Your solution is okay!` (`../KERNEL_CHECK.md` section 9, logs in `../compact-log/round2/final-verify/`). The build was interrupted once by a restart of the container and resumed by Lake.

`src/` tree hash (sha256 of the sorted list of `sha256sum` lines of the 794 files): `fb2a7bd8304c76915641eb525d2702eaa0c869c2c14c5ef574d93eb21b90e9e2`.

Build: `lake exe cache get && lake build`, then `lake env lean scripts/PrintAxioms.lean`.
