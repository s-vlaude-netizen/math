/-
Pullback.lean: step 3b of the chain of `L4_PROOF.md`, checked by the Lean kernel (`decide +kernel`; no SAT solver, no Python, no `native_decide`).

Claim of step 3b: for every composition (a_0, ..., a_8) of 17 into 9 positive parts (a_i = number of vertices with label i in a labelling of the 17 vertices by the 9 vertices of the cycle C_9 that uses all labels), the number of
pairs of vertices with adjacent labels, `pb a = a_0 a_1 + a_1 a_2 + ... + a_7 a_8 + a_8 a_0`, is at most 41 (and 41 is attained).

`go bound k r f p acc` enumerates the compositions: `k` parts are still to be chosen, `r` is the sum that remains for them, `f` is the first part, `p` the previous part, `acc` the sum of the products of
consecutive parts so far; when all parts are chosen (`k = 0`) the leaf counts only if the whole sum was used (`r = 0`), and then `acc + p * f` (the closing product a_8 a_0) is compared with `bound`.
`pb_le_41` says that every leaf is <= 41, `pb_not_le_40` that some leaf is not <= 40.

What this does not show: that `go` is the intended enumeration (it is a short recursion, read it), and the mathematical step that the pullback has `pb a` edges (that is in `L4_PROOF.md`).
The case list of step 6 (the 21 profiles) is NOT checked here: an enumeration with lists (`comps`) ran out of memory in the kernel (more than 7 GB); that step is still checked only by independent Python code (`check_profiles.py`).
-/
namespace Erdos609

def go (bound : Nat) : Nat → Nat → Nat → Nat → Nat → Bool
  | 0, r, f, p, acc => r != 0 || decide (acc + p * f ≤ bound)
  | k + 1, r, f, p, acc => (List.range r).all fun a => go bound k (r - (a + 1)) f (a + 1) (acc + p * (a + 1))

/-- all compositions of 17 into 9 positive parts: the first part is `f + 1` with `f < 9`, 8 parts remain -/
def allLe (bound : Nat) : Bool := (List.range 9).all fun f => go bound 8 (17 - (f + 1)) (f + 1) (f + 1) 0

/-- step 3b: every labelling that uses all 9 labels has at most 41 pairs with adjacent labels -/
theorem pb_le_41 : allLe 41 = true := by decide +kernel

/-- the bound 41 is attained (so it is the maximum) -/
theorem pb_not_le_40 : allLe 40 = false := by decide +kernel

end Erdos609
