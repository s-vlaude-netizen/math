# Which spiders have a real-rooted independence polynomial?

Status of this file: written during the session; numbers marked **[snapshot]** refer to the data
files in `data/` at the time of the last commit (a background scan was still running, see the end).
Evidence labels E0-E4 / K are explained in `../METHOD.md`.

## 1. Setting

* A *spider* S(l_1,...,l_m) is a tree with one centre vertex c such that deleting c leaves paths on
  l_1,...,l_m vertices (the legs). n = 1 + l_1 + ... + l_m.
* I(G;x) = sum over independent sets S of x^|S|. F_k(x) := I(P_k;x), F_{-1} = F_0 = 1,
  F_k = F_{k-1} + x F_{k-2}. For a spider (condition on the centre):

      I(S(l_1..l_m);x) = prod_i F_{l_i}(x)  +  x * prod_i F_{l_i - 1}(x).

* Question (open in general): which trees have all roots of I(T;x) real? (Galvin-Hilyard,
  "The independent set sequence of some families of trees", Problem 6.1, as read from arXiv:1701.02204.)
  Paths, centipedes, "double-pendant" caterpillars (Zhu; Wang-Zhu) and Fibonacci trees (Bencs,
  arXiv:1703.05409) are known to be real-rooted. The claw K_{1,3} is not, so spiders with >= 3 legs are the
  first non-claw-free family.
* **What the literature check found** (web search + web-fetch readings of the three papers above and
  of arXiv:2609.04694, Zhang-Tu, "Stability of independence polynomials of spiders"; these are
  *secondary readings* and should be re-checked against the papers): no classification of
  real-rooted spiders and no statement about 3-leg spiders. Zhang-Tu show only that every root of a
  spider has negative real part ("stable"), which is much weaker.
  Absence of evidence is not evidence of absence: Bencs' stable-path-tree method might already imply
  Theorem 1 below. Nobody has been asked.

## 2. Exact method

For each spider the polynomial is built over Z (python-flint `fmpz_poly`), screened with Newton's
inequalities (necessary for real-rootedness, exact integer arithmetic), and then certified with
Arb root isolation (`complex_roots`; a polynomial is real-rooted iff every returned root, with
multiplicity, has exactly-zero imaginary part). Code: `../probes/spiders/spiders.py` (all spiders of
a given order), `scan3b.py` (3-leg scan, appends one JSON line per (a,b)), `analyze3.py` (summary).
Independent cross-check (E2): `crosscheck_independent.py` enumerates *all trees* with nauty,
keeps those with exactly one branch vertex, and decides real-rootedness with the independent sympy
`real_roots` code; the counts equal the flint-on-partitions counts for every n = 5..13 (table below).
The 3-leg scan beyond n = 13 has no second implementation yet (open to-do).

## 3. Data

All spiders with >= 3 legs (= partitions of n-1 into >= 3 parts), number with real-rooted I, by n
(exact; n <= 13 also by the independent implementation; OEIS search with the 24 terms: 0 results):

    n          :  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28
    count      :  1  1  2  3  5  5  7  7 15 11 13 21 17 15 32 22 25 33 29 33 49 34 33 61
    max #legs  :  3  3  4  3  4  5  4  4  6  4  5  6  5  4  6  5  5  6  6  5  7  5  5  7
    max multiplicity of one leg length: 2 for every n <= 28

    n          : 29 30 31 32 33 34 35 36 37 38 39 40      (computed afterwards, same method)
    count      : 48 41 72 38 45 75 54 50 78 53 65 88
    max #legs  :  5  5  7  6  5  7  6  5  8  5  5  7      (8 legs first at n = 37: S(3,3,4,4,5,5,6,6))
    max multiplicity of one leg length: still 2 for every n <= 40

The list of all real-rooted spiders with >= 4 legs for n <= 28 is `data/spiders_ge4legs_n5_28.tsv`
(222 lines, format `n<TAB>legs` with `l^m` meaning m legs of length l); n = 29..40 in
`data/spiders_ge4legs_n29_40.tsv`.

