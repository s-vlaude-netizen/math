import Lean
/-!
SemiSites.lean -- list every `;` token of Lean files together with the column of the block it separates, and a fingerprint of every command's
syntax tree that ignores separators.

  ./lk env lean --run /absolute/path/SemiSites.lean [--full] [--canon] /abs/File1.lean /abs/File2.lean ...

Each file is parsed the way Lean does: the header's imports are loaded, then the commands are parsed one by one.  Only the commands that can change what
the following commands parse as (`open`, `namespace`, `section`, `end`, `export`, `set_option`, `universe`, notations, macros, `syntax`, and `in` wrappers
around those) are elaborated; the declarations are parsed but not elaborated, which is what makes this fast (`--full` elaborates everything, as a cross-check).

Output, tab separated, one line per item:

    F  FILE                                   start of a file
    S  LINE COL SEQLINE SEQCOL KIND           a `;` atom inside a tactic, conv or do block
    U  LINE COL                               a `;` atom that no rule classified (term-level `have`/`let`/`show` bodies, for example)
    C  STARTLINE HASH                         (with --canon) the fingerprint of one command's syntax tree, separators (`;`) left out
    E  FILE MESSAGE                           the file could not be processed
    D  FILE                                   end of a file

LINE (1-based) and COL (0-based, in code points) are those of the `;`.  SEQLINE and SEQCOL are those of the first item of the sequence the `;` separates.
Lean's `sepByIndent` accepts a line break instead of a `;` exactly when the next item starts in the column of the first one; so a `;` can be replaced by a
line break plus SEQCOL spaces.  `semisplit.py` makes the edits and compares the fingerprints of the original and of the edited file command by command:
equal fingerprints mean that the two files parse to the same syntax trees apart from the separators.
-/
open Lean Elab Frontend Parser

def stateKinds : List String :=
  ["namespace", "section", "end", "open", "export", "set_option", "universe", "notation", "mixfix", "macro", "macro_rules",
   "syntax", "syntaxAbbrev", "syntaxCat", "elab", "elab_rules"]

/-- the commands that change what later commands parse as: they are elaborated even without `--full` -/
partial def isStateCmd (stx : Syntax) : Bool :=
  let k := stx.getKind
  if k == `Lean.Parser.Command.in then
    -- `cmd1 in cmd2`: the second command decides (the first one only sets a scope for it)
    isStateCmd stx[2]
  else
    match k with
    | .str p s => (p == `Lean.Parser.Command && stateKinds.contains s) || s == "notation3" || s == "declare_syntax_cat"
    | _ => false

structure Site where
  line : Nat
  col : Nat
  seqLine : Int
  seqCol : Int
  kind : Name

def posOf (fm : FileMap) (s : Syntax) : Option Position := s.getPos?.map fm.toPosition

def lineCol (p : Option Position) : Int × Int :=
  match p with
  | some q => ((q.line : Int), (q.column : Int))
  | none => (-1, -1)

def isSemi (s : Syntax) : Bool := s.isAtom && s.getAtomVal == ";"

/-- the odd-indexed children of a `sepBy` result are separators: a `;` or an empty node (a line break) -/
def isSepList (args : Array Syntax) : Bool :=
  args.size ≥ 3 && args.size % 2 == 1 &&
    (List.range (args.size / 2)).all fun i =>
      let a := args[2 * i + 1]!
      isSemi a || (a.isOfKind nullKind && a.getNumArgs == 0)

partial def walk (fm : FileMap) (out : IO.Ref (Array Site)) (parent : Name) (stx : Syntax) : IO Unit := do
  match stx with
  | .node _ k args =>
    -- (A) `item (sep item)*` with a `;` among the separators: tactic, conv and similar blocks
    if k == nullKind && isSepList args then
      let (sl, sc) := lineCol (posOf fm args[0]!)
      let mut i := 1
      while i < args.size do
        let a := args[i]!
        if isSemi a then
          if let some p := posOf fm a then
            out.modify (·.push { line := p.line, col := p.column, seqLine := sl, seqCol := sc, kind := parent })
        i := i + 2
    -- (B) `doSeqItem`: `doElem (";")?`; the block is the parent's list of do items
    if k == nullKind && args.size ≥ 1 && args.all (·.isOfKind `Lean.Parser.Term.doSeqItem) then
      let (sl, sc) := lineCol (posOf fm args[0]!)
      for it in args do
        for b in (it.getArg 1).getArgs do
          if isSemi b then
            if let some p := posOf fm b then
              out.modify (·.push { line := p.line, col := p.column, seqLine := sl, seqCol := sc, kind := `doSeq })
    for a in args do
      walk fm out k a
  | _ => pure ()

