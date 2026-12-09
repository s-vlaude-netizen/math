import Main
/-!
OUTDIR=dir MINSIZE=n lake env lean FuzzyMatch.lean      (writes $OUTDIR/fuzzy_match.tsv)

Looks for theorems of the project (modules Lib / New) whose *conclusion* has the same shape as the conclusion of a Mathlib or core theorem.
The shape ignores binder names, universe levels, every variable (all variables look alike) and every implicit or instance-implicit argument of an
application, so a lemma that differs from a library lemma only in the order or explicitness of its arguments, or in the typeclass it assumes,
still matches.  `exact?` cannot find these: it skips deprecated library lemmas (Mathlib keeps some, e.g. `Ideal.card_primesOverFinset_le_finrank`,
which the Astra edition uses) and needs the arguments to line up.

fuzzy_match.tsv: one line per project theorem with a match:
  module \t theorem \t first line \t last line \t proof size (nodes) \t number of binders \t matching library theorems (space separated, at most 8, deprecated ones marked with *)
MINSIZE (default 300): only project theorems whose proof term has at least this many distinct subterms (the proof term is big where the source is big).
MAXBUCKET (default 16): a conclusion shape that more than this many library theorems have is too generic to say anything and is skipped.
Every match is only a candidate: the real test is compiling `by exact lib ..` or `by apply lib <;> assumption` in place of the proof.
-/
open Lean

def isProjectModule (m : Name) : Bool :=
  let r := m.getRoot
  r == `Lib || r == `New

def mix (a b : UInt64) : UInt64 := mixHash a b

/-- shape hash of an expression -/
partial def shape (env : Environment) (e : Expr) : UInt64 :=
  match e with
  | .bvar _ | .fvar _ | .mvar _ => 11
  | .sort _ => 13
  | .lit l => mix 17 (hash l)
  | .const c _ => mix 19 (hash c)
  | .mdata _ b => shape env b
  | .proj s i b => mix (mix 23 (hash s)) (mix (hash i) (shape env b))
  | .letE _ t v b _ => mix (mix 29 (shape env t)) (mix (shape env v) (shape env b))
  | .lam _ t b _ => mix 31 (mix (shape env t) (shape env b))
  | .forallE _ t b _ => mix 37 (mix (shape env t) (shape env b))
  | .app .. =>
    let f := e.getAppFn
    let args := e.getAppArgs
    match f with
    | .const c _ =>
      -- binder infos of the head's type decide which arguments are explicit
      let infos : Array BinderInfo :=
        match env.find? c with
        | some ci => Id.run do
            let mut t := ci.type
            let mut r := #[]
            while t.isForall do
              r := r.push t.bindingInfo!
              t := t.bindingBody!
            return r
        | none => #[]
      Id.run do
        let mut h : UInt64 := mix 41 (hash c)
        for i in [0:args.size] do
          let bi := if i < infos.size then infos[i]! else BinderInfo.default
          if bi == .default then h := mix h (shape env args[i]!)
        return h
    | _ =>
      Id.run do
        let mut h : UInt64 := mix 43 (shape env f)
        for a in args do h := mix h (shape env a)
        return h

/-- conclusion of a theorem type: strip the leading foralls -/
partial def conclusion (e : Expr) : Expr :=
  match e with
  | .forallE _ _ b _ => conclusion b
  | _ => e

/-- visits every distinct subterm once (proof terms share a lot, so the size of the tree can be far beyond the size of the term) -/
partial def visitDag (e : Expr) : StateM (Std.HashSet Expr) Unit := do
  if (← get).contains e then return
  modify (·.insert e)
  match e with
  | .app f a => visitDag f; visitDag a
  | .lam _ t b _ | .forallE _ t b _ => visitDag t; visitDag b
  | .letE _ t v b _ => visitDag t; visitDag v; visitDag b
  | .mdata _ b | .proj _ _ b => visitDag b
  | _ => pure ()

/-- number of distinct subterms -/
def nodes (e : Expr) : Nat := (Id.run ((visitDag e).run {})).2.size

/-- the `have x : t := v` steps of a proof term: (name, type, value); every shared subterm is visited once -/
partial def collectHaves (e : Expr) : StateM (Std.HashSet Expr × Array (Name × Expr × Expr)) Unit := do
  if (← get).1.contains e then return
  modify fun (s, a) => (s.insert e, a)
  match e with
  | .letE n t v b _ =>
    modify fun (s, a) => (s, a.push (n, t, v))
    collectHaves t; collectHaves v; collectHaves b
  | .app f a =>
    if e.isAppOfArity ``letFun 4 then
      match e.getArg! 3 with
      | .lam n t b _ =>
        let v := e.getArg! 2
        modify fun (s, a) => (s, a.push (n, t, v))
        collectHaves t; collectHaves v; collectHaves b
      | _ => collectHaves f; collectHaves a
    else
      collectHaves f; collectHaves a
  | .lam _ t b _ | .forallE _ t b _ => collectHaves t; collectHaves b
  | .mdata _ b | .proj _ _ b => collectHaves b
  | _ => pure ()

