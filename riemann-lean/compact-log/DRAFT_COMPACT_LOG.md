# DRAFT (run in progress, numbers not final): how the proof text was shortened further, and what was checked

This file becomes `../COMPACT_LOG.md` when the run is finished and verified. Until then it is a working draft: do not quote its numbers.

## What was asked

Make the Lean proof of the Riemann hypothesis (the authors' `grh-compact`, commit `72fead10`, which I had already reduced to `grh-compacter` by deleting
comments and blank lines) shorter again, by legitimate means only, without losing correctness. Legitimate means: use existing Mathlib lemmas, pull repeated
sequences of steps out into reusable lemmas, delete what is not needed; not: write everything in one line, or other tricks that change the count but not
the text. The measure is the number of characters that are not whitespace (spaces, tabs, line breaks); build time is secondary.

## Sizes of the editions (computed here from the sources; characters are Unicode code points, not bytes)

| edition | files | lines | characters | non-whitespace characters |
|---|---|---|---|---|
| `grh` (readable) | 803 | 477,124 | 28,605,259 | 22,273,475 |
| `grh-compact` (authors) | 794 | 112,827 | 7,036,056 | 5,676,486 |
| `grh-compacter` (comments and blank lines removed) | 794 | 76,159 | 5,589,740 | 4,511,710 |

The earlier table in `grh-compacter-src/README.md` gave bytes (30.1 M, 7.42 M, 5.92 M) under the heading "characters", and so 1,970 pages by characters for the
compacter edition. The code points give 1,863 pages at 3,000 characters per page (1,523 pages at 50 lines per page). The statement "under 1,900 pages" is
true by characters (just), "under 1,000 pages" is not true under any ordinary page convention.
