/-
Statement.lean: the formal statement of the problem behind `L4_PROOF.md` (LEAN_PLAN.md, part B.1), for Mathlib's `SimpleGraph`, and its link to the statement in formal-conjectures.
The two target theorems `L4_le_7` and `L4_not_le_5` are NOT proved (`sorry`); the link theorems at the end are proved.

L(k) is the smallest ℓ such that every k-colouring of the edges of K_(2^k+1) contains a monochromatic odd cycle of length at most ℓ.  (Erdős problem 609; in formal-conjectures,
FormalConjectures/ErdosProblems/609.lean, the function is called `f`.)
  * `Colouring n k`: a colour (< k) for every unordered pair of vertices of `Fin n` (the values on the diagonal pairs `s(v, v)` are never used);
  * `Colouring.cls χ c`: the graph of the edges of colour c;
  * `Colouring.HasMonoOddCycle χ ℓ`: some colour class has a cycle (`Walk.IsCycle`: no repeated edge or vertex except the endpoints, not nil) of odd length ≤ ℓ;
  * `LeBound k ℓ`: L(k) ≤ ℓ.
Targets: `L4_le_7 : LeBound 4 7` (the computer-assisted upper bound L(4) ≤ 7) and `L4_not_le_5 : ¬ LeBound 4 5` (the lower bound: the explicit colouring `results/k17_4colours_no_mono_C3_C5.txt`), together L(4) = 7.

