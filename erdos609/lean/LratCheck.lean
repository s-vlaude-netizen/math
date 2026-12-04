/-
LratCheck: check an LRAT proof of unsatisfiability of a DIMACS CNF with the formally verified LRAT checker of Lean 4
(the one `bv_decide` uses): `Std.Tactic.BVDecide.LRAT.check`, with `Std.Tactic.BVDecide.LRAT.check_sound : check proof cnf → cnf.Unsat`.

What is trusted when this program prints VERIFIED: the Lean kernel and the compiler/runtime that runs `check` (the checker's correctness is a theorem, `check_sound`),
and the DIMACS parser below (`parseDimacs`, 30 lines: literal i ↦ (i - 1, true), -i ↦ (i - 1, false); the clause with number k in the file has the id k, as in the LRAT format).
The LRAT parser is Lean's own (`LRAT.loadLRATProof`, text or binary); a wrong parse can only make the check fail.

usage: lratcheck FILE.cnf FILE.lrat      (exit code 0 = VERIFIED, 1 = not verified, 2 = input error)
-/
import Std.Tactic.BVDecide.LRAT

open Std.Sat Std.Tactic.BVDecide

/-- DIMACS reader: comment lines `c ...` are skipped, the header `p cnf V C` is required and C is compared with the number of clauses read. -/
def parseDimacs (s : String) : Except String (CNF Nat) := do
  let mut clauses : Array (CNF.Clause Nat) := #[]
  let mut cur : Array (Literal Nat) := #[]
  let mut header : Option (Nat × Nat) := none
  for line in s.splitOn "\n" do
    let toks := ((line.split (fun ch => ch == ' ' || ch == '\t' || ch == '\r')).toList.map (·.toString)).filter (· ≠ "")
    match toks with
    | [] => continue
    | first :: rest =>
      if first.front == 'c' then continue
      if first == "p" then
        match rest with
        | ["cnf", v, c] =>
          match v.toNat?, c.toNat? with
          | some v, some c => header := some (v, c)
          | _, _ => throw s!"bad header: {line}"
        | _ => throw s!"bad header: {line}"
        continue
      for tok in toks do
        match tok.toInt? with
        | none => throw s!"bad token: {tok}"
        | some i =>
          if i == 0 then
            clauses := clauses.push (CNF.Clause.ofLiterals cur.toList)
            cur := #[]
          else
            cur := cur.push (i.natAbs - 1, decide (0 < i))
  if !cur.isEmpty then throw "last clause is not terminated by 0"
  match header with
  | some (_, c) => if c ≠ clauses.size then throw s!"the header announces {c} clauses, {clauses.size} were read"
  | none => throw "no header line"
  return ⟨clauses⟩

def main (args : List String) : IO UInt32 := do
  match args with
  | [cnfFile, lratFile] =>
    let t0 ← IO.monoMsNow
    let text ← IO.FS.readFile cnfFile
    let cnf ← match parseDimacs text with
      | .ok c => pure c
      | .error e => do IO.eprintln s!"CNF error: {e}"; return 2
    let t1 ← IO.monoMsNow
    let proof ← try LRAT.loadLRATProof lratFile catch e => do IO.eprintln s!"LRAT error: {e}"; return 2
    let t2 ← IO.monoMsNow
    let ok := LRAT.check proof cnf
    let t3 ← IO.monoMsNow
    IO.println s!"{cnfFile}: {cnf.clauses.size} clauses; {lratFile}: {proof.size} proof steps; Std.Tactic.BVDecide.LRAT.check: {if ok then "VERIFIED (cnf.Unsat by LRAT.check_sound)" else "NOT VERIFIED"}; read CNF {t1 - t0} ms, read LRAT {t2 - t1} ms, check {t3 - t2} ms"
    return (if ok then 0 else 1)
  | _ =>
    IO.eprintln "usage: lratcheck FILE.cnf FILE.lrat"
    return 2
