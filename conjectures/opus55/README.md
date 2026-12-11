# The Opus 5.5 Hypothesis
### A Riemann-hypothesis-type law for trees: exactly how many zeros leave the line

*Informal name chosen at the repository owner's request; it builds on the spider work in `../spiders/`.
Status: conjecture with exact-computational evidence on held-out ranges and a heuristic derivation;
**not proved**, not reviewed by a human mathematician.*

---

## 1. The idea in one paragraph

The Riemann hypothesis says that all non-trivial zeros of the zeta function lie on one line. For a
polynomial with positive coefficients the analogous "RH" is: **all zeros are real**. For the
independence polynomial I(T;x) of a tree T (I(T;x) = sum over independent vertex sets S of x^|S|) this
RH holds for paths (Chudnovsky-Seymour: claw-free graphs) and fails already for the claw K_{1,3}; *which
trees satisfy it* is an open problem (Galvin-Hilyard, Problem 6.1). The Opus 5.5 Hypothesis does not
just say *whether* RH holds for the next family -- spiders with three legs -- but predicts **exactly how
many zeros are pushed off the real line** in the worst case: an explicit integer beta(a,b), computed
from the zeros of the path polynomials of the two shorter legs. Like the Riemann-von Mangoldt formula
(where zero counting is governed by the argument S(T) = arg zeta(1/2 + iT) / pi), the count comes from the
winding of a single explicit complex function.

## 2. Definitions

* S(a,b,c): the spider (tree) with a centre and three legs that are paths on a, b, c vertices.
* F_m(x) = I(P_m; x), the path polynomials: F_{-1} = F_0 = 1, F_m = F_{m-1} + x F_{m-2}. Their zeros are
  classical and all real:  x_{m,j} = -1 / (4 cos^2(j pi / (m+2))),  j = 1, ..., floor((m+1)/2).
* R_m(x) = F_{m-1}(x) / F_m(x).
* **RH-defect** delta(T) = (number of non-real zeros of I(T;x), with multiplicity) / 2.
  delta(T) = 0 exactly when I(T;x) "satisfies RH" (is real-rooted).
* **Crossing number** of two legs a, b:

      beta(a,b) =  #{ zeros z of F_a, not zeros of F_b, with R_b(z) < 0 }
                +  #{ zeros z of F_b, not zeros of F_a, with R_a(z) < 0 }
                +  #{ common zeros of F_a and F_b }.

  It is a finite, exact integer computation: at the angle t*pi (x = -1/(4cos^2(t pi))) the sign of F_k is the
  sign of sin((k+2) pi t), and the zeros of F_m sit at the rational angles t = j/(m+2). See `beta.py`.

  Example: beta(1,7) = 2. F_7 has zeros at angles 1/9, 2/9, 3/9, 4/9; F_1 = 1+x has its only zero at angle
  1/3 = 3/9 (a common zero: +1). At t = 4/9 the leaf ratio R_1 = 1/(1+x) is negative (+1); at 1/9, 2/9 it is positive.

## 3. The hypothesis

> **Opus 5.5 Hypothesis.** For all a, b >= 1:
>
> **(i) upper bound:** for every c >= 1, the spider S(a,b,c) has at most beta(a,b) pairs of non-real
> independence zeros:  delta(S(a,b,c)) <= beta(a,b);
>
> **(ii) sharpness:** the bound is attained:  max over c of delta(S(a,b,c)) = beta(a,b).

Strong form suggested by the data: delta(S(a,b,c)) <= min{ beta(a,b), beta(a,c), beta(b,c) } (every pair of
legs gives a bound).

### Consequences (each of them was found separately before the hypothesis unified them)

1. **RH for every third leg.** S(a,b,c) is real-rooted for every c **iff beta(a,b) = 0**. The zero set of beta
   among pairs a < b <= 400 is exactly {b = a+1} together with the sporadic pairs **(2,4), (2,7), (4,8)**. This is
   the earlier Conjecture 2, which had been found independently by a brute-force search over all pairs up to
   100 (`../spiders/data/universal_q100_r250.jsonl`). The case b = a+1 is the proved Theorem 1 (`../spiders/README.md`),
   consistent with beta(a, a+1) = 0: at a zero of F_{a+1} one has x R_a(x) = -1, so R_a > 0 there.
2. **Leaf law.** Attach one leaf to a path, at a vertex with b path vertices on its shorter side. The RH-defect is
   at most, and for suitable c equal to,

       beta(1,b) = #{zeros of I(P_b; x) in (-inf, -1]} = floor((b+5)/6) - [b = 2 mod 6],

   i.e. exactly the zeros of the short side lying beyond the zero -1 of the leaf's own polynomial 1+x
   (identity checked for b <= 3000). A single leaf can push a positive proportion of the zeros off the line.
3. **Equal legs.** beta(a,a) = ceil(a/2) = deg I(P_a): with two equal legs, the worst case loses one pair per
   zero of the leg polynomial (checked a <= 3000).

## 4. Why it should be true (heuristic, not a proof)