Real-rooted ones for n <= 13 are listed by `python3 ../probes/spiders/spiders.py 4 13 13`
(e.g. n=7: S(1,2,3), S(1,1,2,2); n=13: 15 of them, among which S(1,1,5,5), S(1,1,2,2,3,3),
S(1,2,2,3,4), S(2,2,4,4)...). Spiders with 4-7 legs occur: S(1,2,3,4) (n=11), S(2,3,4,5) (n=15),
S(1,2,3,4,5) (n=16), S(1,1,2,2,3,3) (n=13), S(1,2,3,4,5,6) (n=22), S(1,2,3,3,4,5,6) (n=25).

For 3 legs, S(a,b,c) with a <= b <= c, the set G(a,b) = {c >= b : S(a,b,c) real-rooted}
(from the exploratory run, c <= 60, printed tables for a <= 6; and the scan **[snapshot: all b <= 11,
c <= 160]**, file `data/scan3_30_160.jsonl`):

* G(1,2) = G(2,3) = G(2,4) = G(2,7) = G(3,4) = G(4,5) = G(4,8) = G(5,6) = G(6,7) = ... = everything >= b.
* G(1,1) = {2,5,10}; G(1,3) = {4,7,9,14}; G(1,4) = {5,8,16}; G(1,6) = {7,10,15,20};
  G(1,9) = {10,13,26}; G(1,10) = {11,14,28}.
* G(2,5) = {6,7,10,13,17,20,30,40}; G(2,10) contains 105 (sporadic large elements exist).

## 4. Theorem 1 (consecutive legs)  --  proof written out below, E3 (needs independent human check)

> For all integers p, r >= 1, the spider S(p, p+1, r) has a real-rooted independence polynomial.

Equivalently: a path on 2p+2 vertices with a pendant path of any length attached at one of its two
middle vertices. Numerical support: every pair (a, a+1, c) and (a, b, b+1) in the scanned range
**[snapshot: a, b <= 11, c <= 160]** is real-rooted (no violation), and the ingredients of the
proof were verified by `check_consecutive_proof.py` for all p <= 14, r <= 40 (identity, degree,
weak alternation, certified real-rootedness).

**Proof.** I(S(p,p+1,r)) = F_p F_{p+1} F_r + x F_{p-1} F_p F_{r-1} = F_p * H, with
H = F_{p+1} F_r + x F_{p-1} F_{r-1}. F_p is real-rooted (roots -1/(4cos^2(j pi/(p+2)))), so it
suffices to show that H has deg H real roots.

*(a) Trigonometric form.* For phi in (0, pi/2) put x = -1/(4cos^2 phi) (a bijection onto x < -1/4).
Then F_m = sin((m+2)phi) / ( sin(2phi) (2cos phi)^m ) for m >= -1 (both sides satisfy
F_m = F_{m-1} + x F_{m-2}; check m = 0, 1). Hence

    H(x) = (2cos phi)^{-(p+r+1)} sin^{-2}(2phi) * h(phi),
    h(phi) = sin((p+3)phi) sin((r+2)phi) - 2cos(phi) sin((p+1)phi) sin((r+1)phi).

Using 2cos(phi) sin((p+1)phi) = sin((p+2)phi) + sin(p phi) and product-to-sum formulas (the terms
cos((p-r+1)phi) cancel), with N := p + r + 3,

    h(phi) = sin(N phi) sin(2 phi) + ( cos(N phi) - cos((r-p+1) phi) ) / 2.

*(b) Weak alternation.* At phi_k = k pi / N (k = 1, ..., K with phi_k < pi/2, i.e. K = ceil(N/2) - 1),
sin(N phi_k) = 0 and cos(N phi_k) = (-1)^k, so

    (-1)^k h(phi_k) = ( 1 - (-1)^k cos((r-p+1) k pi / N) ) / 2  >= 0.

Put x_k = -1/(4cos^2 phi_k); then x_1 > x_2 > ... > x_K, x_1 < -1/4, and (-1)^k H(x_k) >= 0.
Also H(0) = 1 > 0.

