# Independent kernel checks of the Lean proof of the Riemann hypothesis, and a compacter copy (2026-12-06)

Follow-up to `README.md`, whose "What this does not show" listed three open points: (1) no independent kernel replay,
(2) Mathlib was taken from the prebuilt cache and not replayed, (3) the authors' tool Comparator was not run. This file
records what was run on 2026-12-06 to close them, and what came of the request to make the source smaller. Same container as before
(4 cores, 16 GB RAM, no GPU); Lean v4.35.0 (commit `eb6cafb7`), the authors' `grh-compact` edition (commit `72fead10`,
Mathlib `56a00585`). This folder holds scripts and small logs only; the 5 GB export files are not kept (their sha256 is).

**The independent second-kernel check was done in this session (2026-12-06).** Three separate implementations of Lean's kernel
(nanoda, con-ron, con-leche, none of them the C++ kernel that compiled the proof) accepted the whole dependency closure of the five
theorems, Mathlib and Lean core included. The details, and what that still does not prove, follow.

## Summary

| Question from `README.md` | Answer after 2026-12-06 |
|---|---|
| Would a bug in Lean's C++ kernel have gone unnoticed? | Three independent kernels (nanoda v0.4.33 built from source, con-ron, con-leche) accepted all 204,579 declaration records (209,639 constants) of the closure of the five theorems. The C++ kernel in "paranoid" replay mode accepted the second exporter's file too. A seven-checker mutation test shows that they do reject a bogus `False` theorem. Section 2, 3. |
| Mathlib was not replayed. | The closure that was replayed contains the 160,627 Mathlib and 9,340 Lean core declarations that the proof actually uses, not just the project's own 37,569. Mathlib declarations outside the closure play no part in the theorems. Section 1. |
| Comparator was not run. | The Lean 4.35 judge `lake comparator` ran on the unchanged `grh-compact`: statement comparison and axiom check passed (it only starts the kernels after they pass); its paranoid C++ replay accepted. I stopped that run by accident (my 2-hour limit on the background task) while lean4lean was running, so there is no single "okay" line from it. Instead the same statement comparison and axiom check were run standalone on its two exports and passed. A second run from export files, on the compacter copy, passed the statement comparison and axiom check again, and every kernel of the list accepted its export: nanoda 0.4.33, nanoda_bin 0.4.19, con-ron, con-leche, lean4lean and, last, Lean's own replay; the run ended with `Your solution is okay!` (exit code 0 of `lake comparator`, 12:27 UTC). Section 4. |
| Compacter source | Comments and blank lines removed: 112,827 to 76,159 lines (-32.5 %), 7.42 to 5.92 MB (-20.3 %). It builds without errors, has the same axioms, and its export differs from the original's only in 99 of 94.9 million lines (17 auxiliary constant names and 82 bound-variable names; all of them reappear when just the module doc comment of eight modules is deleted); the full `lake comparator` chain accepts it. Removing dead declarations does not work (0.15 % of the source, and needed at elaboration). Section 5. |
| Record tree (2026-12-08) | `grh-compacter` with 8,220 non-whitespace characters fewer (`COMPACT_LOG.md`): the same chain run again on its own export, section 8. |

Which checker saw which export (the two exports are identical except for 99 of 94.9 million lines, see section 5):

