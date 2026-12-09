import Lean
open Lean

/-- Independent re-implementation of the key part of `comparator` (without its kernel replay):
    load the challenge module (which imports only Mathlib via `Statements`) and the solution module (`Main`)
    as two separate environments, and for each of the five theorems check that
    (1) the type in the solution is *identical* (as an `Expr`) to the type in the challenge,
    (2) the solution has a proof term, the challenge side is a `sorry` placeholder,
    (3) the axioms the solution's proof depends on are among the three standard ones;
    and that the four project-defined predicates are the same definitions in both environments. -/
def axiomsOf (env : Environment) (n : Name) : IO (Array Name) := do
  let ctx : Core.Context := { fileName := "<check>", fileMap := default }
  let st : Core.State := { env := env }
  let (r, _) ← (collectAxioms n : CoreM (Array Name)).toIO ctx st
  return r

unsafe def main : IO UInt32 := do
  initSearchPath (← findSysroot) (← searchPathRef.get)
  let thms : List Name := [`riemannHypothesis, `riemannZeta_eq_zero_re, `LFunction_ne_zero_of_half_lt_re,
                           `LFunction_eq_zero_re, `LFunction_eq_zero_re_of_isPrimitive]
  let defs : List Name := [`RiemannZetaZerosOnLine, `DirichletLNonvanishingRightOfHalf, `DirichletLZerosOnLine,
                           `PrimitiveDirichletLZerosOnLine, `RiemannHypothesis]
  let chEnv ← importModules #[{ module := `Challenge }] {}
  let solEnv ← importModules #[{ module := `Main }] {}
  let mut ok := true
  for n in defs do
    match chEnv.find? n, solEnv.find? n with
    | some c, some s =>
      let sameTy := c.type == s.type
      let sameVal := c.value? == s.value?
      IO.println s!"definition {n}: same type {sameTy}, same value {sameVal}"
      unless sameTy && sameVal do ok := false
    | _, _ => IO.println s!"definition {n}: MISSING"; ok := false
  for n in thms do
    match chEnv.find? n, solEnv.find? n with
    | some c, some s =>
      let same := c.type == s.type
      let hasVal := s.value?.isSome
      let chSorry := (c.value?.map (·.hasSorry)).getD false
      let axs := (← axiomsOf solEnv n).toList
      let std := axs.all fun a => a == `propext || a == `Classical.choice || a == `Quot.sound
      IO.println s!"{n}\n   type identical to the challenge: {same}\n   solution has a proof term: {hasVal}\n   challenge side is a sorry placeholder: {chSorry}\n   axioms of the solution: {axs}   only the three standard ones: {std}"
      unless same && hasVal && chSorry && std do ok := false
    | _, _ => IO.println s!"{n}: MISSING in challenge or solution"; ok := false
  IO.println (if ok then "ALL FIVE THEOREMS: statement identical, proved, standard axioms only" else "CHECK FAILED")
  return (if ok then 0 else 1)
