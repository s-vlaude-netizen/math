# Working notes of the compacting run (2026-12-07), kept while the run is in progress

Measured, negative or small (all on `grh-compacter`, 794 files, 4,511,710 non-whitespace characters):

* Trial variants with Lean as oracle (delete a `simp` argument, delete a tactic line, replace a whole proof by `grind`, `simp`, `omega`, ...):
  about 500 variants on a pilot set, 0 accepted. The source was already golfed by that kind of search.
* Duplicate statements: grouping all theorems by their statement (alpha-equivalence): only 2 groups, project against project or against Mathlib.
* Library search: `exact?` (one Mathlib or core lemma applied to the theorem's own hypotheses) on 570 sampled theorems whose declaration has at least
  150 non-whitespace characters: 0 hits (compact-tools/LibScan.lean).
* Imports: 1,400 `import` lines (55,286 non-whitespace characters); an import that is already implied by another import of the same file: 0.
* Repeated header lines (`open`, `variable`, `attribute`, `set_option`): lines occurring three or more times add up to about 10,000 characters in total.
* `fun x ↦ ...` that could become `(· ...)`: a few hundred characters at most. `lemma` (6,194) is already used instead of `theorem` (14), `↦` instead of `=>`.
* Dead declarations: 0.15 % and they are needed at elaboration.
* Not done on purpose (they would only change the count, not the text's content): `λ` for `fun`, `=>` for `↦`, renaming identifiers to shorter ones, removing line breaks.

What did give something: shortening names by the namespaces that the file already opens (`Algebra.norm` to `norm` where `open Algebra`), one
`noncomputable section` instead of many `noncomputable def`, removing the closing `end` at the end of a file, merging consecutive `open` lines, and
adding an `open` for a namespace that a file qualifies many times. Every accepted edit is checked against the original build (module by module:
same constants, same statements and definitions; for the namespace edits even the same elaborated proof terms).
