import Main
/-!
OUTDIR=dir lake env lean NcInfo.lean      (writes $OUTDIR/nc_modules.tsv: one row `module <TAB> definitions <TAB> noncomputable <TAB> names` per project module)

`noncomputable section` marks a definition noncomputable only where Lean fails to compile it, so a module none of whose constants carries the mark does not need the section
(`lintfix.py`, kind `nc`); a module with exactly one marked constant needs `noncomputable` only in front of that definition (7 characters fewer than the section).
Only the constants the module declares itself are looked at (`ModuleData.constNames`).
-/
open Lean

#eval show CoreM Unit from do
  let env ← getEnv
  let outdir := (← IO.getEnv "OUTDIR").getD "."
  let mut rows : Array String := #[]
  for h : i in [0:env.header.moduleNames.size] do
    let mn := env.header.moduleNames[i]
    let root := mn.getRoot
    if root == `Lib || root == `New then
      let cs := env.header.moduleData[i]!.constNames
      let mut defs := 0
      let mut marked : Array Name := #[]
      for n in cs do
        match env.find? n with
        | some (.defnInfo _) => defs := defs + 1
        | _ => pure ()
        if isNoncomputable env n then marked := marked.push n
      rows := rows.push s!"{mn}\t{defs}\t{marked.size}\t{" ".intercalate (marked.toList.map toString)}"
  IO.FS.writeFile (outdir ++ "/nc_modules.tsv") ("\n".intercalate rows.toList ++ "\n")
  IO.println s!"project modules: {rows.size}"
