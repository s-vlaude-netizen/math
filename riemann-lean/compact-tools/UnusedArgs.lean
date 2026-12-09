import Lean
/-!
UnusedArgs OUT.tsv A.olean B.olean ...

For every theorem declared in the given modules (compiled .olean files) lists the leading binders of its type that occur neither in the conclusion,
nor in the type of a later binder, nor in the proof term.  One line per binder:
  module \t theorem \t binder index \t binder name \t binder kind \t number of binders \t size of the binder type
Such a binder can be deleted from the theorem (and, for an explicit one, from every call) without any other change.
Only reads the .olean files: no environment is built.
-/
open Lean

def kindStr : BinderInfo → String
  | .default => "explicit" | .implicit => "implicit" | .strictImplicit => "strict" | .instImplicit => "inst"

/-- (binder name, info, type) of the leading foralls and the conclusion -/
partial def peel (e : Expr) (acc : Array (Name × BinderInfo × Expr)) : Array (Name × BinderInfo × Expr) × Expr :=
  match e with
  | .forallE n t b bi => peel b (acc.push (n, bi, t))
  | _ => (acc, e)

/-- the body under `k` leading lambdas, or none if there are fewer -/
partial def peelLam (e : Expr) (k : Nat) : Option Expr :=
  match k, e with
  | 0, e => some e
  | k + 1, .lam _ _ b _ => peelLam b k
  | _, _ => none

def main (args : List String) : IO UInt32 := do
  match args with
  | out :: files =>
    let mut lines : Array String := #[]
    for f in files do
      let (m, _) ← readModuleData f
      for c in m.constants do
        if let .thmInfo ti := c then
          if ti.name.isInternal || ti.name.isInternalDetail then continue
          let (bs, concl) := peel ti.type #[]
          let n := bs.size
          let some body := peelLam ti.value n | continue
          for k in [0:n] do
            let (bn, bi, bt) := bs[k]!
            let mut used := body.hasLooseBVar (n - 1 - k) || concl.hasLooseBVar (n - 1 - k)
            unless used do
              for j in [k+1:n] do
                if (bs[j]!).2.2.hasLooseBVar (j - 1 - k) then used := true; break
            unless used do
              lines := lines.push s!"{f}\t{ti.name}\t{k}\t{bn}\t{kindStr bi}\t{n}\t{bt.approxDepth}"
    IO.FS.writeFile out ("\n".intercalate lines.toList ++ "\n")
    return 0
  | _ => IO.eprintln "usage: UnusedArgs OUT.tsv A.olean ..."; return 2