*(c) Lemma (weak alternation).* If f is a nonzero real polynomial and y_0 > y_1 > ... > y_m satisfy
(-1)^j f(y_j) >= 0 for all j, then f has at least m real roots in [y_m, y_0] counted with
multiplicity. Proof: let j_1 < ... < j_s be the indices with f(y_j) != 0 (if s = 0, f has m+1
roots). The j_1 points before j_1 and the m - j_s points after j_s are roots. Between consecutive
nonzero indices j_i < j_{i+1}, with gap g = j_{i+1} - j_i, there are g - 1 zero points, and the
number of roots in the open interval has the parity of "signs differ", i.e. of g (the signs at the
ends are (-1)^{j_i} and (-1)^{j_{i+1}}); a number >= g - 1 with the parity of g is >= g. Summing
gives >= j_1 + (j_s - j_1) + (m - j_s) = m. []

*(d) Counting.* Apply the lemma to the points 0 > x_1 > ... > x_K (this gives >= K roots) and, when
needed, to one more point far to the left. The degree of H (using deg F_m = ceil(m/2) and the
leading coefficients of F_m, which are positive) is

    D = floor(N/2)        if (p,r) is not (odd, even),
    D = floor(N/2) - 1    if p is odd and r is even.

K = ceil(N/2) - 1, so for N odd (p + r even) D = K; for N even and p odd, r even D = K; for N even
and p even, r odd D = K + 1: then the sign of H at -infinity is (-1)^D = (-1)^{K+1}, while
(-1)^K H(x_K) >= 0, so adding a point y_{K+1} << 0 with (-1)^{K+1} H(y_{K+1}) > 0 the lemma gives
>= K + 1 = D roots. In all cases H has >= D real roots counted with multiplicity, i.e. all of them. []

(The identity in (a) and the predicted degrees are checked numerically in `check_consecutive_proof.py`.)

## 5. A general formula that explains everything below

The same computation for arbitrary legs (p, q, r) gives, with M = p + q + r + 6 and s_k = sin(k phi),

    4 g(phi) = s_{M-2} + s_{M-4} - s_M - s_{p+q-r} - s_{p+r-q} - s_{q+r-p},

where I(S(p,q,r)) = F_p F_q F_r * (1 + x R) is, up to the positive factor
(2cos phi)^{-(p+q+r)} sin^{-3}(2 phi), equal to g(phi). With s = p+q, d = q-p the six sines are the imaginary part of one complex function (verified
numerically, relative error ~1e-10 over 300 random (p,q,r,phi)):

    4 g(phi) = Im[ e^{i r phi} W(phi) ],
    W(phi) = e^{i(s+4)phi} (1 - 2i sin 2phi) + e^{-i s phi} - 2 cos(d phi).

Small facts: W(phi) = -4(pq-2) phi^2 + O(phi^3) as phi -> 0 (phase pi for pq > 2) and
W(pi/2) = -4 sin(p pi/2) sin(q pi/2), which vanishes as soon as p or q is even.

Real-rootedness is a statement about the
number of zeros of this sum of six sines on (0, pi/2) plus the region -1/4 < x < 0. For fixed (p,q)
and growing r the function is rho(phi) sin(r phi + delta(phi)), so whether S(p,q,r) is real-rooted
for *all* r should be governed by the total phase shift of delta, i.e. by the winding of the curve
(alpha(phi), beta(phi)) -- that is the suggested route to a proof of Conjectures 2-3 and Question 4. (Not carried out.)

## 6. Conjectures

**Conjecture 2 (universal pairs), E1.**
For 1 <= p <= q the following are equivalent:
(i) S(p,q,r) is real-rooted for **every** r >= 1; (ii) q = p+1, or (p,q) in {(2,4), (2,7), (4,8)}.
(ii) => (i) is Theorem 1 for q = p+1; for the three sporadic pairs it is open (verified for r <= 250).
Evidence: `probes/spiders/universal_search.py`, data `data/universal_q100_r250.jsonl` -- of the 4951
non-consecutive pairs 1 <= p <= q <= 100 (p = q included), exactly (2,4), (2,7), (4,8) have S(p,q,r)
real-rooted for all r <= 250 (certified). Every other pair fails already at some r <= 7
(first failing r: r = 1 for 4702 pairs, r = 2 for 228, r = 3 for 11, r = 4: 1, r = 5: 5, r = 7: 1).
In addition the full 3-leg table (`data/scan3_30_160.jsonl`, all (a,b) with b <= 18, c <= 160) has the
same universal pairs and no violation of Theorem 1.
Consequence worth noting: the "only if" half is a statement about *small* r (r <= 7), so it follows
from the classification of the sets G(1,.), ..., G(7,.) (cf. Conjecture 3 for r = 1), which is a much
more tractable target than the "for all r" half for the three sporadic pairs.

