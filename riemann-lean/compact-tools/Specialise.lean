import Main
open Lean Meta

/-! Semantic clone scan, run with `specialise.sh PROJECT_DIR OUTDIR` (needs a built project; do not run it next to a build or a kernel stage).

1. Specialisations.  For two theorems A, B of the project (modules `Lib`, `New`) the statement of B is an *instance* of the statement of A when, with the binders of B
   as local hypotheses, the conclusion of A (all its binders turned into metavariables) unifies with the conclusion of B at reducible transparency.  A's hypotheses are then
   matched against B's hypotheses; the ones that stay open are counted.  `open = 0` and `free = 0` means that `exact A ..` (modulo instance search) proves B, so B's own proof is
   redundant.  Candidates are found through the rare constants of the statements (constants of at most `R` project statements): every rare constant of A must occur in B.
   Output  $OUTDIR/spec.tsv:  B \t moduleB \t startB \t endB \t A \t moduleA \t startA \t endA \t assigned \t open \t free \t sameType
2. Duplicate definitions.  Project definitions (and instances) with alpha-equivalent type and value.
   Output  $OUTDIR/dup_defs.tsv:  groupId \t module \t name \t startLine \t endLine -/

def isLib (m : Name) : Bool :=
  match m.getRoot with
  | .str _ s => s == "Lib" || s == "New"
  | _ => false

def modOf (env : Environment) (n : Name) : Name :=
  match env.getModuleIdxFor? n with
  | some i => env.header.moduleNames[i.toNat]!
  | none => .anonymous

def isAux (n : Name) : Bool :=
  n.anyS fun s => s.startsWith "_" || s.startsWith "match_" || s.startsWith "eq_" || s.startsWith "proof_"

def rangeOf (env : Environment) (n : Name) : Nat × Nat :=
  match declRangeExt.find? env n with
  | some r => (r.range.pos.line, r.range.endPos.line)
  | none => (0, 0)

/-- `some (assigned, open, free)` when the statement of `B` is an instance of the statement of `A` -/
def testPair (A B : Name) : MetaM (Option (Nat × Nat × Nat)) := withoutModifyingState do
  let env ← getEnv
  let some ciA := env.find? A | return none
  let some ciB := env.find? B | return none
  let lv ← mkFreshLevelMVars ciA.numLevelParams
  let tA := ciA.type.instantiateLevelParams ciA.levelParams lv
  withReducible do
    forallTelescopeReducing ciB.type fun xsB bodyB => do
      let (mvs, bis, bodyA) ← forallMetaTelescopeReducing tA
      if !(← isDefEq bodyA bodyB) then return none
      let mut nAss := 0
      let mut nOpen := 0
      let mut nFree := 0
      for i in [0:mvs.size] do
        let m := mvs[i]!
        if ← m.mvarId!.isAssigned then
          nAss := nAss + 1
        else
          let ty ← inferType m
          if ← isProp ty then
            let mut found := false
            for x in xsB do
              if ← isDefEq m x then
                found := true
                break
            if !found then nOpen := nOpen + 1
          else if bis[i]!.isInstImplicit then
            match ← synthInstance? ty with
            | some v => discard <| isDefEq m v
            | none => nFree := nFree + 1
          else
            nFree := nFree + 1
      return some (nAss, nOpen, nFree)

