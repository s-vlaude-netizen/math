import Lib.DiscreteSeries.CuspKernel.BumpConvolution
open Lean
/-- For every constant of the module BumpConvolution: which `_auto_N` constants occur in its type, and all `_auto_` constants of the module. -/
#eval show CoreM Unit from do
  let env ← getEnv
  let some idx := env.getModuleIdx? `Lib.DiscreteSeries.CuspKernel.BumpConvolution | throwError "no module"
  let mut rows : Array String := #[]
  for (n, ci) in env.constants.map₁.toList do
    if env.getModuleIdxFor? n == some idx then
      let autos := ci.type.getUsedConstants.filter fun c => (c.toString.splitOn "_auto_").length > 1
      rows := rows.push s!"{n}\t{autos}"
  for r in rows.qsort (· < ·) do IO.println r