**Conjecture 3 (spiders with a leg of length 1), E1.**
For b >= 12 and c >= b, S(1,b,c) is real-rooted iff c in {b+1, b+4, 2b+8}.
Observed: exactly this set for 12 <= b <= 24, c <= 60 (exploratory run), and for b <= 11 the set
{b+1, b+4, 2b+8} plus a few sporadic extra values (b=3: 9; b=5: 11,13,20,27,34; b=6: 15; b=7: 33;
b=8: 14,19; b=11: 25). The threshold 12 is where the extras stop in the data; whether they really
stop is exactly what the extended scan tests. (c = b+1 is Theorem 1.)

**Question 4 (finiteness).** For pairs (p,q) outside Conjecture 2, is the set {r : S(p,q,r) real-rooted}
finite? For p = 1 the data say yes (three-element rule above). For p = 2 the sets are long and
sparse (largest elements seen: 105 for (2,10), 114 for (2,14), 80 for (2,11), 80 for (2,15)), so
this is *not* settled by the data; the phase picture of section 5 suggests that sparse infinite
families of r could exist when the winding is borderline.

**Conjecture 6 (no triple legs), E1 (exhaustive n <= 40).** A real-rooted spider has no leg length occurring three or more
times (in particular S(a,a,a) is never real-rooted; a = 1 is the claw). Exhaustive for all spiders with
n <= 40 (max multiplicity observed: 2), see section 3.

**Conjecture 7 (consecutive legs), E1.** Let S_{k,m} = S(k, k+1, ..., k+m-1) (m legs of consecutive
lengths). Then S_{k,m} is real-rooted for every k >= 1 when m in {3,4,5,6} (m = 3 is Theorem 1);
for m = 7 exactly for k in {3, 6} among k <= 40; for m >= 8 never (m = 8: k <= 30; 9 <= m <= 12: k <= 14).
Data: `probes/spiders/consecutive_legs.py`; m = 3..6, k = 1..40 had no failure.

**Conjecture 8 (doubled consecutive legs), E1.** Let D_{k,j} = S(k,k,k+1,k+1,...,k+j-1,k+j-1) (2j legs).
D_{k,2} and D_{k,3} are real-rooted for every k <= 24; D_{k,4} only for k = 3 (n = 37) among k <= 24;
D_{k,j} never for 5 <= j <= 7 (k <= 24). Same shape as Conjecture 7: a bounded number of legs, with
sporadic exceptions at k = 3. Data: `probes/spiders/doubled_legs.py`.

**Question 5.** How many legs can a real-rooted spider have? Seen: 8 (n = 37, S(3,3,4,4,5,5,6,6)); 7 in several
places (n = 25, 28, 31, ...; S_{3,7} at n = 43 and S_{6,7} at n = 64 also work). Is the number of legs bounded? Is there a rule for the counting sequence
(irregular: 15 at n = 13, then 11, 13, 21, 17, 15, 32, ... up to 88 at n = 40)?

## 7. How to reproduce

    pip install python-flint sympy numpy
    cd probes/spiders
    python3 spiders.py 4 17 13                          # all spiders by order, list for n <= 13
    python3 scan3b.py 30 160 /path/out.jsonl            # 3-leg scan (incremental; ~1 h on 4 cores)
    python3 ../../spiders/analyze3.py /path/out.jsonl   # summary / checks of C1-C3
    python3 ../../spiders/check_consecutive_proof.py 14 40

## 8. Caveats

* Nothing here is verified by a human mathematician.
* The proof of Theorem 1 is complete as written, but the trigonometric identity was derived by hand
  and checked numerically (not symbolically); the degree/leading-coefficient bookkeeping is easy to
  get wrong -- hence "E3: needs independent check".
* Novelty: only "not found" in the sources named above.
