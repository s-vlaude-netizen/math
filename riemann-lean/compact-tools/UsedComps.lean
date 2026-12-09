import Lean
/-!
UsedComps OUT.tsv A.olean B.olean ...

For every given module (compiled .olean) writes one line `module \t comp comp comp ... \t prefix prefix ...` with the set of all name components of all constants
that are referenced by the types and values of the constants *declared in that module* (not counting the module's own constants).
Used to find `attribute [local simp] foo` items and `open` namespaces that nothing in the module refers to.
-/
open Lean

def main (args : List String) : IO UInt32 := do
  match args with
  | out :: files =>
    let mut lines : Array String := #[]
    for f in files do
      let (m, _) ← readModuleData f
      let own : Std.HashSet Name := Std.HashSet.ofArray m.constNames
      let mut refs : Std.HashSet Name := {}
      for c in m.constants do
        for n in c.type.getUsedConstants do
          unless own.contains n do refs := refs.insert n
        match c.value? (allowOpaque := true) with
        | some v => for n in v.getUsedConstants do unless own.contains n do refs := refs.insert n
        | none => pure ()
      -- components of referenced names AND of own names (a local simp lemma may be one of the module's own declarations)
      let mut comps : Std.HashSet String := {}
      let mut addName := fun (n : Name) => Id.run do
        let mut s : Std.HashSet String := {}
        let mut cur := n
        while true do
          match cur with
          | .str p c => s := s.insert c; cur := p
          | .num p _ => cur := p
          | .anonymous => break
        return s
      for n in refs do
        for c in addName n do comps := comps.insert c
      -- own constants referenced from own constants
      let mut ownRefs : Std.HashSet Name := {}
      for c in m.constants do
        for n in c.type.getUsedConstants do if own.contains n then ownRefs := ownRefs.insert n
        match c.value? (allowOpaque := true) with
        | some v => for n in v.getUsedConstants do if own.contains n then ownRefs := ownRefs.insert n
        | none => pure ()
      for n in ownRefs do
        for c in addName n do comps := comps.insert c
      -- proper prefixes (as dotted strings) of all referenced names: the namespaces that the module's terms mention
      let mut prefs : Std.HashSet String := {}
      for n in refs do
        let mut cur := n.getPrefix
        while !cur.isAnonymous do
          prefs := prefs.insert cur.toString
          cur := cur.getPrefix
      for n in ownRefs do
        let mut cur := n.getPrefix
        while !cur.isAnonymous do
          prefs := prefs.insert cur.toString
          cur := cur.getPrefix
      let modName := f
      lines := lines.push (modName ++ "\t" ++ " ".intercalate comps.toList ++ "\t" ++ " ".intercalate prefs.toList)
    IO.FS.writeFile out ("\n".intercalate lines.toList ++ "\n")
    return 0
  | _ => IO.eprintln "usage: UsedComps OUT.tsv A.olean ..."; return 2
