# Independent kernel checks of the Lean proof of the Riemann hypothesis, and a compacter copy (2026-12-06)

Follow-up to `README.md`, whose "What this does not show" listed three open points: (1) no independent kernel replay,
(2) Mathlib was taken from the prebuilt cache and not replayed, (3) the authors' tool Comparator was not run. This file
records what was run on 2026-12-06 to close them, and an attempt to make the source smaller. Same container as before
(4 cores, 16 GB RAM, no GPU); Lean v4.35.0 (commit `eb6cafb7`), the authors' `grh-compact` edition (commit `72fead10`,
Mathlib `56a00585`). This folder holds scripts and small logs only; the 5 GB export files are not kept (their sha256 is).

**Status of this file: interim (written while the comparator run and the build of the compacter copy were still going); the sections
marked TBD are filled in by later commits.**

**So far:** three independent checkers (nanoda, con-ron, con-leche) accepted the complete dependency closure of the five theorems
(204,579 declarations, Mathlib and core parts included), a mutation test shows that all seven tools I ran reject a bogus
`theorem : False`, and the official `lake comparator` run got past its statement comparison and axiom check (TBD-COMPARATOR-RESULT).

## 1. What was exported and what the checkers saw

`lean4export` (v4.35.0, commit `5a9a355`) exported the five theorems of `Main` (`riemannHypothesis`, `riemannZeta_eq_zero_re`,
`LFunction_ne_zero_of_half_lt_re`, `LFunction_eq_zero_re`, `LFunction_eq_zero_re_of_isPrimitive`) together with everything they
depend on, in the NDJSON format 3.1.0 that the external checkers read: 5,173,283,067 bytes, 204,579 declarations, 95.6 million
expression nodes, sha256 `e4e38359ab72d85b9ac058c768ca98c20b0538c9c99e23998e8748fa64b8297a`.
`Closure.lean` (run inside the built project) computes the same dependency closure on the Lean side: 207,763 constants, of which
Mathlib 160,627, the project 37,569, Lean core 9,340 and other packages (Batteries, Aesop, ...) 227; the 3,184 constructors and
recursors are exported inside their inductive types, which gives the 204,579 declarations. **So the replay covers the Mathlib and
core declarations the proof uses, not only the project's own 794 modules** (the earlier `leanchecker` replay took Mathlib as given).
Axioms in the closure: `propext`, `Classical.choice`, `Quot.sound` (and nothing else).
The comparator run (section 3) produces its own export with the toolchain's bundled `leanexport`, a second exporter build.

## 2. The checkers

| Checker | What it is | Verdict on the 204,579-declaration export | Time, peak memory |
|---|---|---|---|
| nanoda v0.4.33 (`ammkrn/nanoda_lib`, commit `7aa17cf`, built here) | independent re-implementation of Lean's kernel in Rust, by another author | accepted: "Checked 209639 declarations with no typechecker errors" | 11 min wall (36 CPU-min, 4 threads), 7.5 GB |
| con-ron (bundled in the toolchain), `--verified` | Rust checker with the same design as con-leche | accepted 204,579 declarations | 4.5 min, 6.1 GB |
| con-leche (bundled), `--verified` | checker written in Lean whose main theorem `ConLeche.no_False_declaration` says that a file declaring a theorem of type `False` is never accepted in this mode | accepted 204,579 declarations | 10 min, 5.7 GB |
| TBD-COMPARATOR-ROWS | | | |

Notes on the table. nanoda's "1 pretty printer errors: Unable to print axioms" is not a typechecker error: its config option
`print_axioms` defaults to true and no pretty-printer destination is configured (`src/pretty_printer.rs`, also printed for the
valid 39-declaration test file below). con-leche and con-ron decline (exit code 2, not "accepted") a file that declares an axiom
outside `propext`, `Classical.choice`, `Quot.sound`; they accepted this one. The two C++-kernel based tools (`leanchecker`,
`leanchecker-paranoid`) and `lean4lean` are, by their own documentation, ports or replays of the same kernel design, so they are not
independent of Lean's kernel; nanoda, con-ron and con-leche are separate implementations. I did not audit any of these tools'
code or the formal claim of con-leche; what I can say is that they ran and accepted.

## 3. Sanity (mutation) test: the checkers are not rubber stamps

`kernel-check/sanity/`: a 39-declaration export of `Init` (`small_ok.ndjson`, made with the bundled `leanexport`), and two mutants:
`small_bad_thm.ndjson` adds `theorem bogus : False := True.intro`, `small_bad_axiom.ndjson` adds `axiom bogus : False`.
`sanity.sh` runs seven checkers on all three files and prints the real exit codes (`results/sanity_output.txt`; an earlier version
of the script printed a wrong exit code and was discarded):

* valid export: all seven accept (exit 0);
* ill-typed theorem: all seven reject (nanoda 0.4.33 and 0.4.19 by an internal assertion failure, exit 101; con-ron, con-leche,
  `leanchecker`, `leanchecker-paranoid`, `lean4lean`: exit 1 with a type mismatch against `False`);
* `axiom bogus : False` is a type-correct declaration: `leanchecker`, `leanchecker-paranoid` and `lean4lean` accept it (an axiom is
  legal for a kernel; whitelisting axioms is a separate check), nanoda refuses it (exit 1, "unpermitted axiom"), con-ron and
  con-leche decline it (exit 2).

TBD-COMPARATOR-SECTION

## 5. The compacter copy

TBD-COMPACTER-SECTION

## 6. What this closes, and what stays open

TBD-CLOSES-OPEN

## 7. Reproduce

TBD-REPRODUCE
