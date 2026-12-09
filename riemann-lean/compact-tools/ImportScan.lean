import Main
/-!
OUTDIR=dir lake env lean ImportScan.lean       (writes $OUTDIR/import_scan.tsv)

For every module of the project (Lib / New / Main): its direct imports and the project modules that define the constants its declarations mention
(the "providers").  An import that no provider is reachable through is a candidate for deletion (imports.py decides, with the whole import graph in view,
and the compiler has the last word).  Notations, macros, tactics, instances that were never used and simp sets leave no trace in the constants, so a
candidate may still be needed; a failed compile says so.

import_scan.tsv: module \t direct project imports (space separated) \t providers (space separated, project modules only) \t number of Mathlib/core providers \t direct imports outside the project (space separated)
-/
open Lean

def isProj (m : Name) : Bool :=
  let r := m.getRoot
  r == `Lib || r == `New || r == `Main

#eval show CoreM Unit from do
  let env ← getEnv
  let outdir := (← IO.getEnv "OUTDIR").getD "."
  let names := env.header.moduleNames
  let data := env.header.moduleData
  -- a name that several modules define (auxiliary lemmas such as `congr_simp` or `eq_1` are realised again in every module that needs them) tells nothing
  let mut defs : Std.HashMap Name Nat := {}
  for mi in [0:names.size] do
    if isProj names[mi]! then
      for n in data[mi]!.constNames do
        defs := defs.insert n (defs.getD n 0 + 1)
  let mut lines : Array String := #[]
  for mi in [0:names.size] do
    let m := names[mi]!
    if !isProj m then continue
    let md := data[mi]!
    let mut prov : Std.HashSet Nat := {}
    let mut outside := 0
    let mut seen : Std.HashSet Name := {}
    for c in md.constants do
      let mut cs := c.type.getUsedConstants
      if let some v := c.value? (allowOpaque := true) then cs := cs ++ v.getUsedConstants
      for n in cs do
        if seen.contains n then continue
        seen := seen.insert n
        if defs.getD n 0 > 1 then continue
        if let some idx := env.getModuleIdxFor? n then
          let j := idx.toNat
          if j != mi then
            if isProj names[j]! then prov := prov.insert j else outside := outside + 1
    let imps := md.imports.filter (fun i => isProj i.module) |>.map (·.module.toString)
    let ext := md.imports.filter (fun i => !isProj i.module) |>.map (·.module.toString)
    let provs := (prov.toArray.map (fun j => names[j]!.toString)).qsort (· < ·)
    lines := lines.push s!"{m}\t{" ".intercalate imps.toList}\t{" ".intercalate provs.toList}\t{outside}\t{" ".intercalate ext.toList}"
  IO.FS.writeFile (outdir ++ "/import_scan.tsv") ("\n".intercalate lines.toList ++ "\n")
  IO.println s!"{lines.size} project modules"
