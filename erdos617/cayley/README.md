# erdos617/cayley — symmetric searches for balanced colourings of K_{r²}

A balanced r-colouring of K_N (N = r²) has every (r+1)-set seeing all r colours ⇔ every colour class has independence number ≤ r.
These programs look for such colourings with a prescribed symmetry. Everything here was written and run in one session (2026-12-03); see `../README.md`
for what was found and `../../HANDOFF.md` for how to resume.

| file | what it does |
|---|---|
| `groups.py` | writes `tables/*.txt`: multiplication tables (first line: order; then the table; identity = 0) of all 14 groups of order 36 |
| `groups_small.py` | writes `tables_sub/*.txt`: all groups of orders 2, 3, 4, 6, 9, 12, 18 |
| `tables_small/` | Z₃², Z₉, Z₂⁴, Z₄², Z₁₆, Z₅², Z₂₅ (validation cases) |
| `cayley_balanced.c` | exhaustive search over **Cayley colourings** (colour of {x,y} = colour of the class {x⁻¹y, y⁻¹x}) of one group. `gcc -O3 -march=native -o cayley_balanced cayley_balanced.c; ./cayley_balanced tables/Z6xZ6.txt 6`. Uses the Caro–Wei/Turán structure (one colour is a subgroup of order r minus the identity, every other colour has degree ≤ 2r−2); prints `complete`/`INCOMPLETE` |
| `run_order36.sh` | runs it on every table in `tables/` |
| `cayley_sat.py` | independent check of the same question by SAT (plain definition, no structure theory): `python cayley_sat.py tables/Z6xZ6.txt 6` |
| `semireg_sat.py` | colourings invariant under a group Γ acting **freely with t = r²/\|Γ\| orbits** (Γ = group table, e.g. `tables_sub/Z12.txt`); \|Γ\| = r² is the Cayley case |
| `verify_balanced.py`, `txt2npy.py` | brute-force verifier of any colouring (all C(N, r+1) subsets); converts `../results/*.txt` to `.npy` |

Python programs need `python-sat` and `numpy` (`python3 -m venv v && v/bin/pip install python-sat numpy`).

Validation that both methods reproduce: balanced Cayley colourings exist on Z₃², Z₂⁴, Z₄², Z₅² and do not on Z₉, Z₁₆, Z₂₅;
`semireg_sat.py` with Γ of order r² reproduces the Cayley answers and finds balanced colourings for small r with smaller Γ (e.g. Z₂², Z₄ for r = 4).
Results for r = 6: none on any group of order 36; none with a semiregular Γ of order 18 (five groups) or Z₁₂.
