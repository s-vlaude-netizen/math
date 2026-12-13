import Lean
open Lean

/-! `lean --run Cones.lean OUT.tsv` (with `LEAN_PATH` pointing at the built project, see `cones.sh`).

Follows the constants that each constant refers to, the way `#print axioms` does (type and value; an inductive type also reaches its constructors), starting from
* the constants of module `Main` (the five theorems): the whole proof, and
* the four main steps `Data.short_forms` (A), `Data.enough_forms` (B), `Data.integral_forms_long` (C) and `star_inequality` (⋆), found by the last component of their name.

Output, tab separated, one record per line:
  `R label name module`             a root that was found
  `P declaration module mask lines` a declaration of the project (`Lib`, `New`, `Main`, `Statements`) that some of the closures reach; mask: A=1, B=2, C=4, ⋆=8, whole proof=16;
                                    lines = the declaration's source range (from `declRangeExt`); auxiliary constants count for the declaration they belong to
  `X module count`                  non-project constants of the whole proof's closure, per module
  `Y group declarations lines`      the same constants grouped by source declaration (the nearest prefix with a source range) and by origin (`Mathlib.Algebra`, `Init`, ...): how many
                                    declarations of the libraries the proof uses, and their source lines
  `D declaration module kind lines firstLine` a project declaration none of whose constants the whole proof reaches (not counting meta code such as macros and syntax)
  `N index declaration module lines firstLine mask`   a node of the dependency graph between the reached project declarations (same declarations as the `P` records)
  `E index j1 j2 ...`               the edges out of node `index`: its constants refer to constants of the declarations j1, j2, ...
  `S key value`                     totals: closure sizes, constants by kind, axioms, constants with universe parameters, constants without a source range. -/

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

def closures (env : Environment) (rootSets : Array (Array Name)) : Array (Std.HashSet Name) × Std.HashMap Name (Array Name) := Id.run do
  let mut cache : Std.HashMap Name (Array Name) := {}
  let mut out : Array (Std.HashSet Name) := #[]
  for roots in rootSets do
    let mut seen : Std.HashSet Name := {}
    let mut stack := roots
    while !stack.isEmpty do
      let n := stack.back!
      stack := stack.pop
      if seen.contains n then continue
      seen := seen.insert n
      let adj : Array Name :=
        match cache[n]? with
        | some a => a
        | none => match env.find? n with | some ci => usedConsts ci | none => #[]
      if !cache.contains n then cache := cache.insert n adj
      for m in adj do
        if !seen.contains m then stack := stack.push m
    out := out.push seen
  return (out, cache)

def modName (env : Environment) (n : Name) : Name :=
  match env.getModuleIdxFor? n with
  | some i => env.header.moduleNames[i.toNat]!
  | none => .anonymous

def isProject (m : Name) : Bool :=
  match m.getRoot with
  | .str _ s => s == "Lib" || s == "New" || s == "Main" || s == "Statements"
  | _ => false

/-- the nearest prefix of `n` (itself included) that has a source range and lies in the same module as `n`: its name, first and last line.
    (A name such as `RingHom.foo.bar` declared in a project file must not be taken for the Mathlib declaration `RingHom.foo`.) -/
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

/-- `Mathlib.Algebra`, `Init`, `Std`, `Batteries`, ... : the origin of a module of the libraries -/
def groupOf (m : Name) : String :=
  match m.components with
  | [] => "?"
  | c :: rest =>
    if c.toString == "Mathlib" then
      match rest with
      | d :: _ => s!"Mathlib.{d}"
      | [] => "Mathlib"
    else c.toString

def findByLast (env : Environment) (last : String) : Array Name :=
  env.constants.fold (fun acc n _ =>
    match n with
    | .str _ s => if s == last && isProject (modName env n) then acc.push n else acc
    | _ => acc) #[]

