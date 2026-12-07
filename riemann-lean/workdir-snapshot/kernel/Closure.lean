import Main
/-!
Dependency closure of the five main theorems of GRH/Main.lean, computed in the built environment.

Writes
  closure_all.tsv   : kind \t module \t name        for every constant reachable from the five theorems
  project_all.tsv   : inClosure \t kind \t module \t name \t startLine \t endLine   for every constant of a project module
and prints a summary.  "Reachable" follows the same edges the exporter follows: constants occurring in the type and in the
value (also of opaque/unsafe definitions), constructors and recursors of an inductive type, rules of recursors, `all` of
mutual blocks.
-/
open Lean

def roots : List Name :=
  [`riemannHypothesis, `riemannZeta_eq_zero_re, `LFunction_ne_zero_of_half_lt_re, `LFunction_eq_zero_re,
   `LFunction_eq_zero_re_of_isPrimitive]

def kindOf : ConstantInfo → String
  | .axiomInfo _ => "axiom" | .defnInfo _ => "def" | .thmInfo _ => "thm" | .opaqueInfo _ => "opaque"
  | .quotInfo _ => "quot" | .inductInfo _ => "induct" | .ctorInfo _ => "ctor" | .recInfo _ => "rec"

def directRefs (ci : ConstantInfo) : Array Name := Id.run do
  let mut refs : Array Name := ci.type.getUsedConstants
  if let some v := ci.value? (allowOpaque := true) then refs := refs ++ v.getUsedConstants
  match ci with
  | .inductInfo i => refs := refs ++ i.ctors.toArray ++ i.all.toArray
  | .ctorInfo c => refs := refs.push c.induct
  | .recInfo r =>
      refs := refs ++ r.all.toArray
      for rule in r.rules do
        refs := refs.push rule.ctor ++ rule.rhs.getUsedConstants
  | .defnInfo d => refs := refs ++ d.all.toArray
  | .thmInfo t => refs := refs ++ t.all.toArray
  | _ => pure ()
  return refs

def isProjectModule (m : Name) : Bool :=
  let r := m.getRoot
  r == `Lib || r == `New || r == `Main || r == `Statements

def moduleOf (env : Environment) (modNames : Array Name) (n : Name) : Name :=
  match env.getModuleIdxFor? n with
  | some idx => modNames[idx.toNat]!
  | none => `_current

def originOf (m : Name) : String :=
  let r := m.getRoot
  if isProjectModule m then "project"
  else if r == `Init || r == `Lean || r == `Std then "core"
  else if r == `Mathlib then "Mathlib"
  else if r == `Batteries || r == `Aesop || r == `Qq || r == `Plausible || r == `ProofWidgets || r == `ImportGraph
       || r == `LeanSearchClient || r == `Cli then "other-package"
  else "other:" ++ r.toString

#eval show CoreM Unit from do
  let env ← getEnv
  let modNames := env.header.moduleNames   -- computed once: the projection is O(#modules)
  -- closure
  let mut visited : Std.HashSet Name := {}
  let mut stack : Array Name := roots.toArray
  let mut missing : Array Name := #[]
  while h : stack.size > 0 do
    let n := stack.back!
    stack := stack.pop
    if visited.contains n then continue
    visited := visited.insert n
    match env.find? n with
    | none => missing := missing.push n
    | some ci =>
      for r in directRefs ci do
        unless visited.contains r do stack := stack.push r
  IO.println s!"closure size: {visited.size}; missing constants: {missing.size} {missing.toList.take 5}"
  -- closure table
  let mut out : Array String := #[]
  let mut byOrigin : Std.HashMap String Nat := {}
  let mut byKind : Std.HashMap String Nat := {}
  for n in visited do
    let some ci := env.find? n | continue
    let m := moduleOf env modNames n
    let o := originOf m
    byOrigin := byOrigin.insert o (byOrigin.getD o 0 + 1)
    byKind := byKind.insert (kindOf ci) (byKind.getD (kindOf ci) 0 + 1)
    out := out.push s!"{kindOf ci}\t{m}\t{n}"
  IO.FS.writeFile "/home/user/lsernau/kernel/closure_all.tsv" ("\n".intercalate out.toList ++ "\n")
  IO.println s!"by origin: {byOrigin.toList}"
  IO.println s!"by kind: {byKind.toList}"
  -- all constants of project modules, with source ranges
  let mut rows : Array String := #[]
  let mut total := 0
  for (n, ci) in env.constants.map₁.toList do
    let m := moduleOf env modNames n
    unless isProjectModule m do continue
    total := total + 1
    let rng ← findDeclarationRanges? n
    let (s, e) := match rng with
      | some r => (r.range.pos.line, r.range.endPos.line)
      | none => (0, 0)
    rows := rows.push s!"{if visited.contains n then 1 else 0}\t{kindOf ci}\t{m}\t{n}\t{s}\t{e}"
  IO.FS.writeFile "/home/user/lsernau/kernel/project_all.tsv" ("\n".intercalate rows.toList ++ "\n")
  IO.println s!"project constants: {total}"