| Checker | original `grh-compact` (`lean4export` file, and the comparator's `leanexport` file where noted) | compacter `grh-compacter` (comparator's `leanexport` file) |
|---|---|---|
| statement comparison and axiom check (`compareAt`, `checkAxioms`) | passed: `lake comparator`, first run (its own export), and standalone | passed: `lake comparator` |
| nanoda 0.4.33 (built here) | accepted | accepted |
| nanoda_bin 0.4.19 (bundled) | not run | accepted |
| con-ron | accepted | accepted |
| con-leche | accepted | accepted |
| lean4lean | cut off after 933 s by my own time limit | accepted |
| `leanchecker --from-export` (Lean's own kernel) | not run (the 2026-11-27 module-by-module replay of all 794 modules is a different mode) | accepted |
| `leanchecker-paranoid` (C++ kernel, stricter replay) | accepted (comparator's export) | not run |

What a kernel check cannot do is in section 6.

## 1. What was exported and what the checkers saw

`lean4export` (v4.35.0, commit `5a9a355`) exported the five theorems of `Main` (`riemannHypothesis`, `riemannZeta_eq_zero_re`,
`LFunction_ne_zero_of_half_lt_re`, `LFunction_eq_zero_re`, `LFunction_eq_zero_re_of_isPrimitive`) together with everything they
depend on, in the NDJSON format 3.1.0 that the external checkers read: 5,173,283,067 bytes, sha256
`e4e38359ab72d85b9ac058c768ca98c20b0538c9c99e23998e8748fa64b8297a`, about 95.6 million expression nodes and 204,579 declaration records
(165,588 theorems, 36,486 definitions, 79 opaque, 3 axioms, 4 quotient constants, 2,419 inductive blocks) that declare 209,639
constants once constructors and recursors are counted separately (nanoda's "Checked 209639 declarations").
`Closure.lean`, run inside the built project, computes the dependency closure on the Lean side as well (following the types and
values of constants, constructors of inductive types, `all` of mutual blocks): 207,763 constants, of which Mathlib 160,627, the
project 37,569, Lean core 9,340 and other packages (Batteries, Aesop, ...) 227. It has 1,876 fewer constants than the export
because the exporter writes *all* recursors of an inductive block it includes, my traversal only those that a term mentions
(checked by joining the two name lists: the 1,876 extra constants are all `X.rec`, no constant of the closure is missing from the export,
and the kinds agree on all common names).
**So the replay covers the Mathlib and core declarations the proof uses, not only the project's own 794 modules** (the earlier
`leanchecker` replay took Mathlib as given). Axioms in the closure: `propext`, `Classical.choice`, `Quot.sound`, nothing else.

Exporter cross-check: the comparator run (section 4) produces its own export with the toolchain's bundled `leanexport` (a second
exporter build). A streaming scan of both files (`scripts/export_names.py`, `results/export_names_*.log`) shows the same 209,639
declared constants with the same kinds in both; the comparator's file has four more (`Nat.lor`, `Nat.xor`, `String.mk`,
`String.mk._proof_1`), which are kernel primitives the comparator always exports and which no theorem reaches.

## 2. The checkers