Comparison with formal-conjectures (done by reading on 2026-12-04, and machine-checked below): at the end of this file the definitions `cycleLengths`, `oddCycleLengths`, `monochromaticGraph`, `MonochromaticHasOddCycleLe` and `f`
are COPIED verbatim from https://github.com/google-deepmind/formal-conjectures at commit 9eff2f0c9a99a20a3509096edee655025c1c44f1 (that repository pins Lean/Mathlib v4.33.1; this file is compiled with v4.36.0; nothing is imported from it,
so a later change there is not noticed), and `f4_eq_7_iff : FC.f 4 = 7 ↔ LeBound 4 7 ∧ ¬ LeBound 4 5` is proved.  So L(4) = 7 in the sense of formal-conjectures follows from the two `sorry` theorems.
Not compared: whether the formal-conjectures definition itself says what Erdős meant (that is their review, not this file's).
-/
import Mathlib.Combinatorics.SimpleGraph.Paths
import Mathlib.Order.Lattice.Nat

open SimpleGraph

namespace Erdos609

/-- a k-colouring of the edges of the complete graph on `Fin n` -/
abbrev Colouring (n k : ℕ) := Sym2 (Fin n) → Fin k

/-- the graph of the edges of colour `c` -/
def Colouring.cls {n k : ℕ} (χ : Colouring n k) (c : Fin k) : SimpleGraph (Fin n) :=
  SimpleGraph.fromRel fun u v => χ s(u, v) = c

/-- `χ` has a monochromatic odd cycle of length at most `ℓ` -/
def Colouring.HasMonoOddCycle {n k : ℕ} (χ : Colouring n k) (ℓ : ℕ) : Prop :=
  ∃ (c : Fin k) (v : Fin n) (p : (χ.cls c).Walk v v), p.IsCycle ∧ Odd p.length ∧ p.length ≤ ℓ

/-- `L k ≤ ℓ`: every k-colouring of the edges of `K_(2^k+1)` has a monochromatic odd cycle of length at most `ℓ` -/
def LeBound (k ℓ : ℕ) : Prop := ∀ χ : Colouring (2 ^ k + 1) k, χ.HasMonoOddCycle ℓ

/-- NOT PROVED: the upper bound L(4) ≤ 7 (the chain of `L4_PROOF.md`) -/
theorem L4_le_7 : LeBound 4 7 := by
  sorry

/-- NOT PROVED: the lower bound L(4) ≥ 7, i.e. there is a 4-colouring of the edges of K_17 without a monochromatic odd cycle of length ≤ 5 -/
theorem L4_not_le_5 : ¬ LeBound 4 5 := by
  sorry

end Erdos609

/-! ## Link to formal-conjectures (see the header) -/

namespace SimpleGraph
/-- copied from formal-conjectures (`Circumference.lean`) -/
def cycleLengths {α : Type*} (G : SimpleGraph α) : Set ℕ :=
  {m | ∃ (a : α) (w : G.Walk a a), w.IsCycle ∧ w.length = m}

/-- copied from formal-conjectures (`Circumference.lean`) -/
def oddCycleLengths {α : Type*} (G : SimpleGraph α) : Set ℕ :=
  {m ∈ G.cycleLengths | Odd m}
end SimpleGraph

namespace FC

/-- copied from formal-conjectures (`ErdosProblems/609.lean`) -/
def monochromaticGraph {V : Type*} {n : ℕ} (c : Sym2 V → Fin n) (i : Fin n) : SimpleGraph V :=
  SimpleGraph.fromRel (fun u v ↦ c s(u, v) = i)

/-- copied from formal-conjectures (`ErdosProblems/609.lean`) -/
def MonochromaticHasOddCycleLe (n : ℕ) (m : ℕ) (c : Sym2 (Fin (2 ^ n + 1)) → Fin n) : Prop :=
  ∃ (i : Fin n) (l : ℕ), l ∈ (monochromaticGraph c i).oddCycleLengths ∧ l ≤ m

/-- copied from formal-conjectures (`ErdosProblems/609.lean`) -/
noncomputable def f (n : ℕ) : ℕ :=
  sInf {m : ℕ | ∀ (c : Sym2 (Fin (2 ^ n + 1)) → Fin n), MonochromaticHasOddCycleLe n m c}

end FC

namespace Erdos609

/-- the set of the bounds `m` for which every colouring has a monochromatic odd cycle of length ≤ m: `FC.f n` is its infimum -/
abbrev Bounds (n : ℕ) : Set ℕ := {m : ℕ | ∀ (c : Sym2 (Fin (2 ^ n + 1)) → Fin n), FC.MonochromaticHasOddCycleLe n m c}

theorem f_eq (n : ℕ) : FC.f n = sInf (Bounds n) := rfl

theorem hasMono_iff (n m : ℕ) (c : Sym2 (Fin (2 ^ n + 1)) → Fin n) :
    FC.MonochromaticHasOddCycleLe n m c ↔ Colouring.HasMonoOddCycle c m := by
  constructor
  · rintro ⟨i, l, ⟨⟨a, w, hw, rfl⟩, hodd⟩, hle⟩
    exact ⟨i, a, w, hw, hodd, hle⟩
  · rintro ⟨i, a, w, hw, hodd, hle⟩
    exact ⟨i, w.length, ⟨⟨a, w, hw, rfl⟩, hodd⟩, hle⟩

theorem leBound_iff (n m : ℕ) : LeBound n m ↔ m ∈ Bounds n := by
  constructor
  · intro h c
    exact (hasMono_iff n m c).2 (h c)
  · intro h c
    exact (hasMono_iff n m c).1 (h c)

/-- `Bounds n` is closed upwards -/
theorem mono_up (n : ℕ) {m m' : ℕ} (h : m ≤ m') (hm : m ∈ Bounds n) : m' ∈ Bounds n := by
  intro c
  obtain ⟨i, l, hl, hle⟩ := hm c
  exact ⟨i, l, hl, hle.trans h⟩

/-- a monochromatic odd cycle of length ≤ 6 has length ≤ 5 (lengths are odd) -/
theorem six_to_five (n : ℕ) (hm : 6 ∈ Bounds n) : 5 ∈ Bounds n := by
  intro c
  obtain ⟨i, l, hl, hle⟩ := hm c
  have hodd : l % 2 = 1 := Nat.odd_iff.mp hl.2
  exact ⟨i, l, hl, by omega⟩

/-- L(4) = 7 in the sense of formal-conjectures (`FC.f 4 = 7`) is exactly `LeBound 4 7 ∧ ¬ LeBound 4 5` -/
theorem f4_eq_7_iff : FC.f 4 = 7 ↔ (LeBound 4 7 ∧ ¬ LeBound 4 5) := by
  rw [f_eq, leBound_iff, leBound_iff]
  constructor
  · intro h
    have hne : (Bounds 4).Nonempty := by
      by_contra hne
      rw [Set.not_nonempty_iff_eq_empty] at hne
      rw [hne, Nat.sInf_empty] at h
      omega
    refine ⟨?_, ?_⟩
    · have := Nat.sInf_mem hne
      rwa [h] at this
    · intro h5
      have := Nat.sInf_le h5
      omega
  · rintro ⟨h7, h5⟩
    have hmem : sInf (Bounds 4) ∈ Bounds 4 := Nat.sInf_mem ⟨7, h7⟩
    have hle : sInf (Bounds 4) ≤ 7 := Nat.sInf_le h7
    by_contra hne7
    have hlt : sInf (Bounds 4) ≤ 6 := by omega
    exact h5 (six_to_five 4 (mono_up 4 hlt hmem))

end Erdos609
