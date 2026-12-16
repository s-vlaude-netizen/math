/-
  EnvComponents.lean - list every name component of at most N characters that occurs in a Lean environment.

  usage:  LEAN_PATH=<Mathlib build paths> [LEAN_SYSROOT=<toolchain dir>] lean --run EnvComponents.lean OUT.txt [MAXLEN] [MODULE ...]
  (LEAN_SYSROOT is needed when `lean` is an elan shim without a default toolchain; otherwise `lean --print-prefix` is used.)

  It imports the given modules (default: Mathlib), walks every constant of the resulting environment and writes the
  distinct string components of the constant names (for `Btw.btw` the components `Btw` and `btw`) that are at most
  MAXLEN characters long (default 6), one per line, sorted.  Nothing from the imported files is executed; the
  environment is only read.

  Why: a renaming that gives declarations short names must not reuse any of these strings.  A short name that equals
  a component of some Mathlib/core name can become ambiguous with a root alias (`export Btw (btw)`), with a name
  made visible by `open`, or with a protected field.  Example found by compiling: the short name `btw` next to
  `open ba` was ambiguous with `Btw.btw`.
-/
import Lean
open Lean

def comps : Name → List String
  | .str p s => s :: comps p
  | .num p _ => comps p
  | .anonymous => []

def main (args : List String) : IO UInt32 := do
  match args with
  | [] => IO.eprintln "usage: EnvComponents OUT.txt [MAXLEN] [MODULE ...]"; return 1
  | out :: rest =>
    let (maxLen, mods) := match rest with
      | n :: ms => (n.toNat?.getD 6, ms)
      | [] => (6, [])
    let mods := if mods.isEmpty then [`Mathlib] else mods.map String.toName
    let sysroot ← match (← IO.getEnv "LEAN_SYSROOT") with
      | some p => pure (System.FilePath.mk p)
      | none => findSysroot
    initSearchPath sysroot
    let env ← importModules (mods.toArray.map fun m => { module := m }) {} 0
    let seen := env.constants.fold (init := (∅ : Std.HashSet String)) fun acc n _ =>
      (comps n).foldl (fun a s => if s.length ≤ maxLen then a.insert s else a) acc
    let arr := seen.toArray.qsort (· < ·)
    IO.FS.writeFile out (String.intercalate "\n" arr.toList ++ "\n")
    IO.println s!"constants: {env.constants.fold (init := 0) fun c _ _ => c + 1}, distinct components of length <= {maxLen}: {arr.size}"
    return 0
