import Main
/-!
OUTDIR=dir lake env lean ScopedInfo.lean      (writes $OUTDIR/scoped_ns.txt and $OUTDIR/rfl_names.txt)

Two lists that decide which `open` names and which `attribute [local simp] ...` items can possibly be dropped (`golf.py` / `lintfix.py`, kinds prune):

* scoped_ns.txt: every namespace that has at least one *scoped* entry (instance, simp lemma, notation, macro, elaborator, ...) in some scoped environment extension of the
  imported modules.  `open NS` switches those entries on, and nothing in a proof term says so (`open ComplexOrder` gives `ℂ` its order, `open MatrixOrder` gives matrices
  theirs, `open Norms.Frobenius` a norm), so such an `open` is never a candidate however few of its constants are mentioned.
* rfl_names.txt: the last name component of every theorem whose proof is `rfl` (`Lean.Meta.isRflTheorem`).  `simp` and `dsimp` apply those as definitional unfoldings and leave
  no trace of their name in the proof term, so a local simp attribute item that names one looks unused although removing it can break the proof.
-/
open Lean Meta

#eval show CoreM Unit from do
  let env ← getEnv
  let outdir := (← IO.getEnv "OUTDIR").getD "."
  let exts ← scopedEnvExtensionsRef.get
  let mut ns : NameSet := {}
  for ext in exts do
    let st := ext.ext.getState env
    for (n, es) in st.scopedEntries.map.toList do
      if es.size > 0 then ns := ns.insert n
  IO.FS.writeFile (outdir ++ "/scoped_ns.txt") ("\n".intercalate (ns.toList.map toString) ++ "\n")
  IO.println s!"scoped namespaces: {ns.size}"
  let thms : Array Name := env.constants.fold (init := #[]) fun a n ci =>
    match ci with
    | .thmInfo _ => a.push n
    | _ => a
  IO.println s!"theorems: {thms.size}"
  let mut names : Std.HashSet String := {}
  for n in thms do
    let ok ← try isRflTheorem n catch _ => pure false
    if ok then
      match n with
      | .str _ s => names := names.insert s
      | _ => pure ()
  IO.FS.writeFile (outdir ++ "/rfl_names.txt") ("\n".intercalate names.toList ++ "\n")
  IO.println s!"rfl theorem names: {names.size}"
