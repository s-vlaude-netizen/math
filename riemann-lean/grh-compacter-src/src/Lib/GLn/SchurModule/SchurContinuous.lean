import Lib.GLn.Branching.Branching
@[fun_prop] lemma continuous_schur {Φ n κ R} [Fintype Φ] [∀ τ, Fintype (n τ)] [CommRing R]
    [TopologicalSpace R] [IsTopologicalRing R] : Continuous (@schur Φ R _ _ n n _ _ κ) :=
  .congr (by simp [Matrix.map, MvPolynomial.eval_eq]; fun_prop) fun g ↦
  funext (PolyRep.genericMatrixAt_map_evalMat g) ▸ (schur_map .refl ..).symm