def main (args : List String) : IO UInt32 := do
  initSearchPath (← findSysroot)
  let out := args.head!
  let env ← importModules #[{ module := `Main }] {} (trustLevel := 0) (loadExts := false)
  let mainRoots := env.constants.fold (fun acc n _ => if modName env n == `Main then acc.push n else acc) #[]
  let steps := #[("A", "short_forms"), ("B", "enough_forms"), ("C", "integral_forms_long"), ("star", "star_inequality")]
  let h ← IO.FS.Handle.mk out .write
  let mut rootSets : Array (Array Name) := #[]
  for (lab, last) in steps do
    let rs := findByLast env last
    for r in rs do h.putStrLn s!"R\t{lab}\t{r}\t{modName env r}"
    rootSets := rootSets.push rs
  for r in mainRoots do h.putStrLn s!"R\tmain\t{r}\t{modName env r}"
  rootSets := rootSets.push mainRoots
  let (sets, adjCache) := closures env rootSets
  IO.eprintln s!"closures done at {← IO.monoMsNow} ms"
  for i in [0:sets.size] do h.putStrLn s!"S\tclosure.{i}\t{sets[i]!.size}"
  let mut agg : Std.HashMap Name (Name × Nat × Nat) := {}
  let mut ext : Std.HashMap Name Nat := {}
  let mut noRange := 0
  let mut extDecl : Std.HashSet Name := {}
  let mut extGroup : Std.HashMap String (Nat × Nat) := {}
  let mut extNoRange := 0
  for i in [0:sets.size] do
    let bit := 1 <<< i
    for n in sets[i]! do
      let m := modName env n
      if isProject m then
        match principal env n with
        | some (p, l0, l1) =>
          let cur := agg.getD p (m, 0, l1 - l0 + 1)
          agg := agg.insert p (cur.1, cur.2.1 ||| bit, cur.2.2)
        | none => noRange := noRange + 1
      else if i == sets.size - 1 then
        ext := ext.insert m (ext.getD m 0 + 1)
        match principal env n with
        | some (p, l0, l1) =>
          if !extDecl.contains p then
            extDecl := extDecl.insert p
            let cur := extGroup.getD (groupOf m) (0, 0)
            extGroup := extGroup.insert (groupOf m) (cur.1 + 1, cur.2 + (l1 - l0 + 1))
        | none => extNoRange := extNoRange + 1
  for (p, (m, mask, lines)) in agg.toList do h.putStrLn s!"P\t{p}\t{m}\t{mask}\t{lines}"
  for (m, c) in ext.toList do h.putStrLn s!"X\t{m}\t{c}"
  for (g, (d, l)) in extGroup.toList do h.putStrLn s!"Y\t{g}\t{d}\t{l}"
  h.putStrLn s!"S\tno_range_library_constants\t{extNoRange}"
  h.putStrLn s!"S\tno_range_project_constants\t{noRange}"
  -- project declarations that the whole proof does not reach: every constant of the declaration lies outside the closure (macros, syntax and other meta code, whose types mention `Lean.*`, are counted apart)
  let mainSet := sets[sets.size - 1]!
  let mut reached : Std.HashSet Name := {}
  for (p, _) in agg.toList do reached := reached.insert p
  let unreached := env.constants.fold (fun acc n ci => if isProject (modName env n) && !mainSet.contains n then acc.push (n, ci) else acc) #[]
  let mut dead : Std.HashMap Name (Name × String × Nat × Nat) := {}
  let mut deadMeta : Std.HashSet Name := {}
  let mut deadNoRange := 0
  for (n, ci) in unreached do
    match principal env n with
    | some (p, l0, l1) =>
      if !reached.contains p then
        if ci.type.getUsedConstants.any (fun c => c.getRoot == `Lean) then deadMeta := deadMeta.insert p
        else if !dead.contains p then dead := dead.insert p (modName env n, kindOf ci, l1 - l0 + 1, l0)
    | none => deadNoRange := deadNoRange + 1
  for (p, (m, k, l, l0)) in dead.toList do h.putStrLn s!"D\t{p}\t{m}\t{k}\t{l}\t{l0}"
  h.putStrLn s!"S\tunreached_declarations\t{dead.size}"
  h.putStrLn s!"S\tunreached_meta_declarations\t{deadMeta.size}"
  h.putStrLn s!"S\tunreached_constants_without_range\t{deadNoRange}"
  -- the graph between the project declarations that the whole proof reaches: i → j when a constant of declaration i refers to a constant of declaration j
  let mut idx : Std.HashMap Name Nat := {}
  let mut order : Array Name := #[]
  for (p, _) in agg.toList do
    idx := idx.insert p order.size
    order := order.push p
  let mut edges : Array (Std.HashSet Nat) := #[]
  for _ in [0:order.size] do edges := edges.push {}
  let mut pcache : Std.HashMap Name (Option (Name × Nat × Nat)) := {}
  let mut done := 0
  IO.eprintln s!"graph phase starts at {← IO.monoMsNow} ms"
  for n in mainSet do
    if !isProject (modName env n) then continue
    let some (p, _, _) := principal env n | continue
    let some i := idx[p]? | continue
    let adj := adjCache.getD n #[]
    done := done + 1
    if done % 5000 == 0 then IO.eprintln s!"graph: {done} project constants at {← IO.monoMsNow} ms"
    for c in adj do
      if !isProject (modName env c) then continue
      let mut pc : Option (Name × Nat × Nat) := none
      match pcache[c]? with
      | some r => pc := r
      | none =>
        let r := principal env c
        pcache := pcache.insert c r
        pc := r
      let some (q, _, _) := pc | continue
      if q == p then continue
      if let some j := idx[q]? then edges := edges.modify i (·.insert j)
  for i in [0:order.size] do
    let p := order[i]!
    let (m, mask, lines) := agg.getD p (.anonymous, 0, 0)
    let l0 := match principal env p with | some (_, a, _) => a | none => 0
    h.putStrLn s!"N\t{i}\t{p}\t{m}\t{lines}\t{l0}\t{mask}"
    let es := edges[i]!.toList
    if !es.isEmpty then h.putStrLn (s!"E\t{i}\t" ++ "\t".intercalate (es.map toString))
  -- what the whole proof's closure consists of (for the question of translating it into another system)
  let mut kinds : Std.HashMap String Nat := {}
  let mut axioms : Array Name := #[]
  let mut poly := 0
  for n in sets[sets.size - 1]! do
    if let some ci := env.find? n then
      kinds := kinds.insert (kindOf ci) (kinds.getD (kindOf ci) 0 + 1)
      if ci.levelParams != [] then poly := poly + 1
      if let .axiomInfo _ := ci then axioms := axioms.push n
  for (k, c) in kinds.toList do h.putStrLn s!"S\tkind.{k}\t{c}"
  h.putStrLn s!"S\twith_universe_parameters\t{poly}"
  for a in axioms do h.putStrLn s!"S\taxiom\t{a}"
  h.flush
  IO.println s!"closure sizes: {sets.map (·.size)}; project declarations: {agg.size}; modules outside the project: {ext.size}; wrote {out}"
  return 0
