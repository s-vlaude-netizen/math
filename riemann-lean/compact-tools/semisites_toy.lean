import Lean

theorem t1 (p q : Prop) (hp : p) (hq : q) : p ∧ q := by
  constructor; exact hp; exact hq

theorem t2 (p q : Prop) (hp : p) (hq : q) : p ∧ q := by
  refine ⟨?_, ?_⟩ <;> assumption

theorem t3 : True := by
  try simp; trivial

theorem t4 (p : Prop) (hp : p) : p ∧ p :=
  have h := hp; ⟨h, h⟩

def f (n : Nat) : Nat := Id.run do
  let mut x := n; x := x + 1; return x

example (p : Prop) (hp : p) : p := by
  (have h := hp; exact h)

example : True := by first | (skip; trivial) | trivial

theorem t6 (p q : Prop) (hp : p) (hq : q) : p ∧ q := by
  constructor
  · exact hp; done
  · exact hq

open Nat in
example : True := by skip; trivial

def g (n : Nat) : Nat :=
  let a := n; a + 1

theorem t7 (p : Prop) (hp : p) : p ∧ p :=
  suffices h : p from ⟨h, h⟩; hp

theorem t8 (p q : Prop) (hp : p) (hq : q) : p ∧ q := by
  exact have h := hp; ⟨h, hq⟩
