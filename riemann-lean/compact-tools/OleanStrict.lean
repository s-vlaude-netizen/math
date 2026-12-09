import Lean
/-!
OleanStrict A.olean B.olean

Strict comparison of two compiled versions of one module: the sets of constant names must be equal (auxiliary names included), and every constant must
have the same kind, universe parameters, type and (for definitions, theorems, opaque constants) value, compared with `Expr.equal`, which takes binder names
and binder annotations into account.  Prints `STRICT-SAME n` (exit code 0) or a summary of the differences (exit code 1).  Used to find out whether an edit
could change the byte stream that `leanexport` writes (which contains binder names and the names of auxiliary constants such as `_auto_1`).
-/
open Lean

def kind : ConstantInfo → String
  | .axiomInfo _ => "axiom" | .defnInfo _ => "def" | .thmInfo _ => "thm" | .opaqueInfo _ => "opaque"
  | .quotInfo _ => "quot" | .inductInfo _ => "induct" | .ctorInfo _ => "ctor" | .recInfo _ => "rec"

def value? : ConstantInfo → Option Expr
  | .defnInfo d => some d.value | .thmInfo t => some t.value | .opaqueInfo o => some o.value | _ => none

/-- first pair of differing binder names (or binder infos) in two alpha-equivalent expressions -/
partial def firstBinderDiff : Expr → Expr → Option String
  | .lam n1 t1 b1 i1, .lam n2 t2 b2 i2 | .forallE n1 t1 b1 i1, .forallE n2 t2 b2 i2 =>
    if n1 != n2 then some s!"{n1} / {n2}" else if i1 != i2 then some s!"{n1}: binderInfo {repr i1} / {repr i2}"
    else (firstBinderDiff t1 t2).orElse fun _ => firstBinderDiff b1 b2
  | .letE n1 t1 v1 b1 _, .letE n2 t2 v2 b2 _ =>
    if n1 != n2 then some s!"let {n1} / {n2}" else
    (firstBinderDiff t1 t2).orElse fun _ => (firstBinderDiff v1 v2).orElse fun _ => firstBinderDiff b1 b2
  | .app f1 a1, .app f2 a2 => (firstBinderDiff f1 f2).orElse fun _ => firstBinderDiff a1 a2
  | .mdata _ e1, .mdata _ e2 => firstBinderDiff e1 e2
  | .proj _ _ e1, .proj _ _ e2 => firstBinderDiff e1 e2
  | _, _ => none

def main (args : List String) : IO UInt32 := do
  let [a, b] := args | IO.eprintln "usage: OleanStrict A.olean B.olean"; return 2
  let (m1, _) ← readModuleData a
  let (m2, _) ← readModuleData b
  let h1 : Std.HashMap Name ConstantInfo := Id.run do
    let mut h := {}
    for i in [0:m1.constNames.size] do h := h.insert m1.constNames[i]! m1.constants[i]!
    return h
  let h2 : Std.HashMap Name ConstantInfo := Id.run do
    let mut h := {}
    for i in [0:m2.constNames.size] do h := h.insert m2.constNames[i]! m2.constants[i]!
    return h
  let mut bad : Array String := #[]
  let mut nTypeEqv := 0
  let mut nValEqv := 0
  for (n, c1) in h1.toList do
    match h2[n]? with
    | none => bad := bad.push s!"only-in-A {n}"
    | some c2 =>
      if kind c1 != kind c2 then bad := bad.push s!"kind {n}"
      else if c1.levelParams != c2.levelParams then bad := bad.push s!"levelParams {n}"
      else
        unless c1.type.equal c2.type do
          if c1.type.eqv c2.type then nTypeEqv := nTypeEqv + 1; bad := bad.push s!"type-binder-names {n}: {(firstBinderDiff c1.type c2.type).getD "?"}"
          else bad := bad.push s!"type {n}"
        match value? c1, value? c2 with
        | some v1, some v2 =>
          unless v1.equal v2 do
            if v1.eqv v2 then nValEqv := nValEqv + 1; bad := bad.push s!"value-binder-names {n}: {(firstBinderDiff v1 v2).getD "?"}"
            else bad := bad.push s!"value {n}"
        | _, _ => pure ()
  for (n, _) in h2.toList do
    unless h1.contains n do bad := bad.push s!"only-in-B {n}"
  let sorted := bad.qsort (· < ·)
  if sorted.isEmpty then
    IO.println s!"STRICT-SAME {h1.size} {h2.size}"
    return 0
  else
    for l in sorted.toList.take 25 do IO.println l
    IO.println s!"STRICT-DIFFS {sorted.size} (of which only binder names/annotations: types {nTypeEqv}, values {nValEqv}); constants {h1.size} {h2.size}"
    return 1
