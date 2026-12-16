/-
  AlpogeCones.lean - which declarations of a compiled project does one module's theorems really use?

  usage:  LEAN_PATH=<Mathlib and project build paths> [LEAN_SYSROOT=<toolchain dir>] \
            lean --tstack=1000000 --run AlpogeCones.lean OUT.tsv ROOT_MODULE PREFIX[,PREFIX...]
  (LEAN_SYSROOT is needed when `lean` is an elan shim without a default toolchain; run it under `ulimit -s unlimited`.)

  It imports ROOT_MODULE (and so its whole import closure), takes the constants that ROOT_MODULE itself defines as roots and follows
  the constants that each constant refers to, the way `#print axioms` does (type and value; an inductive type also reaches its
  constructors).  PREFIX names the top-level module names that belong to the project (for the Alpöge sources: P,Q,Statements).
  Nothing from the imported files is executed; the environment is only read.

  Output, tab separated, one record per line:
    R name                                   a root
    P declaration module lines firstLine     a declaration of the project that some constant of the closure belongs to
    D declaration module kind lines firstLine meta
                                             a declaration of the project none of whose constants the closure reaches (kind of the
                                             declaration's own constant, `aux` if it has none; meta = 1 when its type mentions `Lean.*`:
                                             macros, syntax and other meta code)
    E declaration declaration...             an unreached declaration and the unreached declarations its constants refer to
    S key value                              totals
  A "declaration" is the nearest prefix of a constant's name that has a source range in the same module (so `foo.proof_1` and
  `foo.match_1` belong to `foo`); lines are the declaration's source range from `declRangeExt`.
-/
import Lean
open Lean

def usedConsts : ConstantInfo → Array Name
  | .defnInfo v => v.type.getUsedConstants ++ v.value.getUsedConstants
  | .thmInfo v => v.type.getUsedConstants ++ v.value.getUsedConstants
  | .opaqueInfo v => v.type.getUsedConstants ++ v.value.getUsedConstants
  | .inductInfo v => v.type.getUsedConstants ++ v.ctors.toArray
  | .ctorInfo v => v.type.getUsedConstants
  | .recInfo v => v.type.getUsedConstants
  | .axiomInfo v => v.type.getUsedConstants
  | .quotInfo v => v.type.getUsedConstants

def kindOf : ConstantInfo → String
  | .defnInfo _ => "def" | .thmInfo _ => "theorem" | .opaqueInfo _ => "opaque" | .inductInfo _ => "inductive"
  | .ctorInfo _ => "constructor" | .recInfo _ => "recursor" | .axiomInfo _ => "axiom" | .quotInfo _ => "quot"

def modName (env : Environment) (n : Name) : Name :=
  match env.getModuleIdxFor? n with
  | some i => env.header.moduleNames[i.toNat]!
  | none => .anonymous

/-- the nearest prefix of `n` (itself included) that has a source range and lies in the same module as `n`: its name, first and last line -/
def principal (env : Environment) (n : Name) : Option (Name × Nat × Nat) := Id.run do
  let mut m := n
  let mi := env.getModuleIdxFor? n
  for _ in [0:8] do
    if m.isAnonymous then return none
    match declRangeExt.find? env m with
    | some r => if env.getModuleIdxFor? m == mi then return some (m, r.range.pos.line, r.range.endPos.line)
    | none => pure ()
    m := m.getPrefix
  return none

