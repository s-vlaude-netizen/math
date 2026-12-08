# grh-compacter: a mechanically shortened copy of `grh-compact`

Derived from `lsernau/grh-lean`, folder `grh-compact`, commit `72fead10` (Apache 2.0; see `LICENSE`, `NOTICE`, `ATTRIBUTION.md`).
Made on 2026-12-06 by `../compacter/strip_comments.py`: comments and blank lines removed, nothing else changed.

| edition | files | lines | non-blank lines | characters | non-whitespace characters | bytes (UTF-8) |
|---|---|---|---|---|---|---|
| `grh` (readable) | 803 | 477,124 | 432,527 | 28,605,259 | 22,273,475 | 30.1 M |
| `grh-compact` (upstream) | 794 | 112,827 | 95,030 | 7,036,056 | 5,676,486 | 7.42 M |
| **this copy** | 794 | **76,159** | 76,150 | **5,589,740** | **4,511,710** | 5.92 M |

(Characters are Unicode code points. An earlier version of this table gave the byte counts under the heading "characters"; Lean source uses many
multi-byte symbols, so bytes overstate the length by about 6 %.)

Page estimates (monospace code, 50 lines per page, or 3,000 characters per page): about 1,523 pages by lines, about 1,863 by characters
(upstream `grh-compact`: 2,257 / 2,345; readable `grh`: 9,542 / 9,535). The earlier figure of 1,970 pages by characters was computed from the byte count.

This shortens the *text*, not the proof: the same 794 files and the same declarations. The upstream README's figure "about 76,000 lines" for
`grh-compact` appears to count it the same way, so this is not a shorter proof than the authors' own. Deleting declarations
that the five theorems do not need was tried and gave only 0.15 % (109 small blocks, which were also needed during elaboration).

Checks on this copy (details in `../KERNEL_CHECK.md`): builds with Lean v4.35.0 and Mathlib `56a00585` without errors or `sorry`; axioms
`propext`, `Classical.choice`, `Quot.sound` only; `lake comparator` accepted it (statement comparison, axiom check, and the kernels nanoda 0.4.33,
nanoda 0.4.19, con-ron, con-leche, lean4lean and Lean's own replay: `Your solution is okay!`). A mutated statement was rejected (control).

Build: `lake exe cache get && lake build`, then `lake env lean scripts/PrintAxioms.lean`.

<!-- RECORD-P-BEGIN -->
A copy of this one that is shortened once more (notation edits only, 8,220 non-whitespace characters fewer, 0.18 %) is `../grh-record-src/`; account and checks: `../COMPACT_LOG.md`.
<!-- RECORD-P-END -->
