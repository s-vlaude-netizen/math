import Lean
open Lean

/-! `lean --run ConstDump.lean Module.Name` prints `name hash` for every constant the module defines (type, value, level parameters and binder names go into the hash).
    The position annotations are left out so that two builds of the same proof with different comments or layout compare equal: `mdata` nodes are removed (the source offsets of `match`
    patterns live there) and the values of the auto-parameter syntax constants (`_auto_N`, plain `Syntax` data with offsets) are skipped and marked `AUTO`.
    `LEAN_PATH` must point at the built project. Used by `compare_variant_modules.sh`. -/

/-- remove every `mdata` node (source positions of `match` patterns live there) -/
partial def strip (e : Expr) : Expr :=
  e.replace fun
    | .mdata _ b => some (strip b)
    | _ => none

/-- `name hash` per constant of the module; mdata is stripped, and the values of autoParam syntax constants (`_auto_N`, which are `Syntax` data
    with source offsets) are left out. -/
def main (args : List String) : IO UInt32 := do
  initSearchPath (← findSysroot)
  let modName := args.head!.toName
  let env ← importModules #[{ module := modName }] {} (trustLevel := 0) (loadExts := false)
  let some idx := env.getModuleIdx? modName | throw <| IO.userError s!"module {modName} not found"
  let md := env.header.moduleData[idx.toNat]!
  for n in md.constNames, ci in md.constants do
    let nm := toString n
    let isAuto := (nm.splitOn "._auto_").length > 1 || nm.endsWith "._auto"
    let v := if isAuto then none else (ci.value?).map strip
    let s := s!"{repr (strip ci.type)}|{v.map (fun v => s!"{repr v}")}|{ci.levelParams}|{repr ci.name}"
    IO.println s!"{n} {hash s}{if isAuto then " AUTO" else ""}"
  return 0
