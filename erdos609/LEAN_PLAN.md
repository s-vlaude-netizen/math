# Plan: formal verification of L(4) = 7 (agreed with the owner on 2026-12-03)

Goal: lift the computer-assisted proof of L(4) = 7 (`L4_PROOF.md`) to a professional standard, with machine-checked certificates and, as far as feasible, a Lean 4 proof that the certificates prove the theorem.
Work order: A first (cheap, big gain), then B, C, D. Every step ends with a commit, an honest note in `L4_PROOF.md` (table "what is certified how") and in `HANDOFF.md`.

## A. Certificates checked by a verified checker (instead of my own `drup_check.c`)
1. Produce LRAT proofs for the 21 cubes and the lemma CNF: CaDiCaL can emit LRAT directly (option `--lrat`), or convert DRAT to LRAT with `drat-trim -L`. Building these tools from source was refused by the permission classifier on 2026-12-03 (`./configure` of a downloaded tarball), so first ask the owner for permission or find a packaged binary (pip/apt).
2. Check the LRAT files with a formally verified checker: `cake_lpr` (CakeML, verified down to machine code) and/or the LRAT checker in Lean 4 (`Std`/`Lean.Elab.Tactic.BVDecide` LRAT checker, used by `bv_decide`).
3. Keep `drup_check.c` as a third, independent opinion. Record checker, version, time and proof size per cube in the README table.

## B. Lean 4: the encoding is correct ("the CNF says what we claim")
1. Lean definitions: edge colourings of K_17 with 4 colours, monochromatic odd cycle, odd girth (Mathlib `SimpleGraph`, as in formal-conjectures `ErdosProblems/609.lean`, whose `f` is our L).
2. Write the CNF generator for one cube in Lean (or a verified Lean copy of `oddcycle_c9_cubes.build`), prove: a colouring satisfying the hypotheses of the cube gives a satisfying assignment (soundness of the walk encoding, cardinality constraints, pullback restriction, pigeonhole clauses, lex-leader symmetry breaking).
3. Combine with the LRAT check of step A inside Lean (`bv_decide`-style: Lean checks the LRAT proof of the generated CNF), so each cube becomes a Lean theorem "no colouring with this profile".
   Hardest part: lex-leader symmetry breaking (needs a proof that the lexicographically least element of each orbit satisfies the clauses) and the size (256 000 clauses, 2-3 million proof steps per cube: check performance early on one cube).

## C. Lean 4: the hand-made chain
Formalise `L4_PROOF.md` section 2: L(1), L(2) (by `decide`/small SAT), L(3) = 5 (SAT certificate as in B), pigeonhole lemma, edge bounds 41 and 32 (SAT certificates, or formalise Caccetta-Jia), induced shortest odd cycle, the lemma "dense graphs with an induced 9-cycle map to C_9" (its CNF via B), the profile enumeration (21 profiles, by `decide`), and the final contradiction.
End result: a Lean theorem `f 4 = 7` for the formal-conjectures definition (lower bound by an explicit colouring checked with `decide`).

## D. Tests that do not need Lean (can run anytime)
1. Mutation tests: change one clause family of the cube generator (e.g. allow closed walks of length 7, drop one pigeonhole clause, shift a label) and check that the test suite (`test_cube_*.py`) or a calibration (M = 7 instance must stay SAT) notices.
2. Independent re-implementation of the cube CNF generator (different code, e.g. C or a fresh Python script), compare the CNFs up to variable renaming or at least the SAT/UNSAT answers.
3. Run 2-3 cubes with `--nosym` (no symmetry breaking) to see UNSAT without lex-leader clauses (slow: up to about 24 times).
4. Certify the edge bounds 41 and 32 (`edgebound.py`) with DRUP/LRAT proofs as well.

## Not in scope
L(5) and the asymptotic question stay open; nothing above changes that.
