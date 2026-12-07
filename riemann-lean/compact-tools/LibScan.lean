import Main
/-!
LibScan: for project theorems, ask `exact?` (Lean's library search) whether a single Mathlib/core lemma, applied to the theorem's own
hypotheses, proves the statement.  Output (libscan_out.tsv in the current folder):

  name \t module \t startLine \t endLine \t suggestion

where suggestion is the pretty-printed proof term in the context of the theorem's binders (names of the binders as in the declaration).
Only complete solutions that use no project constant are reported (the theorem itself is in the environment, so it would find itself).
STRIDE/OFFSET/LIMIT select a deterministic subset of the (sorted) project theorems.
-/
open Lean Meta Elab Term

def isProjectModule (m : Name) : Bool :=
  let r := m.getRoot
  r == `Lib || r == `New || r == `Main || r == `Statements

def isAuxName (n : Name) : Bool :=
  n.anyS fun s => s.startsWith "_" || s.startsWith "match_" || s.startsWith "eq_" || s == "proof_1"

def STRIDE : Nat := __STRIDE__
def OFFSET : Nat := __OFFSET__
def LIMIT  : Nat := __LIMIT__
def MAXTYPEDEPTH : Nat := __MAXDEPTH__
def MINDECLCHARS : Nat := __MINCHARS__

def scanOne (env : Environment) (modNames : Array Name) (n : Name) : MetaM (Option String) := do
  let ci ← getConstInfo n
  forallTelescope ci.type fun _ body => do
    let g ← mkFreshExprMVar body
    let some suggestions ← Lean.Meta.LibrarySearch.librarySearch g.mvarId! (collectAll := true) | return none
    for (goals, mctx) in suggestions do
      unless goals.isEmpty do continue
      let r ← withMCtx mctx do
        let e ← instantiateMVars g
        let cs := e.getUsedConstants
        let hasProject := cs.any fun c =>
          match env.getModuleIdxFor? c with
          | some idx => isProjectModule modNames[idx.toNat]!
          | none => true
        if hasProject then return none
        let f ← ppExpr e
        return some (toString f |>.replace "\n" " ")
      if r.isSome then return r
    return none

def declChars (srcDir : String) (m : Name) (a b : Nat) : IO Nat := do
  let path := srcDir ++ "/" ++ "/".intercalate (m.components.map toString) ++ ".lean"
  let ls := (← IO.FS.readFile path).splitOn "\n"
  let sel := (ls.drop (a - 1)).take (b - a + 1)
  return (String.join sel).toList.filter (fun c => !c.isWhitespace) |>.length

set_option maxHeartbeats __HB__ in
#eval show CoreM Unit from do
  let env ← getEnv
  let modNames := env.header.moduleNames
  let mut names : Array Name := #[]
  for (n, ci) in env.constants.map₁.toList do
    let .thmInfo t := ci | continue
    if isAuxName n then continue
    match env.getModuleIdxFor? n with
    | some idx => unless isProjectModule modNames[idx.toNat]! do continue
    | none => continue
    if t.type.approxDepth.toNat > MAXTYPEDEPTH then continue
    names := names.push n
  names := names.qsort (fun a b => a.toString < b.toString)
  IO.println s!"project theorems considered: {names.size}"
  let mut lines : Array String := #[]
  let mut tried := 0
  let mut hits := 0
  let t0 ← IO.monoMsNow
  for i in [0:names.size] do
    if i % STRIDE != OFFSET then continue
    if tried ≥ LIMIT then break
    let n := names[i]!
    let m0 := match env.getModuleIdxFor? n with | some idx => modNames[idx.toNat]! | none => `_
    let rng0 ← findDeclarationRanges? n
    match rng0 with
    | none => continue
    | some r0 =>
      let nc ← declChars "src" m0 r0.range.pos.line r0.range.endPos.line
      if nc < MINDECLCHARS then continue
    tried := tried + 1
    let r ← Core.tryCatchRuntimeEx
      (Core.withCurrHeartbeats (scanOne env modNames n).run')
      (fun _ => pure none)
    match r with
    | some s =>
      hits := hits + 1
      let rng ← findDeclarationRanges? n
      let (a, b) := match rng with | some r => (r.range.pos.line, r.range.endPos.line) | none => (0, 0)
      let m := match env.getModuleIdxFor? n with | some idx => modNames[idx.toNat]!.toString | none => "?"
      lines := lines.push s!"{n}\t{m}\t{a}\t{b}\t{s}"
    | none => pure ()
    if tried % 25 == 0 then
      let t ← IO.monoMsNow
      IO.FS.writeFile "libscan_progress.txt" s!"tried {tried}, hits {hits}, elapsed {(t - t0) / 1000}s\n"
      IO.FS.writeFile "libscan_out.tsv" ("\n".intercalate lines.toList ++ "\n")
  IO.FS.writeFile "libscan_out.tsv" ("\n".intercalate lines.toList ++ "\n")
  let t ← IO.monoMsNow
  IO.println s!"done: tried {tried}, hits {hits}, elapsed {(t - t0) / 1000}s"