set_option maxHeartbeats 0 in
#eval show MetaM Unit from do
  let env ← getEnv
  let outdir := (← IO.getEnv "OUTDIR").getD "."
  let R := 40
  let mut names : Array Name := #[]
  let mut tys : Array Expr := #[]
  for (n, ci) in env.constants.map₁.toList do
    let .thmInfo t := ci | continue
    if isAux n then continue
    unless isLib (modOf env n) do continue
    names := names.push n
    tys := tys.push t.type
  IO.eprintln s!"project theorems: {names.size}"
  let mut freq : Std.HashMap Name Nat := {}
  let mut cs : Array (Array Name) := #[]
  for ty in tys do
    let c := ty.getUsedConstants.toList.eraseDups.toArray.filter fun c => !(isInstanceCore env c)
    cs := cs.push c
    for x in c do freq := freq.insert x (freq.getD x 0 + 1)
  let mut rare : Array (Array Name) := #[]
  let mut inv : Std.HashMap Name (Array Nat) := {}
  for i in [0:names.size] do
    let r := cs[i]!.filter fun c => let f := freq.getD c 0; 2 ≤ f && f ≤ R
    rare := rare.push r
    for c in r do inv := inv.insert c ((inv.getD c #[]).push i)
  let mut cands : Array (Nat × Nat) := #[]
  for i in [0:names.size] do
    let r := rare[i]!
    if r.isEmpty then continue
    let mut best := r[0]!
    for c in r do
      if freq.getD c 0 < freq.getD best 0 then best := c
    for j in inv.getD best #[] do
      if j != i && r.all (fun c => rare[j]!.contains c) then cands := cands.push (i, j)
  IO.eprintln s!"candidate pairs: {cands.size}"
  let mut lines : Array String := #[]
  let mut k := 0
  let t0 ← IO.monoMsNow
  for (i, j) in cands do
    k := k + 1
    if k % 2000 == 0 then IO.eprintln s!"  {k} / {cands.size} pairs, {lines.size} hits, {(← IO.monoMsNow) - t0} ms"
    match ← (try testPair names[i]! names[j]! catch _ => pure none) with
    | none => pure ()
    | some (a, o, f) =>
      let (sa, ea) := rangeOf env names[i]!
      let (sb, eb) := rangeOf env names[j]!
      let same := if tys[i]!.eqv tys[j]! then 1 else 0
      lines := lines.push s!"{names[j]!}\t{modOf env names[j]!}\t{sb}\t{eb}\t{names[i]!}\t{modOf env names[i]!}\t{sa}\t{ea}\t{a}\t{o}\t{f}\t{same}"
  IO.FS.writeFile (outdir ++ "/spec.tsv") ("\n".intercalate lines.toList ++ "\n")
  IO.eprintln s!"specialisation pairs: {lines.size}"

#eval show CoreM Unit from do
  let env ← getEnv
  let outdir := (← IO.getEnv "OUTDIR").getD "."
  let mut tbl : Std.HashMap UInt64 (Array (Name × ConstantInfo)) := {}
  for (n, ci) in env.constants.map₁.toList do
    let .defnInfo d := ci | continue
    if isAux n then continue
    unless isLib (modOf env n) do continue
    let ps := d.levelParams.mapIdx fun i _ => Level.param (Name.mkNum `u i)
    let h := mixHash (d.type.instantiateLevelParams d.levelParams ps).hash (d.value.instantiateLevelParams d.levelParams ps).hash
    tbl := tbl.insert h ((tbl.getD h #[]).push (n, ci))
  let mut lines : Array String := #[]
  let mut gid := 0
  for (_, bucket) in tbl.toList do
    if bucket.size < 2 then continue
    let mut classes : Array (Array (Name × ConstantInfo)) := #[]
    for (n, ci) in bucket do
      let .defnInfo d := ci | continue
      let ps := d.levelParams.mapIdx fun i _ => Level.param (Name.mkNum `u i)
      let mut placed := false
      for c in [0:classes.size] do
        let cl := classes[c]!
        let .defnInfo d0 := cl[0]!.2 | continue
        let ps0 := d0.levelParams.mapIdx fun i _ => Level.param (Name.mkNum `u i)
        if (d0.type.instantiateLevelParams d0.levelParams ps0).eqv (d.type.instantiateLevelParams d.levelParams ps) &&
           (d0.value.instantiateLevelParams d0.levelParams ps0).eqv (d.value.instantiateLevelParams d.levelParams ps) then
          classes := classes.set! c (cl.push (n, ci)); placed := true; break
      unless placed do classes := classes.push #[(n, ci)]
    for cls in classes do
      if cls.size < 2 then continue
      gid := gid + 1
      for (n, _) in cls do
        let (s, e) := rangeOf env n
        lines := lines.push s!"{gid}\t{modOf env n}\t{n}\t{s}\t{e}"
  IO.FS.writeFile (outdir ++ "/dup_defs.tsv") ("\n".intercalate lines.toList ++ "\n")
  IO.eprintln s!"duplicate definition groups: {gid}, members: {lines.size}"
