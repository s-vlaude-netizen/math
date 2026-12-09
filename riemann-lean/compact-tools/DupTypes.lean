import Main
/-!
Groups the theorems of the built environment by their statement (alpha-equivalence, universe parameters renamed canonically).
Writes  $OUTDIR/dup_types.tsv  with one line per member of every group that contains at least one theorem of a project module
(Lib / New / Main / Statements) and at least two distinct theorem names:

  groupId \t module \t origin \t name \t startLine \t endLine \t valueSize \t typeSize

origin = project | Mathlib | core | other.  Purpose: find declarations that are proved twice in the project, or that reprove a
statement which Mathlib (or core) already has, so that the second proof can be replaced by a reference.
-/
open Lean

def isProjectModule (m : Name) : Bool :=
  let r := m.getRoot
  r == `Lib || r == `New || r == `Main || r == `Statements

def originOf (m : Name) : String :=
  let r := m.getRoot
  if isProjectModule m then "project"
  else if r == `Mathlib then "Mathlib"
  else if r == `Init || r == `Lean || r == `Std then "core"
  else "other"

def moduleOf (env : Environment) (modNames : Array Name) (n : Name) : Name :=
  match env.getModuleIdxFor? n with
  | some idx => modNames[idx.toNat]!
  | none => `_current

def isAuxName (n : Name) : Bool :=
  n.anyS fun s => s.startsWith "_" || s.startsWith "match_" || s.startsWith "eq_" || s == "proof_1"

#eval show CoreM Unit from do
  let env ← getEnv
  let modNames := env.header.moduleNames
  let outdir := (← IO.getEnv "OUTDIR").getD "."
  let mut tbl : Std.HashMap UInt64 (Array (Name × Expr)) := {}
  let mut count := 0
  for (n, ci) in env.constants.map₁.toList do
    let .thmInfo t := ci | continue
    if isAuxName n then continue
    let ps := t.levelParams.mapIdx fun i _ => Level.param (Name.mkNum `u i)
    let ty := t.type.instantiateLevelParams t.levelParams ps
    count := count + 1
    tbl := tbl.insert ty.hash ((tbl.getD ty.hash #[]).push (n, ty))
  IO.println s!"theorems considered: {count}; distinct hashes: {tbl.size}"
  let mut lines : Array String := #[]
  let mut gid := 0
  let mut ngroups := 0
  for (_, bucket) in tbl.toList do
    if bucket.size < 2 then continue
    -- split the bucket into alpha-equivalence classes
    let mut classes : Array (Array (Name × Expr)) := #[]
    for (n, ty) in bucket do
      let mut placed := false
      for i in [0:classes.size] do
        let cl := classes[i]!
        if cl[0]!.2.eqv ty then
          classes := classes.set! i (cl.push (n, ty)); placed := true; break
      unless placed do classes := classes.push #[(n, ty)]
    for cls in classes do
      if cls.size < 2 then continue
      let mods := cls.map fun (n, _) => moduleOf env modNames n
      unless mods.any isProjectModule do continue
      gid := gid + 1; ngroups := ngroups + 1
      for (n, ty) in cls do
        let m := moduleOf env modNames n
        let rng ← findDeclarationRanges? n
        let (s, e) := match rng with | some r => (r.range.pos.line, r.range.endPos.line) | none => (0, 0)
        let vs : Nat := match env.find? n with
          | some ci => match ci.value? (allowOpaque := true) with
            | some v => v.approxDepth.toNat
            | none => 0
          | none => 0
        lines := lines.push s!"{gid}\t{m}\t{originOf m}\t{n}\t{s}\t{e}\t{vs}\t{ty.approxDepth.toNat}"
  IO.FS.writeFile (outdir ++ "/dup_types.tsv") ("\n".intercalate lines.toList ++ "\n")
  IO.println s!"groups with a project theorem: {ngroups}, lines: {lines.size}"
