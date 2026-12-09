import Main
/-!
OUTDIR=dir lake env lean NcDefs.lean      (writes $OUTDIR/nc_defs.tsv: `module <TAB> constant <TAB> 1 if Lean can compile it, 0 if not` for every project definition marked noncomputable)

A `noncomputable` modifier in front of a `def`/`abbrev`/`instance` is needed only if Lean cannot generate code for it.  `compileDecls` on the definition, in the environment of the finished
build, is that very question; a `1` means that the modifier is a candidate for removal (`lintfix.py`, kind `ncdef`; the isolated compile has the last word).  Constants that depend on a
marked constant fail here even if that constant would compile, so the answer errs on the side of keeping the modifier.
-/
open Lean

set_option Elab.async false in
#eval show CoreM Unit from do
  let env ← getEnv
  let outdir := (← IO.getEnv "OUTDIR").getD "."
  let mut rows : Array String := #[]
  for h : i in [0:env.header.moduleNames.size] do
    let mn := env.header.moduleNames[i]
    if mn.getRoot == `Lib || mn.getRoot == `New then
      for n in env.header.moduleData[i]!.constNames do
        if isNoncomputable env n then
          match env.find? n with
          | some (.defnInfo _) =>
            let ok ← try compileDecls #[n]; pure true catch _ => pure false      -- synchronous (Elab.async false): a failure is thrown
            rows := rows.push s!"{mn}\t{n}\t{if ok then 1 else 0}"
          | _ => pure ()
  IO.FS.writeFile (outdir ++ "/nc_defs.tsv") ("\n".intercalate rows.toList ++ "\n")
  IO.println s!"noncomputable definitions: {rows.size}"
