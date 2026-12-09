import Lib.General.LinearAlgebra.Base
noncomputable section
open CategoryTheory Functor AddCommGrpCat AddMonoidHom Function Abelian Ext FreeAbelianGroup
variable (C) {C'} [Category.{0,1} C] [Category.{0,1} C'] {D T : Type*} [Category* D] [Category* T]
instance : CoeFun (D ⥤ T) fun _ ↦ D → T := ⟨obj⟩
instance {F G : D ⥤ T} : CoeFun (F ⟶ G) fun _ ↦ ∀ A, F A ⟶ G A := ⟨(·.app)⟩
instance {F : D ⥤ _} : CoeFun (Subfunctor F) fun _ ↦ ∀ A, Set (F A) := ⟨(·.obj)⟩
abbrev AbFunctor := C ⥤ AddCommGrpCat.{1}
@[reducible] def HasH := HasExt.{2} (AbFunctor C)
variable {C} {Y E : D ⥤ Type 1} (p : E ⟶ Y) {J : Type 1} (X : J → C ⥤ Type 1)
def cech m := mk ({e : Fin (m + 1) → _ // ∀ i j, p.app · (e i) = p _ (e j)})
  fun f ↦ ↾fun e ↦ ⟨(E.map f <| e.1 ·), by simp; grind⟩
def cech.proj m (j : Fin (m + 1)) : cech p m ⟶ E where app _ := ↾(·.1 j)
def sigma := mk (Σ i, X i ·) fun f ↦ ↾(⟨_, (X _).map f ·.2⟩)
def sigma.ι i : X i ⟶ sigma X where app _ := ↾(⟨i, ·⟩)
variable {Y E W : C ⥤ Type 1} (ι : C ⥤ CommRingCat.{0}) (R) [Ring R] (N F G : AbFunctor C) (n : ℕ)
  (U : Subfunctor Y) (φ : C' ⥤ C) (u : W ⟶ Y) (p : E ⟶ Y)
instance : HasH C := .standard _
abbrev H := Ext N F n
def freeAb : (D ⥤ Type 1) ⥤ D ⥤ Ab.{1} := (whiskeringRight ..) free
def liftCoeff (F : C ⥤ Ab.{0}) : AbFunctor C := F ⋙ uliftFunctor
def reprFunctor := @uliftCoyoneda.{1} C _
abbrev reprBy (A : C) := reprFunctor ⟨A⟩
abbrev reprMap {A B : C} (f : A ⟶ B) := reprFunctor.map f.op
abbrev restrictAlong : (C ⥤ D) ⥤ C' ⥤ D := (whiskeringLeft ..) φ
def H.map {N N'} F (α : N' ⟶ N) n : @H C _ N F n →+ H N' F n := (mk₀ α).precomp F n.zero_add
def H.push {F F'} (β : F ⟶ F') n : H N F n →+ H N F' n := (mk₀ β).postcomp N rfl
def H.pushHom := mk' (@push _ _ N F G · n) (by simp [push, mk₀_add])
class CoeffAction where act : R →+* End F
instance [CoeffAction R F] n : Module R (H N F n) := (ModuleCat.mkOfSMul (.comp
  (.mk' ((extFunctorObj N n).mapEnd F) fun _ _ ↦ End.ext (extFunctorObj N n).map_add)
    CoeffAction.act)).isModule
def IsCohomEquiv {N N'} α := ∀ n, Bijective (@H.map C _ N N' F α n)
structure Comparison (F' : AbFunctor C') where of :: (φ) coeffHom : φ ⋙ F ⟶ F'
abbrev Comparison.id := of (𝟭 C) (𝟙 F)
def Comparison.pull {F F'} (c : Comparison F F') {N : AbFunctor C} {N' : AbFunctor C'} (α :
  N' ⟶ c.φ ⋙ N) n : H N F n →+
  H N' F' n := (H.map _ α n).comp ((H.push _ c.coeffHom n).comp ((restrictAlong _).mapExtAddHom ..))
def toArrowFunctor {T} [Category* T] := (evaluation D T ⋙ mapArrowFunctor ..).flip
def cechFunctor m := toArrowFunctor ⋙ (whiskeringRight C ..) (cech Arrow.leftToRight m)
def fibreProd := mk ({x // u.app · x.1 = p _ x.2})
  fun f ↦ ↾fun x ↦ ⟨(W.map f x.1.1, E.map f x.1.2), by aesop⟩
def fibreProd.fst : fibreProd u p ⟶ W where app _ := ↾(·.1.1)
def fibreProd.snd : fibreProd u p ⟶ E where app _ := ↾(·.1.2)
def pointMap {A} (y : Y A) : reprBy A ⟶ Y := uliftCoyonedaEquiv.symm y
def sigma.desc {ι X} (f : ∀ i : ι, X i ⟶ Y) : sigma X ⟶ Y :=
  ⟨fun A ↦ ↾(f _ A ·.2), by aesop (add simp sigma)⟩
def CategoryTheory.Subfunctor.whisker : Subfunctor (φ ⋙ Y) := ⟨_, fun _ ↦ U.map _⟩
def IsCohomDense := ∀ A y, IsCohomEquiv F (freeAb.map (U.preimage (pointMap (A := A) y)).ι)
def IsIdemQuotient {A B} e π := @ι.map A B π e = 0 ∧ (∀ B' f, @ι.map A B' f e = 0 →
  ∃! g, π ≫ g = f) ∧ Surjective (ι.map π) ∧ RingHom.ker (ι.map π).hom ≤ .span {e}
structure HasPartitions where
  exists_quotient A e : IsIdempotentElem e → e ≠ 1 → ∃ B π, @IsIdemQuotient _ _ ι A B e π
  bijective_prod {A B₁ B₂} π₁ π₂ : Bijective (fun x ↦ (@ι.map A B₁ π₁ x, @ι.map A B₂ π₂ x)) →
    Bijective fun x ↦ (F.map π₁ x, F.map π₂ x)
abbrev IsLocallyEverything := ∀ A y m, Ideal.IsMaximal m → ∃ a ∉ m, ∀ B f, IsUnit (@ι.map A B f a) →
  Y.map f y ∈ U B
def HasZariskiDescent := ∀ ⦃Y U⦄, IsLocallyEverything ι U → @IsCohomDense C _ Y F U
lemma IsLocallyEverything.whisker {ι U} (h : @IsLocallyEverything C _ Y ι U) :
  IsLocallyEverything (φ ⋙ ι) (U.whisker φ) := fun _ ↦ forall₃_imp (by tauto) (h _)
def IsPointwiseSurjective := ∀ A, Surjective (p A)
variable {R φ} {ι : Type} (F : ι → AbFunctor C) {I V V'} [Fintype I]
abbrev freeAbMap {Y Y'} (u : Y' ⟶ φ ⋙ Y) : freeAb Y' ⟶ φ ⋙ freeAb Y := freeAb.map u
def IsComparableRing {A} [Mul A] (f : A → R) :=
  ∀ a b, ∃ e, IsIdempotentElem e ∧ a ∣ f e * b ∧ b ∣ (1 - f e) * a
def Cancels (m : I → ℤ) (v : I → V) := ∑ i, m i • of (v i) = 0
lemma Cancels.mono {m v v'} (h : @Cancels I V _ m v) (H : FactorsThrough v' v) : @Cancels I V' _
    m v' := by simpa [(H.comp_left _).extend_apply] using! congr(lift (extend v (of ∘ v') 0) $h)
def piAbFunctor : AbFunctor C := .mk _ fun f ↦ ofHom (.piMap (F · |>.map f |>.hom))
def piAbFunctor.π i : piAbFunctor F ⟶ F i where app _ := ofHom (Pi.evalAddMonoidHom ..)
abbrev AllBijective {ι} {A B : ι → Type*} (f : ∀ i, A i → B i) := ∀ i, Bijective (f i)
abbrev isoOfAppBijective {C} [Category C] {P T} [∀ X Y, FunLike (P X Y) ..] {F G : C ⥤ D}
  [@ConcreteCategory D _ P T _] [(forget D).ReflectsIsomorphisms] (γ : F ⟶ G) (h : AllBijective (γ
  ·)) := @asIso _ _ _ _ γ (by simpa [γ.isIso_iff_isIso_app, ConcreteCategory.isIso_iff_bijective])
