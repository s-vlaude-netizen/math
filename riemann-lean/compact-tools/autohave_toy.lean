-- Toy test for autohave.py / havescan.py / libhave.py.  Run `./lk env lean --json autohave_toy.lean` (the project, with Mathlib): the three examples at lines 5, 6, 7 each give an
-- `information` message "HIT <tactic>" with that line number in `pos.line`, the false statement at line 8 gives none.  Lean's text output (no --json) prints the same messages WITHOUT a position:
-- that is why the first versions of these scripts never saw a hit (COMPACT_LOG_ROUND2.md section 5).
import Mathlib.Tactic.Ring
example (a b : ℕ) (h : a < b) : a + 1 ≤ b := by first | (omega; trace "HIT omega") | (simp; done; trace "HIT simp")
example (a b : ℕ) : a + b = b + a := by first | (omega; trace "HIT omega") | (simp; done; trace "HIT simp")
example (a b : ℝ) : (a + b)^2 = a^2 + 2*a*b + b^2 := by first | (omega; trace "HIT omega") | (simp; done; trace "HIT simp") | (ring1; trace "HIT ring")
example (a b : ℝ) : (a + b)^2 = a^2 + b^2 := by first | (omega; trace "HIT omega") | (simp; done; trace "HIT simp") | (ring1; trace "HIT ring") | (aesop; trace "HIT aesop")
