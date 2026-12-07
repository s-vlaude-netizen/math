import Lean
/-!
OleanDiff A.olean B.olean

Compares the constants of two compiled versions of one module.  Exit code 0 and the line "SAME" iff

* every constant of A is in B and vice versa, except auxiliary constants that hang below a theorem
  (`foo._proof_3`, `foo.match_1`, ...: their parent theorem must exist in both),
* every theorem has an alpha-equivalent type,
* every other constant (definition, inductive type, constructor, recursor, opaque, axiom, quotient) has the same type, the same value
  and the same kind, up to alpha equivalence.

So downstream modules see the same statements and the same definitions: only theorem proofs may differ.  Otherwise exit code 1 and
one line `DIFF <reason> <name>` for each offending constant (at most 50).
-/
open Lean

def auxComp (s : String) : Bool :=
  s.startsWith "_proof" || s.startsWith "proof_" || s.startsWith "match_" || s.startsWith "eq_" || s.startsWith "_eq_" ||
  s.startsWith "_simp" || s.startsWith "_sunfold" || s.startsWith "_unsafe_rec" || s.startsWith "_auto" || s.startsWith "_cstage" ||
  s.startsWith "_spec" || s.startsWith "_lambda" || s.startsWith "_elambda" || s.startsWith "_closed" || s.startsWith "_boxed" ||
  s.startsWith "_rarg" || s.startsWith "_redArg" || s.startsWith "_lam" || s.startsWith "_private"

/-- strip trailing auxiliary components; returns the parent name (or none if the name is not auxiliary) -/
def auxParent : Name → Option Name
  | .str p s => if auxComp s then some (stripAll p) else none
  | .num p _ => some (stripAll p)
  | _ => none
where
  stripAll : Name → Name
    | n@(.str p s) => if auxComp s then stripAll p else n
    | .num p _ => stripAll p
    | n => n

def kind : ConstantInfo → String
  | .axiomInfo _ => "axiom" | .defnInfo _ => "def" | .thmInfo _ => "thm" | .opaqueInfo _ => "opaque"
  | .quotInfo _ => "quot" | .inductInfo _ => "induct" | .ctorInfo _ => "ctor" | .recInfo _ => "rec"

def sameCI (c1 c2 : ConstantInfo) : Option String :=
  if kind c1 != kind c2 then some "kind" else
  if c1.levelParams != c2.levelParams then some "levelParams" else
  if !c1.type.eqv c2.type then some "type" else
  match c1, c2 with
  | .thmInfo _, .thmInfo _ => none
  | .defnInfo d1, .defnInfo d2 =>
      if !d1.value.eqv d2.value then some "value" else if d1.safety != d2.safety then some "safety" else
      if d1.hints != d2.hints then some "hints" else none
  | .opaqueInfo o1, .opaqueInfo o2 => if !o1.value.eqv o2.value then some "value" else none
  | .inductInfo i1, .inductInfo i2 =>
      if i1.ctors != i2.ctors || i1.numParams != i2.numParams || i1.numIndices != i2.numIndices || i1.isRec != i2.isRec then some "induct" else none
  | .ctorInfo k1, .ctorInfo k2 => if k1.induct != k2.induct || k1.cidx != k2.cidx || k1.numFields != k2.numFields then some "ctor" else none
  | .recInfo r1, .recInfo r2 =>
      if r1.rules.length != r2.rules.length then some "rec" else
      if (r1.rules.zip r2.rules).any (fun (a, b) => !a.rhs.eqv b.rhs) then some "rec-rule" else none
  | _, _ => none

def toMap (m : ModuleData) : Std.HashMap Name ConstantInfo := Id.run do
  let mut h : Std.HashMap Name ConstantInfo := {}
  for i in [0:m.constNames.size] do
    h := h.insert m.constNames[i]! m.constants[i]!
  return h

def main (args : List String) : IO UInt32 := do
  let [a, b] := args | IO.eprintln "usage: OleanDiff A.olean B.olean"; return 2
  let (m1, _) ← readModuleData a
  let (m2, _) ← readModuleData b
  let h1 := toMap m1; let h2 := toMap m2
  let mut bad : Array String := #[]
  let mut proofDiff : Array Name := #[]
  let thmIn (h : Std.HashMap Name ConstantInfo) (n : Name) : Bool :=
    match h[n]? with | some (.thmInfo _) => true | _ => false
  for (n, c1) in h1.toList do
    match h2[n]? with
    | none =>
        match auxParent n with
        | some p => unless thmIn h1 p || thmIn h2 p do bad := bad.push s!"DIFF removed-aux-without-theorem {n}"
        | none => bad := bad.push s!"DIFF removed {n}"
    | some c2 =>
        match sameCI c1 c2 with
        | some why =>
            -- auxiliary constants below a theorem may change freely
            match auxParent n with
            | some p => unless thmIn h1 p && thmIn h2 p do bad := bad.push s!"DIFF {why} {n}"
            | none => bad := bad.push s!"DIFF {why} {n}"
        | none =>
            match c1, c2 with
            | .thmInfo t1, .thmInfo t2 => unless t1.value.eqv t2.value do proofDiff := proofDiff.push n
            | _, _ => pure ()
  for (n, _) in h2.toList do
    unless h1.contains n do
      match auxParent n with
      | some p => unless thmIn h1 p || thmIn h2 p do bad := bad.push s!"DIFF added-aux-without-theorem {n}"
      | none => bad := bad.push s!"DIFF added {n}"
  let sorted := bad.qsort (· < ·)
  if sorted.isEmpty then
    IO.println s!"SAME {h1.size} {h2.size} proofterm-differences={proofDiff.size}"
    for n in (proofDiff.qsort (·.toString < ·.toString)).toList.take 20 do IO.println s!"  proof differs: {n}"
    return 0
  else
    for l in sorted.toList.take 50 do IO.println l
    IO.println s!"DIFFS {sorted.size}"
    return 1