| Checker | What it is | Verdict | Time, peak memory |
|---|---|---|---|
| nanoda v0.4.33 (`ammkrn/nanoda_lib`, commit `7aa17cf`, built here), on the `lean4export` file | independent re-implementation of Lean's kernel in Rust, by another author | accepted: "Checked 209639 declarations with no typechecker errors" | 11 min wall (36 CPU-min, 4 threads), 7.5 GB |
| con-ron (bundled in the toolchain), `--verified`, same file | Rust checker with the same design as con-leche | accepted 204,579 declarations | 4.5 min, 6.1 GB |
| con-leche (bundled), `--verified`, same file | checker written in Lean; its main theorem `ConLeche.no_False_declaration` says that a file declaring a theorem of type `False` is never accepted in this mode | accepted 204,579 declarations | 10 min, 5.7 GB |
| `leanchecker-paranoid` (bundled; Lean's C++ kernel, replay of the export), on the comparator's own `leanexport` file | same kernel code as the compiler, so not independent | accepted ("Lean paranoid kernel accepts the solution") | 85 min, 8.5 GB (partly overlapping with a Mathlib build) |
| nanoda 0.4.33, via `lake comparator` on the compacter's export (below) | as above | accepted | statement stage and this kernel together under 15 min (not timed separately), memory not recorded |
| nanoda_bin 0.4.19 (bundled), same | the toolchain's own, older nanoda | accepted | 13.8 min, 8.1 GB |
| con-ron, same | | accepted 204,583 declarations (`--verified`) | 5.7 min, 5.9 GB |
| con-leche, same | | accepted 204,583 declarations (`--verified`) | 9.8 min, 5.6 GB |
| lean4lean (bundled; a port of the C++ kernel to Lean), same | not independent of the kernel's design | accepted: "checked 204580 declarations" | 69 min (4,140 s), 7.1 GB |
| `leanchecker --from-export` (Lean's own kernel, run last by the comparator), same | same code as the compiler | accepted (`Lean default kernel accepts the solution`) | 67 min (4,028 s), 7.2 GB |

Notes on the table. nanoda's "1 pretty printer errors: Unable to print axioms" is not a typechecker error: its config option
`print_axioms` defaults to true and no pretty-printer destination is configured (`src/pretty_printer.rs`, also printed for the
valid 39-declaration test file below). con-leche and con-ron decline (exit code 2, not "accepted") a file that declares an axiom
outside `propext`, `Classical.choice`, `Quot.sound`; they accepted this one. The C++-kernel based tools (`leanchecker`,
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

## 4. The official `lake comparator --paranoid` run, and the statement check

Lean 4.35.0 ships the judge that the authors' README refers to as Comparator, as `lake comparator` (source:
`src/lean/lake/Lake/CLI/Check.lean` and `Lake/Check/{Compare,Axioms}.lean` in the toolchain, which I read before using it).
What it does, in this order:

1. It builds `Challenge` and `Main` inside a `bwrap` sandbox (home directories hidden, no network, only `.lake` writable) and exports
   both with the toolchain's own exporter `leanexport` (a second exporter build, not the `lean4export` I used for section 1).
   `Challenge.lean` states the five theorems with `sorry`; it imports only `src/Statements.lean`, which imports only Mathlib.
2. `compareAt`: for each of the five theorems, challenge and solution must both be theorems (or axioms) with equal `ConstantVal`
   (name, universe parameters, type); then it walks the dependency closure of the *statements*, and every constant reached
   (definitions, instances, inductive types, ... down to Lean core) must be identical, value included, in challenge and
   solution. The 26 kernel primitives and built-ins (`Nat.add`, ..., `outParam`) and `Quot*` are compared too.
3. `checkAxioms`: walks the full dependency closure of the five solution theorems in the export and fails on any axiom other than
   `propext`, `Classical.choice`, `Quot.sound`. This is a check on the export, not on Lean's `#print axioms`.
4. Every checker named in the config and (with `--paranoid`) every checker bundled with the toolchain runs, one after the other,
   on the solution export: `leanchecker-paranoid`, `lean4lean`, `nanoda_bin`, `con-leche`, `con-ron`; Lean's own kernel
   (`leanchecker --from-export`) always runs last. All of them must accept, and a failing one does not stop the others.

### First run, on the unchanged `grh-compact` (05:00-06:55 UTC)

`scripts/run_comparator.sh` with `comparator_paranoid.json` (the authors' `comparator.json` without `enable_nanoda`, because
`--paranoid` already adds nanoda). Excerpt of the output: `results/comparator_orig_excerpt.log`; timeline of the checker processes:
`results/comparator_stages.txt`.

* The sandboxed `lake build` found everything up to date (Challenge 9,049 jobs, Main 9,841 jobs, nothing rebuilt).
* Its two exports: solution 5,172,274,528 bytes (sha256 `ab7b4223b9bd748a1aa68bdb63afb6d6264121fc834aadba7ba3d3796c32115b`),
  challenge 354,827,875 bytes (`20eb99a04b40f6afe1b44931e7ee82b15208542517dc588ace9634acffc41694`).
* Statement comparison and axiom check: **passed**, because the program starts the kernels only after both (`verifyMatch` is
  `verifyCompare; runKernels` in `Check.lean`), and it printed "Running Lean paranoid kernel on solution".
* **"Lean paranoid kernel accepts the solution"** (05:14:46 to 06:39:46, 85 min, peak 8.5 GB).
* lean4lean started at 06:39:49 (7.1 GB after 15 min) and was **killed at 06:55:22** together with the whole process tree: the
  background task in which I had started the comparator has a 2-hour limit, the chain of six kernels needs several hours, and I had not
  accounted for that. So this run ended without a final verdict line, and lean4lean, nanoda_bin, con-leche, con-ron and the plain
  `leanchecker` did not run inside it. (The exports survived: I had hard-linked them out of the comparator's temporary directory.)

### Standalone statement check on those two exports

`scripts/VerifyCompare.lean` (run by `scripts/run_verify_compare.sh`) parses the two export files with the toolchain's own
`LeanExport.parseStream` and calls the two library functions `Lake.Check.compareAt` and `Lake.Check.checkAxioms` that
`lake comparator` calls, with the same arguments (five theorem names, three legal axioms, the 26 primitives). Result
(`results/verify_compare_original.log`, interpreted by `lean --run`, 44 min, 7.5 GB):

    challenge export parsed: 54235 constants
    solution export parsed:  209643 constants
      riemannHypothesis: challenge is a theorem, solution is a theorem, statements (ConstantVal) equal: true
      (the same line for the other four theorems)
    compareAt: OK (same theorem statements; every constant in their dependency closure identical in challenge and solution)
    checkAxioms: OK (only propext, Quot.sound, Classical.choice are reachable from the five theorems)
    VERIFY-COMPARE: PASSED

Negative controls (`scripts/run_controls.sh`, native `lake comparator` from export files, no kernel starts when the comparison fails):

* offering the `sorry` version of the statements (the challenge export) as the solution is rejected after 28 s: `error: Illegal axiom detected: 'sorryAx'`
  (exit code 1, `results/comparator_control_challenge_as_solution.log`);
* a challenge export in which one numeral is changed (line 1332 of the file, `natVal "2"` replaced by `"3"`; the 2 of the critical line 1/2 in the definition
  `PrimitiveDirichletLZerosOnLine`) against the unchanged challenge file as the solution is rejected after 27 s: `error: Const does not match between
  challenge and target 'PrimitiveDirichletLZerosOnLine'` (exit code 1, `results/comparator_control_mutated_statement_vs_challenge.log`);
* the same mutated challenge export against the real solution export (5,172,274,528 bytes, the original's) is rejected after 4 min 4 s, parsing of both files included, with the same error
  (exit code 1, `results/comparator_control_mutated_statement_vs_real_solution.log`).

### Second run, from export files, on the compacter's own export (09:26 UTC onwards)

After the compacter copy was built (section 5), `scripts/run_integrated.sh` ran `lake comparator --config comparator_full.json --challenge-from-export C --solution-from-export S`
with C = the comparator's `Challenge` export of the original (byte-identical to the compacter's) and S = the comparator-style export of the **compacter's** `Main`
(`compacter/comparator_solution_export.ndjson`, 5,172,274,527 bytes, 204,583 declaration records). The config lists the kernels in an order of my choosing
(the comparator runs `external_kernels` in name order, then its bundled ones, then Lean's own kernel last), independent implementations first:

    statement comparison and axiom check                                   passed (kernels start only after it)
    1-nanoda-0.4.33-built-here (nanoda_lib commit 7aa17cf)                kernel accepts the solution
    2-nanoda_bin-0.4.19-bundled                                            kernel accepts the solution   (826 s, 8.1 GB)
    3-con-ron                                                              accepted 204583 declarations (--verified)   (344 s, 5.9 GB)
    4-con-leche                                                            accepted 204583 declarations (--verified)   (585 s, 5.6 GB)
    5-lean4lean                                                            checked 204580 declarations; kernel accepts the solution   (4,140 s, 7.1 GB)
    Lean's own kernel (leanchecker --from-export, always last)             accepted (`Lean default kernel accepts the solution`)   (4,028 s, 7.2 GB)
    final line of `lake comparator`                                        `Your solution is okay!` (exit code 0 of `lake comparator`, 12:27 UTC)

(`results/comparator_integrated_compacter.log`, stage timings in `results/comparator_stages.txt`.) I left `leanchecker-paranoid` out of this run because it had already
accepted the original's export (first run) and takes 85 minutes; the paranoid replay was not repeated on the compacter's export. lean4lean's count
(204,580) differs from the other checkers' (204,583) by three records; I did not investigate how it counts.

## 5. The compacter copy

### Dead-code removal: tried, and it does not work at source level

The dependency closure of the five theorems (section 1) says which declarations of the 794 project modules are not used by the
proof: 51,804 constants live in project modules, 37,569 are in the closure. Almost all of the rest are auto-generated companions
of live declarations (equation lemmas, `_proof_N`, `match_N`, ...), so on the *source* level only 139 declaration blocks
(166 of 112,827 lines, 0.15 %) are completely dead (`results/closure_analysis.txt`). Every one of the 794 modules has at least one
constant in the closure and is imported from `Main` (checked on the `import` lines: 1,400 of them in all), so no file can go either.
I deleted the 109 dead blocks that are short top-level declarations (136 lines, `compacter/removable_blocks.tsv`): the build of the
resulting copy **failed** in 4 of the first 21 modules it reached (`results/build_compacter_attempt1_with_dead_removal.log`:
`Lib.Cohomology.Etale.Defs`, `Lib.ClassField.Places.GaloisDefs`, `Lib.Adelic.Adeles.CoprimeValuation`,
`Lib.General.Groups.ValuationPair`: unknown identifiers, missing coercions, failed `rfl`).
Reason, from the classification in `results/removal_classes.txt`: of the 109 blocks, 77 are `lemma ... := rfl` (64 of them with `@[simp]`/
`@[norm_cast]`), 29 are `instance` declarations (coercions such as `CoeFun`), 2 are other attributed lemmas, 1 is a `deriving`.
None of them occurs in the final kernel term, because the elaborator unfolds coercions and `simp`/`dsimp` apply `rfl`-lemmas
definitionally, but the *source* needs them to elaborate. "Dead for the kernel" is not "removable from the source". The gain would
have been 0.12 % of the lines, so I dropped this and kept only the comment stripping:

### What the compacter copy is

`grh-compacter` (not in this repository, see "Reproduce"): every `.lean` file of `grh-compact/src` with comments and blank lines removed by
`compacter/strip_comments.py` (a lexer-aware tool: line comments, nested block comments, doc comments `/-- -/` and module docs
`/-! -/` go; string and character literals, `«...»` identifiers and code indentation stay; a comment inside a line is replaced
by one space; trailing whitespace goes), except `Statements.lean` and `Main.lean`, which are kept verbatim so that the
statements can be read exactly as the authors wrote them. All other files (`lakefile.toml`, `lake-manifest.json`, `Challenge.lean`,
`comparator.json`, `LICENSE`, `NOTICE`, `scripts/`) are unchanged.

| | `grh-compact` | `grh-compacter` |
|---|---|---|
| `.lean` files | 794 | 794 |
| lines | 112,827 | 76,159 (-32.5 %) |
| bytes | 7,420,187 | 5,917,226 (-20.3 %) |

The authors' README counts "about 76,000 lines of code; 95,000 non-blank lines with comments; 113,000 lines in all" (113,000 is the
112,827 above). The stripped copy has 76,159 lines, so it is the authors' "lines of code" figure made literal: the compact edition
was already compact in the sense that its length is dominated by comments (33 % of the lines). Anything shorter would need
hand-made proof golf, which I did not attempt (the 72 "unused tactic" and 33 "unused simp argument" linter warnings of the
original build would shorten the source by a few hundred characters, not lines).

### Is it the same proof?

Checks on the compacter copy (`grh-compacter`), 2026-12-06, same toolchain and Mathlib revision as the original:

* **It builds.** `lake build` of the 794 stripped modules: "Build completed successfully (9843 jobs)", 0 errors, no `sorry`. A full replay of the
  finished build prints 290 warning lines (264 deprecations), exactly the number that the comparator's replay of the original prints (the build ran
  in four segments: a first try with a 3 GB memory limit that made no progress, one that the 2-hour task limit killed at 9,786 of 9,843 jobs, and two short continuations,
  so its raw log is not a clean count).
  `lake build Challenge` gives the five `sorry` warnings. `Statements.lean` and `Main.lean` are byte-identical to the originals.
* **Same axioms.** `#print axioms` of the five theorems: `[propext, Classical.choice, Quot.sound]` for all five, as in the original.
* **Same export, up to names.** The exports of `Challenge` with the comparator's exporter are byte-identical (sha256 `20eb99a0...1694`). The
  export of `Main` (`leanexport`, same target list) is not: 5,172,274,527 bytes against 5,172,274,528, sha256 `6edf436e...749b` against
  `ab7b4223...115b`; the `lean4export` file differs as well (`2470d27b...c1b0` against `e4e38359...297a`). I compared the two `leanexport` files line by line
  (`scripts/linediff.py`, `scripts/classify.py`, `results/export_diff_classes.txt`): both have 94,888,225 lines, and **99 lines differ and nothing else**:
  17 are names of auxiliary private constants of the form `_private.<module>.0._auto_N`, whose index is one lower in the compacter
  (5 modules: `Lib.ClassField.GaloisCohomology.ContinuousCocycles`, `Lib.General.Groups.ValuationPair`, `New.Data.Magnitudes`,
  `Lib.DiscreteSeries.Haar.CompactDualMeasure`, `Lib.DiscreteSeries.CuspKernel.BumpConvolution`), and 82 are `lam`/`forallE` records that are identical except
  that the *bound-variable name* is `fwd` in one file and `fwd_1` in the other (74 and 8 in the two directions). Names of bound variables and a
  consistent renumbering of auxiliary constants are not part of what the kernel judges, but I did not want to rest on that argument, so the kernels were run on the
  compacter's own export (next point).
* **Where the 99 lines come from, tested.** `scripts/finddecl.py` attributes the 82 binder lines to four declarations in three modules
  (`results/export_diff_declarations.txt`); with the five modules of the `_auto_N` records that makes eight modules. I compiled each of the eight again (with the options
  of `lakefile.toml`) in three versions: the original file, the original with **only its module doc comment `/-! ... -/` deleted**, and the compacter's file
  (`scripts/comment_bisect/`, `results/comment_bisect.txt`). In all eight, the version with only the module doc deleted gives exactly the numbers or names of the compacter's
  file, and the original gives the exported ones: every `_auto_N` index of the module is lower by exactly one without the module doc (for example `8, 11, 17, 20, 25, 28` becomes
  `7, 10, 16, 19, 24, 27` in `BumpConvolution`); `fwd_1` becomes `fwd` in `Data.le_jetExponent` (4 occurrences, and 58 in its proof term `Data.le_jetExponent._proof_1_42`) and in `Data.exists_isFrobPacking` (12), and `fwd` becomes `fwd_1`
  in `CMLattice.naiveHeight_spec` (8). In `BumpConvolution`, deleting all doc comments `/-- ... -/`, or all blank lines, changes nothing. So a module doc is not inert for the
  elaborator, and these 99 lines are exactly its effect on auxiliary and binder names; I did not trace the mechanism in Lean's source, and I do not claim to know why
  the effect on `fwd` goes in both directions.
* **The kernels accept the compacter's own export.** In one `lake comparator` run (section 4, second run), with the compacter's `leanexport` file as the solution, the statement
  comparison and axiom check passed and then nanoda 0.4.33, nanoda 0.4.19, con-ron, con-leche, lean4lean and Lean's own replay all accepted; the run ended with `Your solution is okay!` (exit code 0 of `lake comparator`, 12:27 UTC).


## 6. What this closes, and what stays open

**Closed, as far as such checks can close it:**

1. *"Only Lean's own kernel has looked at the proof."* Not any more. nanoda (Rust, another author), con-ron (Rust) and con-leche
   (Lean) are separate code bases from the C++ kernel that compiled the proof, and each accepted all 204,579 declarations of the
   closure. A bug in the C++ kernel that lets a false statement through would have to be mirrored by all three of them. (The
   same acceptance by a checker that cannot reject anything would prove nothing, hence the mutation test of section 3.)
2. *"Mathlib was taken from the cache."* The 160,627 Mathlib declarations and 9,340 Lean core declarations that the five theorems
   depend on were part of what the three checkers re-checked from the exported terms, not taken on trust.
3. *"Comparator was not run."* Its statement comparison and axiom check passed on the unchanged `grh-compact` (first run, and
   again standalone with the toolchain's own library functions on the two exports), so the five theorem statements in `Main`
   are the ones in `Challenge.lean`, the constants they mention are identical, and only `propext`, `Classical.choice` and
   `Quot.sound` occur. The same holds for the compacter copy, from its own export, and there the whole chain of the comparator's kernels ran through (section 4, second run).

**Not closed:**

* *Shared foundations.* All checkers implement the same type theory and read the same file format; a flaw in the theory
  itself, or in how the format is read by all of them alike, would not show. The two exporters I used (`lean4export` and the toolchain's
  `leanexport`) agree on the set of exported constants (section 1), but both come from the Lean team; nanoda is the only checker
  that does not come from the toolchain's own distribution (I built it from its public source, commit `7aa17cf`, and did not
  read its code).
* *What the statements mean.* A kernel and Comparator establish that the theorems with these exact types are proved. That
  `RiemannHypothesis` and the four GRH statements say what their names say is a human reading (README.md and
  `STATEMENTS_AUDIT.md`), and the check here is that `Statements.lean`, which I read, is what `Challenge.lean` states.
* *No one has read the proof* (the authors' README says so), and nothing here judges the mathematics.
* *The checkers themselves.* I did not audit nanoda, con-ron, con-leche, lean4lean, `leanexport`, or the soundness claim
  `ConLeche.no_False_declaration` (read as a theorem name, not as a proof I checked). I only know that they accept this file and reject the
  mutants of section 3.
* *This container.* One machine, one run of each tool, no second hardware.
* *Unequal coverage of the two copies.* The whole chain (six checkers after the statement check) ran through on the compacter copy only. On the original `grh-compact`,
  lean4lean was cut off, and nanoda 0.4.19 and the plain `leanchecker --from-export` were not run (the table in the summary shows who saw which export). As the
  two exports differ in 99 name lines only, I count this as a small gap, but it is a gap.

## 7. Reproduce

The scripts carry the paths of this container (`/home/user/lsernau/...`, the memory guard `guard.sh` of an earlier version that took
`MAXMB TIMEOUT cmd...`; the one in `kernel-check/scripts/guard.sh` takes `PID MAXMB TIMEOUT`); adapt them. All third-party code ran in a clean
environment (`scripts/run.sh` of `README.md`), and the downloaded sources were built, not trusted.

```bash
# 0. Tools for Lean v4.35.0. The toolchain already bundles leanexport, leanchecker(-paranoid), lean4lean, nanoda_bin (0.4.19), con-leche, con-ron
#    and `lake comparator` (which needs `bwrap`: apt-get install bubblewrap). Built from source here: lean4export at tag v4.35.0 (5a9a355) with
#    `lake build`, nanoda_lib at 7aa17cf (v0.4.33) with `cargo build --release`.
# 1. Export of the five theorems with everything they depend on (5.2 GB, about 6 min), then the three independent checkers
cd grh-compact && lake env lean4export Main -- riemannHypothesis riemannZeta_eq_zero_re LFunction_ne_zero_of_half_lt_re \
    LFunction_eq_zero_re LFunction_eq_zero_re_of_isPrimitive > export_main.ndjson      # scripts/export_main.sh; sha256 in results/
nanoda_bin scripts/nanoda_config.json            # scripts/run_nanoda.sh: needs 7.5 GB, 11 min on 4 threads
con-ron  --verified --jobs=4 export_main.ndjson  # scripts/run_bundled.sh con-ron ...: 6 GB, 4.5 min
con-leche --verified --jobs=4 export_main.ndjson # scripts/run_bundled.sh con-leche ...: 5.7 GB, 10 min
# 2. Dependency closure and its comparison with the export (Closure.lean, analyze_closure.py, export_names.py), mutation test of seven checkers
lake env lean scripts/Closure.lean ; bash sanity/sanity.sh
# 3. The toolchain's Comparator. One command does everything but needs more than the 2-hour limit of a background task and 8.5 GB per kernel:
lake comparator --config comparator.json --paranoid          # scripts/run_comparator.sh (first run; ends in "Your solution is okay!" if all accept)
#    or from two export files, no project needed (the exports come from `leanexport Challenge -- <targets>` / `leanexport Main -- <targets>`,
#    targets as printed by the first run, see results/comparator_orig_excerpt.log):
lake comparator --config scripts/comparator_full.json --challenge-from-export C.ndjson --solution-from-export S.ndjson   # scripts/run_integrated.sh
#    negative controls: scripts/run_controls.sh sorry | mutated      standalone statement check: scripts/run_verify_compare.sh C.ndjson S.ndjson
# 4. The compacter copy
python3 -I compacter/make_compacter.py grh-compact grh-compacter /dev/null    # strip_comments.py is imported from the same directory
cd grh-compacter && ln -s <packages of grh-compact> .lake/packages               # or `lake exe cache get` as for grh-compact
BUILD_MEM_GB=10 scripts/build_compacter.sh                                        # `lake build` in a 10 GB cgroup: 2 h 14 min here (06:56-09:10 UTC, interrupted once by the task limit)
scripts/export_compacter.sh ; scripts/export_compacter_leanexport.sh              # stream both exports through sha256sum and compare
#    why the two exports differ in 99 lines: scripts/finddecl.py (which declarations), scripts/comment_bisect/ (module doc deleted alone reproduces them)
#    the eight-module experiment: mkvariants_module.py, run_variants.sh, summarize_bisect.py; output in results/comment_bisect.txt
```

Practical notes from this work, for whoever repeats it on a 16 GB machine: (1) run one big checker at a time, and never next to a Mathlib build:
the page cache of the memory-mapped `.olean` files gets evicted and both processes crawl (a build in a 3 GiB cgroup made no progress at all in
10 minutes); (2) a background task in this harness is killed after 2 hours together with everything below it; (3) never `SIGSTOP` the wrapper of a
build (the stopped, orphaned process group got `SIGHUP` and the task died); (4) the exports are large, so stream them through `sha256sum`
instead of storing them when only the hash is needed; (5) the standalone `lean --run` program for the statement comparison took 44 min (7.5 GB), while the native `lake comparator` reached its verdict on the real 5 GB file in 4 min 4 s
in the failing control of section 4, and the passing comparison inside the second run was over in less than 15 min (its second kernel started at 09:42:00, the run at 09:26:44; I did not time that stage separately).

<!-- RECORD-K-BEGIN -->
## 8. The further compacted tree (2026-12-08)

`grh-record-src/` (see `COMPACT_LOG.md`) is `grh-compacter` with 8,220 non-whitespace characters fewer. Editing a file shifts the macro-scope counters of its elaboration, so the
export of `Main` is not byte-identical to the compacter's and the kernels had to be run again. This section records those runs; the log lines are in `compact-log/final_result.txt`, the
driver is `compact-tools/final_pipeline.sh`.

Exports (comparator style, `leanexport`, `kernel-check/scripts/export_record.sh`). `Challenge`: 354,827,875 bytes, sha256 `20eb99a04b40f6afe1b44931e7ee82b15208542517dc588ace9634acffc41694`,
**identical** to the stored one. `Main`: 5,172,303,047 bytes, 94,888,739 lines, sha256 `fb0458d66e3a076854eb6d21bf11f0180e4ffd521c3bf5757dcda1c1ebf7c741`; the compacter's is 5,172,274,527 bytes,
94,888,225 lines, `6edf436ec099902b16121dd7cd193fc0a3c871e311d479ee053f5ac47596749b`. Both declare the same constants except for 52 auxiliary ones (29 only in the compacter's file, 23 only in the
new one: `_simp_N_M`, `_proof_N_M`, `match_N_M` of 10 declarations; `compact-log/export_names_diff.txt`); definitions, inductives, opaques, quotients and axioms agree in number, the new file has 6 fewer
theorem records. From the first place where they differ the two files are shifted against each other, so a line diff is of no use (the earlier 99-line comparison of section 5 worked because
those two files had the same number of lines).

| run | what ran | result |
|---|---|---|
| `lake comparator` (1) | statement comparison and axiom check (about 3 min), nanoda 0.4.33 built here (about 9 min, peak about 6.2 GB), Lean's own `leanchecker --from-export` (about 43 min, peak about 6.9 GB) | `Your solution is okay!` (03:54 to 04:49 UTC) |
| con-ron `--verified`, on the export file | | accepted 204,577 declarations (185 s, peak 6.0 GB) |
| con-leche `--verified`, on the export file | | accepted 204,577 declarations (384 s, peak 5.7 GB) |
| lean4lean `--import`, on the export file | | checked 204,574 declarations, exit 0 (2,574 s, peak 7.1 GB; lean4lean counts three records fewer than the other checkers, as it did on the compacter's export) |
| `lake comparator` (full) | all five external kernels (nanoda 0.4.33, nanoda_bin 0.4.19, con-ron, con-leche, lean4lean) and Lean's own kernel, in one run | `Your solution is okay!` (05:41 to 07:45 UTC) |

The kernels were run singly because the container restarted three times in 24 hours, which a three-hour run does not survive. `lake comparator` always runs Lean's own kernel after the external
ones (about 43 minutes each time), so the other kernels were started directly on the export file; the statement comparison and the axiom check happen once, in the first run, and in the full run at the end.
The 204,577 declarations are 6 fewer than for the compacter (204,583), the same 6 auxiliary theorem records as in the name comparison above.
## 9. The tree of the second round (2026-12-09)

`grh-record-src/` after `COMPACT_LOG_ROUND2.md` (3,800 characters fewer than the tree of section 8). Same procedure as in section 8, the driver is `compact-tools/final_pipeline.sh` with `COMPACT_LOG_DIR=compact-log/round2`; the logs are in `compact-log/round2/final-verify/`, the result lines in `compact-log/round2/final_result.txt`. The build ran from 03:39:28 to 05:23:19 UTC; a restart of the container at 04:26 UTC killed it at module 9,550 of 9,843, Lake resumed from the finished modules and ended with `Build completed successfully (9843 jobs)`, no errors.

Exports. `Challenge`: sha256 `20eb99a04b40f6afe1b44931e7ee82b15208542517dc588ace9634acffc41694`, **identical** to the stored one. `Main` (solution): 5,175,194,688 bytes, 94,941,945 lines, sha256 `3f8d1532563c790c453dfc30017d5e0ae232a7ab9d1d6b58a5c55b3d594dcaa6`; it differs from the compacter's (`6edf436ec099902b16121dd7cd193fc0a3c871e311d479ee053f5ac47596749b`), as expected after changing proofs.

| run | what ran | result |
|---|---|---|
| `lake comparator` (1) | statement comparison and axiom check, nanoda 0.4.33 built here, Lean's own `leanchecker --from-export` | `Your solution is okay!` (05:28:53 to 06:30:01 UTC, 1:01:08) |
| con-ron `--verified`, on the export file | | accepted 204,706 declarations (0:04:28) |
| con-leche `--verified`, on the export file | | accepted 204,706 declarations (0:10:02) |
| lean4lean `--import`, on the export file | | checked 204,703 declarations (0:51:34; see the note below) |
| `lake comparator` (full) | all five external kernels (nanoda 0.4.33, nanoda_bin 0.4.19, con-ron, con-leche, lean4lean) and Lean's own kernel, in one run | `Your solution is okay!` (12:08:11 to 14:56:55 UTC, 2:48:44) |

The count of accepted declarations (204,706) is larger than in section 8 (204,577): the proofs changed, and with them the closure of the five theorems. The checkers' counts differ among themselves as in section 8.

Note on lean4lean. The first attempt (06:44:31 to 06:48:59 UTC) was **killed by the container's memory limit** after 4 minutes (peak resident size 7,079 MB, exit 137; log `direct_d5.oom_killed.log`): I had a search job (`autohave.py`, one Lean process) running next to it, which I should not have, because the pipeline's own check only looks for golf campaigns. That is not a verdict of the checker. The stage was run again alone at 06:50:28 and is the one in the table; the other stages and the full run were not affected, and no search job ran during them.
<!-- RECORD-K-END -->

## 10. The tree of the third round (2026-12-10)

Tree: `grh-record-src/`, committed in `c46449f` (the working copy's branch `round3` at `0d58ed9`); what was done to it: `COMPACT_LOG_ROUND3.md`. `lake build`: exit 0 at 2026-12-10 02:11:22 UTC (9,843 jobs, fifth start of the build). `#print axioms`:
the five theorems depend on `propext`, `Classical.choice` and `Quot.sound` only. Export: `Challenge` byte-identical to the earlier ones (sha256 `20eb99a0...`), `Main` new (`4ea53551...`), so every kernel ran again. Kernels: nanoda 0.4.33
and Lean's own kernel through `lake comparator` with statement comparison and axiom check (stage k1, 02:17 to 03:26 UTC), con-ron (d3, to 03:30), con-leche (d4, to 03:39), lean4lean (d5, to 04:46); then one `lake comparator` run with all six
kernels (nanoda 0.4.33, nanoda_bin 0.4.19, con-ron, con-leche, lean4lean, Lean's own): `Your solution is okay!` at 09:58:15 UTC. It was started at 04:46 and cut by a restart of the container (kernel 2 was running), and repeated from the
start at 07:06:46. Logs: `compact-log/round3/final-verify/` (`final_result.txt`, `pipeline.log`, `comparator_FULL.log`, the direct kernel logs, the build log of all five starts as `build.log.gz`); the change against round 2: `compact-log/round3/round3.patch`.