/-- all `;` atoms of a tree, to find the ones that no rule above classified -/
partial def allSemis (fm : FileMap) (stx : Syntax) (acc : Array (Nat × Nat)) : Array (Nat × Nat) :=
  match stx with
  | .node _ _ args => args.foldl (fun a s => allSemis fm s a) acc
  | .atom _ ";" =>
    match posOf fm stx with
    | some p => acc.push (p.line, p.column)
    | none => acc
  | _ => acc

/-- a string that identifies a syntax tree without positions and without the separators of `sepByIndent` and `doSeqItem` -/
partial def canon (stx : Syntax) : String :=
  match stx with
  | .missing => "?"
  | .atom _ v => v
  | .ident _ _ n _ => n.toString
  | .node _ k args =>
    if k == `Lean.Parser.Term.doSeqItem then
      "(doItem " ++ canon args[0]! ++ ")"
    else if k == nullKind && isSepList args then
      "(sep " ++ " ".intercalate ((List.range ((args.size + 1) / 2)).map fun i => canon args[2 * i]!) ++ ")"
    else
      "(" ++ k.toString ++ " " ++ " ".intercalate (args.toList.map canon) ++ ")"

partial def loop (full : Bool) : FrontendM Unit := do
  updateCmdPos
  let cmdState ← getCommandState
  let ictx ← getInputContext
  let pstate ← getParserState
  let scope := cmdState.scopes.head!
  let pmctx : ParserModuleContext :=
    { env := cmdState.env, options := scope.opts, currNamespace := scope.currNamespace, openDecls := scope.openDecls }
  let (cmd, ps, messages) := Parser.parseCommand ictx pmctx pstate cmdState.messages
  modify fun s => { s with commands := s.commands.push cmd }
  setParserState ps
  setMessages messages
  if full || isStateCmd cmd then
    elabCommandAtFrontend cmd
  unless Parser.isTerminalCommand cmd do
    loop full

def processFile (path : String) (full canonOut : Bool) : IO Unit := do
  let input ← IO.FS.readFile path
  let inputCtx := Parser.mkInputContext input path
  let (header, parserState, messages) ← Parser.parseHeader inputCtx
  let (env, messages) ← processHeader header {} messages inputCtx
  for m in messages.toList do
    if m.severity == .error then throw (IO.userError s!"header: {← m.toString}")
  let cmdState := Command.mkState env messages {}
  let st : Frontend.State := { commandState := cmdState, parserState, cmdPos := parserState.pos }
  let (_, s) ← ((loop full).run { inputCtx }).run st
  let out ← IO.mkRef (#[] : Array Site)
  let fm := inputCtx.fileMap
  let mut found : Array (Nat × Nat) := #[]
  for c in s.commands do
    walk fm out .anonymous c
    found := allSemis fm c found
  let sites ← out.get
  IO.println s!"F\t{path}"
  for x in sites do
    IO.println s!"S\t{x.line}\t{x.col}\t{x.seqLine}\t{x.seqCol}\t{x.kind}"
  let classified := sites.map fun x => (x.line, x.col)
  for (l, c) in found do
    unless classified.contains (l, c) do
      IO.println s!"U\t{l}\t{c}"
  if canonOut then
    for c in s.commands do
      let l := (posOf fm c).map (·.line) |>.getD 0
      IO.println s!"C\t{l}\t{hash (canon c)}"
  IO.println s!"D\t{path}"

unsafe def main (args : List String) : IO UInt32 := do
  enableInitializersExecution
  let full := args.contains "--full"
  let canonOut := args.contains "--canon"
  let files := args.filter (fun a => !a.startsWith "--")
  for path in files do
    try
      processFile path full canonOut
    catch e =>
      IO.println s!"E\t{path}\t{e}"
  return 0
