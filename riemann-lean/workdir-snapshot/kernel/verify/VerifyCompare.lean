import LeanExport.Parse
import Lake.Check.Compare
import Lake.Check.Axioms
/-!
The statement-comparison half of `lake comparator`, run on its own: parse a challenge export and a solution export with the toolchain's
`LeanExport.parseStream` and call the toolchain's `Lake.Check.compareAt` and `Lake.Check.checkAxioms` with the arguments that
`Lake/CLI/Check.lean` (`verifyMatch`) passes: targets = theorem names ++ permitted axioms, the kernel-primitive list, no definition holes.
usage: lean --run VerifyCompare.lean CHALLENGE.ndjson SOLUTION.ndjson
-/
open Lean

def thmNames : Array Name :=
  #[`riemannHypothesis, `riemannZeta_eq_zero_re, `LFunction_ne_zero_of_half_lt_re, `LFunction_eq_zero_re,
    `LFunction_eq_zero_re_of_isPrimitive]
def legalAxioms : Array Name := #[`propext, `Quot.sound, `Classical.choice]
-- same list as `primitiveTargets` in Lake/CLI/Check.lean (Nat.zero and Nat.succ are commented out there)
def primitives : Array Name :=
  #[`Nat.add, `Nat.sub, `Nat.mul, `Nat.pow, `Nat.gcd, `Nat.div, `Nat.mod, `Nat.beq, `Nat.ble, `Nat.land, `Nat.lor, `Nat.xor,
    `Nat.shiftLeft, `Nat.shiftRight, `String.ofList, `Char.ofNat, `List, `eagerReduce, `Nat, `String, `String.mk, `Char,
    `optParam, `autoParam, `semiOutParam, `outParam]

def main (args : List String) : IO UInt32 := do
  let [chPath, solPath] := args | throw <| IO.userError "usage: VerifyCompare CHALLENGE.ndjson SOLUTION.ndjson"
  let ch ← LeanExport.parseStream <| .ofHandle (← IO.FS.Handle.mk chPath .read)
  IO.println s!"challenge export parsed: {ch.constMap.size} constants"
  let sol ← LeanExport.parseStream <| .ofHandle (← IO.FS.Handle.mk solPath .read)
  IO.println s!"solution export parsed:  {sol.constMap.size} constants"
  let mut rc : UInt32 := 0
  -- the five statements, as the comparator sees them
  for t in thmNames do
    match ch.constMap[t]?, sol.constMap[t]? with
    | some c, some s =>
      IO.println s!"  {t}: challenge is {if c.isTheorem then "a theorem" else "not a theorem"}, solution is {if s.isTheorem then "a theorem" else "not a theorem"}, \
        statements (ConstantVal) equal: {c.toConstantVal == s.toConstantVal}"
    | _, _ => IO.println s!"  {t}: MISSING"; rc := 1
  match Lake.Check.compareAt ch sol (thmNames ++ legalAxioms) #[] primitives with
  | .ok () => IO.println "compareAt: OK (same theorem statements; every constant in their dependency closure identical in challenge and solution)"
  | .error e => IO.println s!"compareAt: FAILED: {e}"; rc := 1
  match Lake.Check.checkAxioms sol thmNames #[] legalAxioms with
  | .ok () => IO.println "checkAxioms: OK (only propext, Quot.sound, Classical.choice are reachable from the five theorems)"
  | .error e => IO.println s!"checkAxioms: FAILED: {e}"; rc := 1
  let used := Lake.Check.usedAxioms sol
  IO.println s!"axioms occurring in the solution export: {used.toList.map (·.1)}"
  IO.println (if rc == 0 then "VERIFY-COMPARE: PASSED" else "VERIFY-COMPARE: FAILED")
  return rc