With x = -1/(4cos^2 phi) and F_m = sin((m+2)phi) / (sin(2phi) (2cos phi)^m), the independence polynomial of
S(a,b,c) is, up to a positive factor, Im[ e^{i c phi} W(phi) ] with W(phi) = 4 e^{i phi} (A e^{i phi} - B), where
A has the sign of F_a F_b and B the sign of F_{a-1} F_{b-1}. The real zeros below -1/4 are the solutions of
c*phi + arg W(phi) = 0 (mod pi), so for a long third leg c the defect is governed by the **winding of W** -- the
analogue of the S(T) term in the Riemann-von Mangoldt formula. (Real zeros in [-1/4, 0), where this substitution
does not apply, are not covered by this sketch.) The curve A e^{i phi} - B crosses the real axis exactly at the
zeros of F_a F_b. A crossing is counter-clockwise ("good") iff the *other* leg's ratio R is
positive there (one uses that sign(F_a(z+) F_{a-1}(z)) = +1 at every zero z of F_a, by interlacing). A common
zero is a tangency. Each clockwise crossing or tangency costs one pair of real zeros as c grows, which gives
beta(a,b). What is *not* derived: that the bound holds for every c (not only asymptotically), and the
boundary/parity effects that make delta oscillate between beta - 1 and beta for large c.

## 5. Evidence (all exact: python-flint/Arb certified root isolation)

| test | range | result |
|---|---|---|
| max over c of delta vs beta | a <= 12, b <= 24, c <= 60 (222 pairs) | identical in all 222 pairs (`defect_spiders.py` vs `beta.py`) |
| held-out (i), strong form, (ii) | a <= 10, b <= 30, c <= 3b+20: 14,325 polynomials | 0 violations of (i), 0 of the strong form, max = beta in all 255 pairs (`verify_beta.py`) |
| held-out run 2 | a <= 20, 11 <= b <= 40, b <= c <= 2b+20: 555 pairs, 26,340 polynomials | 0 violations of (i) or the strong form; max = beta in 553 pairs. The other two, (20,34) and (20,38), first reach beta at c = 91 and c = 99, just past the tested range (`sharp_check.py`, c <= 200, still 0 violations) |
| held-out run 3 | a <= 5, 31 <= b <= 60, b <= c <= 2b+30 | was still running when this was written; the partial output is in `data/` (see the end of section 7) |
| zero set of beta (consequence 1) | a < b <= 400 | only b = a+1 and (2,4), (2,7), (4,8); the brute-force search (b <= 100, c <= 250) found exactly the same pairs |
| identities 2 and 3 | <= 3000 | hold |
| leaf law, all c | b <= 30, c <= 120 | delta <= beta(1,b) always; attained (`leaf_law.py`) |

## 6. How this builds on what exists

* **Riemann hypothesis / Riemann-von Mangoldt**: the shape of the statement (zeros on a line; zero counting by an
  argument/winding term) is borrowed from there.
* **Chudnovsky-Seymour** (claw-free graphs are real-rooted): supplies the real zeros of the path "bricks" F_m.
* **Galvin-Hilyard, Problem 6.1** (characterise real-rooted trees): the hypothesis answers it for the "every third
  leg" question in the 3-leg family and quantifies the failure everywhere else.
* **Zhang-Tu 2026** (all spiders are stable, i.e. zeros in Re z < 0) and **Bencs 2017** (stable-path trees): the
  hypothesis is a sharper, quantitative statement for 3-leg spiders: at most beta(a,b) zero pairs leave the real axis.
* **Alavi-Malde-Schwenk-Erdos** (unimodality of independence sequences of trees, open since 1987): the hypothesis
  says 3-leg spiders are "almost real-rooted"; no implication for unimodality is claimed.
* **This repository**: Theorem 1 and Conjectures 2-3 of `../spiders/README.md` become special cases; the write-up
  follows the "reporting card" idea of `../../research/agentic-math/open-problems.md` (P3 auditable novelty, P6).

Literature caveat: the novelty check is the one recorded in `../spiders/README.md`: web searches plus web-fetch
summaries of three papers (Galvin-Hilyard, Bencs, Zhang-Tu), not the papers themselves. No formula of this kind
turned up there, which is weak evidence of novelty, not proof of it.

## 7. Status, what would refute it, next steps

* Status: E2 in the labels of `../METHOD.md` (held-out ranges, certified root isolation; the zero set of beta agrees
  with an independent brute-force search). The case b = a+1 has a written proof (Theorem 1, E3: not yet checked by
  anyone else). Everything else is conjectural.
* Range caveat: sharpness (ii) can only be confirmed, never refuted, by a finite c-range; two pairs needed c a
  little above 2b+20. The data suggest that the first c attaining beta can grow with a and b.
* Refutation: one triple (a,b,c) with delta(S(a,b,c)) > beta(a,b), or a pair (a,b) whose maximum over all c is
  smaller than beta(a,b).
* Next steps: (1) turn the winding heuristic into a proof (the counting argument of Theorem 1 is the model);
  (2) prove that beta(a,b) = 0 only for b = a+1 and the three sporadic pairs (an elementary statement about
  rational angles); (3) the natural extension to spiders with m legs and to general trees: is the defect bounded
  by a sum of pairwise crossing numbers at each branch vertex?

Reproduce: `python3 beta.py`, `python3 defect_spiders.py 12 24 60`, `python3 verify_beta.py 10 1 30 3 20 out.jsonl`,
`python3 leaf_law.py 30 120`, `python3 sharp_check.py 20 34 89 200`, `python3 defect_trees.py 3 16 out.jsonl`
(requires python-flint, and nauty for the last one). `defect_infinity.py` checks the leaf-law identity and the large-c
behaviour; its floating-ball cross-check of the zero at x = -1 can print False, and the exact integer count it also
prints is the authoritative one. Data: `data/verify_*.jsonl` (one line per pair (a,b)), `data/defect_trees_n3_16.jsonl`.

**Held-out run 3 (a <= 5, 31 <= b <= 60, b <= c <= 2b+30), status at the time of this commit:** 80 of 150 pairs done,
6,020 polynomials, 0 violations of (i) or the strong form, max = beta in all 80 pairs
(`data/verify_a5_b31-60_c2b+30.partial.jsonl`).