#eval show CoreM Unit from do
  let env ← getEnv
  let outdir := (← IO.getEnv "OUTDIR").getD "."
  let minSize := ((← IO.getEnv "MINSIZE").getD "300").toNat!
  let MAXBUCKET := ((← IO.getEnv "MAXBUCKET").getD "16").toNat!
  let modNames := env.header.moduleNames
  let modData := env.header.moduleData
  -- library theorems by shape of the conclusion
  let mut lib : Std.HashMap UInt64 (Array String) := {}
  let mut cnt : Std.HashMap UInt64 Nat := {}
  let mut proj : Array (Name × Name × Expr × Expr) := #[]
  let mut nlib := 0
  for mi in [0:modNames.size] do
    let m := modNames[mi]!
    let md := modData[mi]!
    if isProjectModule m then
      for c in md.constants do
        if let .thmInfo ti := c then
          if ti.name.isInternal || ti.name.isInternalDetail then continue
          proj := proj.push (m, ti.name, ti.type, ti.value)
    else
      for c in md.constants do
        if let .thmInfo ti := c then
          if ti.name.isInternal || ti.name.isInternalDetail then continue
          nlib := nlib + 1
          let k := shape env (conclusion ti.type)
          let dep := (Linter.deprecatedAttr.getParam? env ti.name).isSome
          -- at most 8 names per shape are kept (so no array grows long, which would make the inserts quadratic), and the number of theorems of the shape is counted
          let c := cnt.getD k 0
          cnt := cnt.insert k (c + 1)
          if c < 8 then lib := lib.insert k ((lib.getD k #[]).push ((if dep then "*" else "") ++ ti.name.toString))
  IO.println s!"{proj.size} project theorems, {nlib} library theorems, {lib.size} shapes"
  IO.eprintln s!"[{← IO.monoMsNow}] library shapes done: {proj.size} project theorems, {nlib} library theorems, {lib.size} shapes"
  let mut lines : Array String := #[]
  for (m, n, ty, v) in proj do
    let sz := nodes v
    if sz < minSize then continue
    let k := shape env (conclusion ty)
    match lib.get? k with
    | some names =>
      if cnt.getD k 0 > MAXBUCKET then continue
      let nb := (Id.run do
        let mut t := ty
        let mut c := 0
        while t.isForall do
          c := c + 1
          t := t.bindingBody!
        return c)
      let rng ← findDeclarationRanges? n
      let (a, b) := match rng with | some r => (r.range.pos.line, r.range.endPos.line) | none => (0, 0)
      lines := lines.push s!"{m}\t{n}\t{a}\t{b}\t{sz}\t{nb}\t{" ".intercalate (names.toList.take 8)}"
    | none => pure ()
  IO.FS.writeFile (outdir ++ "/fuzzy_match.tsv") ("\n".intercalate lines.toList ++ "\n")
  IO.eprintln s!"[{← IO.monoMsNow}] lemma level done: {lines.size} matches"
  -- the same for the local `have` steps inside the proofs of the project theorems
  let minHave := ((← IO.getEnv "MINHAVE").getD "250").toNat!
  let mut hl : Array String := #[]
  for (m, n, _, v) in proj do
    let ((), (_, hs)) := (collectHaves v).run ({}, #[])
    let mut rng? : Option (Nat × Nat) := none
    for (hn, ht, hv) in hs do
      let sz := nodes hv
      if sz < minHave then continue
      let k := shape env (conclusion ht)
      match lib.get? k with
      | some names =>
        if cnt.getD k 0 > MAXBUCKET then continue
        if rng?.isNone then
          let rng ← findDeclarationRanges? n
          rng? := some (match rng with | some r => (r.range.pos.line, r.range.endPos.line) | none => (0, 0))
        let (a, b) := rng?.getD (0, 0)
        hl := hl.push s!"{m}\t{n}\t{a}\t{b}\t{hn.eraseMacroScopes}\t{sz}\t{" ".intercalate (names.toList.take 8)}"
      | none => pure ()
  IO.FS.writeFile (outdir ++ "/fuzzy_haves.tsv") ("\n".intercalate hl.toList ++ "\n")
  IO.println s!"{hl.size} local `have` steps with a library match (value size >= {minHave})"
  IO.println s!"{lines.size} project theorems with a library match (proof size >= {minSize})"