def main (args : List String) : IO UInt32 := do
  match args with
  | out :: rootMod :: pre :: _ =>
    let prefixes := (pre.splitOn ",").toArray
    let root := rootMod.toName
    let sysroot ← match (← IO.getEnv "LEAN_SYSROOT") with
      | some p => pure (System.FilePath.mk p)
      | none => findSysroot
    initSearchPath sysroot
    let env ← importModules #[{ module := root }] {} (trustLevel := 0) (loadExts := false)
    let isProject (m : Name) : Bool := match m.getRoot with | .str _ s => prefixes.contains s | _ => false
    let roots := env.constants.fold (fun acc n _ => if modName env n == root then acc.push n else acc) #[]
    let h ← IO.FS.Handle.mk out .write
    for r in roots do h.putStrLn s!"R\t{r}"
    -- the closure of the roots
    let mut seen : Std.HashSet Name := {}
    let mut stack := roots
    while !stack.isEmpty do
      let n := stack.back!
      stack := stack.pop
      if seen.contains n then continue
      seen := seen.insert n
      match env.find? n with
      | some ci => for m in usedConsts ci do if !seen.contains m then stack := stack.push m
      | none => pure ()
    IO.eprintln s!"closure done at {← IO.monoMsNow} ms: {seen.size} constants"
    h.putStrLn s!"S\troots\t{roots.size}"
    h.putStrLn s!"S\tclosure_constants\t{seen.size}"
    -- declarations of the project that the closure reaches
    let mut reached : Std.HashMap Name (Name × Nat × Nat) := {}
    let mut projInClosure := 0
    let mut noRange := 0
    for n in seen do
      let m := modName env n
      if !isProject m then continue
      projInClosure := projInClosure + 1
      match principal env n with
      | some (p, l0, l1) => reached := reached.insert p (m, l1 - l0 + 1, l0)
      | none => noRange := noRange + 1
    for (p, (m, l, l0)) in reached.toList do h.putStrLn s!"P\t{p}\t{m}\t{l}\t{l0}"
    h.putStrLn s!"S\tproject_constants_in_closure\t{projInClosure}"
    h.putStrLn s!"S\tproject_constants_in_closure_without_range\t{noRange}"
    -- declarations of the project that it does not reach
    let mut dead : Std.HashMap Name (Name × String × Nat × Nat × Nat) := {}
    let mut allProject := 0
    let mut deadNoRange := 0
    for (n, ci) in env.constants.fold (fun acc n ci => if isProject (modName env n) then acc.push (n, ci) else acc) #[] do
      allProject := allProject + 1
      if seen.contains n then continue
      match principal env n with
      | some (p, l0, l1) =>
        if !reached.contains p then
          let isMeta := if ci.type.getUsedConstants.any (fun c => c.getRoot == `Lean) then 1 else 0
          let prev := dead.getD p (modName env n, "aux", l1 - l0 + 1, l0, 0)
          let kind := if n == p then kindOf ci else prev.2.1
          dead := dead.insert p (prev.1, kind, prev.2.2.1, prev.2.2.2.1, Nat.max prev.2.2.2.2 isMeta)
      | none => deadNoRange := deadNoRange + 1
    for (p, (m, k, l, l0, mt)) in dead.toList do h.putStrLn s!"D\t{p}\t{m}\t{k}\t{l}\t{l0}\t{mt}"
    -- references between unreached declarations: p -> q when a constant of p refers to a constant of q (to restore q whenever p is restored)
    let mut pcache : Std.HashMap Name (Option Name) := {}
    let mut edges : Std.HashMap Name (Std.HashSet Name) := {}
    for (n, ci) in env.constants.fold (fun acc n ci => if isProject (modName env n) && !seen.contains n then acc.push (n, ci) else acc) #[] do
      let some (p, _, _) := principal env n | continue
      if !dead.contains p then continue
      for c in usedConsts ci do
        if !isProject (modName env c) then continue
        let q? ← match pcache[c]? with
          | some r => pure r
          | none => do
            let r := (principal env c).map (·.1)
            pcache := pcache.insert c r
            pure r
        if let some q := q? then
          if q != p && dead.contains q then edges := edges.insert p ((edges.getD p {}).insert q)
    for (p, qs) in edges.toList do h.putStrLn (s!"E\t{p}\t" ++ "\t".intercalate (qs.toList.map toString))
    h.putStrLn s!"S\tproject_constants\t{allProject}"
    h.putStrLn s!"S\treached_declarations\t{reached.size}"
    h.putStrLn s!"S\tunreached_declarations\t{dead.size}"
    h.putStrLn s!"S\tunreached_constants_without_range\t{deadNoRange}"
    h.flush
    IO.println s!"roots {roots.size}; closure {seen.size} constants; project declarations reached {reached.size}, unreached {dead.size}; wrote {out}"
    return 0
  | _ => IO.eprintln "usage: AlpogeCones OUT.tsv ROOT_MODULE PREFIX[,PREFIX...]"; return 1
