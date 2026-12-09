import Lib.Cohomology.Etale.Partitions
open CategoryTheory Preadditive Subfunctor
variable {C} [Category C] {Y W : C ⥤ Type 1} {F n ι} [Fintype ι] (c) (f : ι → (W ⟶ Y))
def relationLocus := mk ({x | Cancels c fun i ↦ f i · x}) fun _ _ ↦ (·.mono fun _ ↦ by simp_all)
lemma relationLocus_sum_eq_zero : freeAb.map (relationLocus c f).ι ≫ ∑ i,
  c i • freeAb.map (f i) = 0 := freeAb.hom_ext fun _ ↦ (sum_app_apply.trans ·.2)
lemma H.sum_map_eq_zero_of_relationLocus (h : IsCohomEquiv F (freeAb.map (relationLocus c f).ι)) x :
  ∑ i, c i • map F (freeAb.map (f i)) n x = 0 := (h n).1
  (by simpa [comp_sum, ← map_comp] using! congr((mapHom ..) $(relationLocus_sum_eq_zero ..) x))
