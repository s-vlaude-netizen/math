# grh-compacter: a mechanically shortened copy of `grh-compact`

Derived from `lsernau/grh-lean`, folder `grh-compact`, commit `72fead10` (Apache 2.0; see `LICENSE`, `NOTICE`, `ATTRIBUTION.md`).
Made on 2026-12-06 by `../compacter/strip_comments.py`: comments and blank lines removed, nothing else changed.

| edition | lines | non-blank lines | characters |
|---|---|---|---|
| `grh` (readable) | 477,124 | 432,527 | 30.1 M |
| `grh-compact` (upstream) | 112,827 | 95,030 | 7.42 M |
| **this copy** | **76,159** | 76,150 | 5.92 M |

Page estimates (monospace code, 50 lines per page, or about 3,000 characters per page): about 1,520 pages by lines, about 1,970 by characters
(upstream `grh-compact`: 2,260 / 2,470; readable `grh`: 9,540 / 10,000).

This shortens the *text*, not the proof: the same 794 files and the same declarations. The upstream README's figure "about 76,000 lines" for
`grh-compact` appears to count it the same way, so this is not a shorter proof than the authors' own. Deleting declarations
that the five theorems do not need was tried and gave only 0.15 % (109 small blocks, which were also needed during elaboration).

Checks on this copy (details in `../KERNEL_CHECK.md`): builds with Lean v4.35.0 and Mathlib `56a00585` without errors or `sorry`; axioms
`propext`, `Classical.choice`, `Quot.sound` only; `lake comparator` accepted it (statement comparison, axiom check, and the kernels nanoda 0.4.33,
nanoda 0.4.19, con-ron, con-leche, lean4lean and Lean's own replay: `Your solution is okay!`). A mutated statement was rejected (control).

Build: `lake exe cache get && lake build`, then `lake env lean scripts/PrintAxioms.lean`.
