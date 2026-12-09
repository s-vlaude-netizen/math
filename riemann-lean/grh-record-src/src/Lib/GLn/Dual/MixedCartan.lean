import Lib.Adelic.CuspForms.DeltaForms
import Lib.GLn.Branching.Branching
open Finset Matrix Kronecker Fintype PolyRep MatMul
variable {Φ} (n) [Fintype Φ] [Fintype n] (kp km l : Φ → ℕ → ℕ)
abbrev mixedWeight τ i := kp τ i + km τ (card n - i)
structure PolyRep.MixedCartanEmbedding where
  matrix : Matrix (WeylIndex n kp × WeylIndex n km) (WeylIndex n l) ℤ
  hasLeftInv : HasLeftInv matrix
  gram_eq : matrixᵀ * weylGram n kp ⊗ₖ weylGram n km * matrix = weylGram _ _
  top R [Field R] [CharZero R] : let v {κ} p := weylEval (R := R) _ κ (permArray fun _ a ↦
      p (equivFin n a))
    matrix.map (↑) *ᵥ v Fin.val = (vecMulVec (v (·.rev)) (v Fin.val)).vec
  intertwines {R} [Field R] [CharZero R] (g : Φ → GL n R) v :
    matrix.map (↑) *ᵥ weylRep l (-∑ i ∈ Ico 1 (card n),
    km · i) g *ᵥ v = schur kp (g ·) ⊗ₖ schur _ (fun τ ↦ (g τ)⁻¹.1ᵀ) *ᵥ matrix.map (↑) *ᵥ v
lemma nonempty_mixedCartanEmbedding :
  Nonempty (MixedCartanEmbedding n kp km (mixedWeight n kp km)) := by
  obtain ⟨J, J', _⟩ := exists_dual_isometry (κ := km) (rowPos n) _ rfl (by tauto)
  let K R [CommRing R] := mulLinearMap R (kronecker (diagonal 1) (J.map (↑))) (comulMatrix R _ kp _)
  have _ R [CommRing R] : (K ℤ).map (↑) = K R := by aesop (add simp mul_apply)
  refine ⟨.mk (l := _ + _) (K ℤ) (hasLeftInv_comulMatrix.imp' (mulLinearMap ℤ · (1 ⊗ₖ J')) ?_)
    (.trans ?_ (comulMatrix_isometry_and_equivariant 1).1) ?_ ?_⟩ <;> simp_all [K, weylRep,
    ← (_ ⊗ₖ _).mul_assoc, ← mul_kronecker_mul, ← comulMatrix_isometry_and_equivariant,
  ← kroneckerMap_transpose, kronecker_smul, funext @Int.cast_id, cm_mulVec_weylEval,
    ← mulVec_mulVec (weylEval _ _ _)]
noncomputable def mixedCartan := (nonempty_mixedCartanEmbedding n kp km).some
