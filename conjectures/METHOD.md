# The idea: using an AI agent to *generate* new mathematical conjectures

This note records the idea behind the `conjectures/` folder, the workflow that was actually used,
what worked, what failed, and how to continue. It is written so that a human mathematician
(or another AI session) can pick the thread up without reading the chat history.

## 1. The idea in one paragraph

Mathematical conjectures are usually found by someone looking at **a lot of exact data** and
noticing a regularity that survives attempts to break it. An AI agent with a shell is unusually
good at the *breadth* part of this job: it can write dozens of small exact-computation probes in
different areas in an afternoon, compress the output into candidate patterns, hammer the
candidates with larger ranges / independent implementations, and look the result up in OEIS and
the literature before getting attached to it. It is much worse at judging *significance* and at
proving things, so the output has to be labelled honestly and handed to humans.
The product is therefore not "a proof" but a **conjecture card**: a precise statement, the
evidence behind it, the checks that failed to break it, what was searched to see if it is known,
and a reproducible script.

## 2. Workflow that was used (and should be reused)

1. **Probe, don't theorise.** Pick an object family with an exactly decidable property and one to
   three integer parameters (trees, spiders, sum-graphs, subtraction games, greedy sets, class
   covering numbers, OEIS bulk data...). Write a 50-100 line script; print the *set of parameter
   values where the property holds*, compressed (ranges, residues, "all c >= b").
2. **Look for compressible structure.** Interesting signals, in decreasing order of value:
   * a property holding for a whole infinite family ("for every c");
   * very sparse exceptional sets with a simple description (`{b+1, b+4, 2b+8}`);
   * counting sequences that are *not* in OEIS and have visible arithmetic irregularity;
   * a pattern that holds for n <= 15 but whose structure suggests a finite-automaton description.
3. **Try to kill it.** Larger range than the one the pattern was noticed in (held-out test),
   a second independent implementation or a *certified* method (exact arithmetic, interval
   arithmetic), adversarial search for counterexamples, and a check that the pattern is not an
   artefact of small n.
4. **Novelty check *early*.** Query OEIS with the terms (only the numbers are sent out), search
   the web/arXiv for the named object, read the closest papers. Record the query strings and the
   result. "Not found by these searches" is the strongest claim that is ever justified.
5. **State it precisely.** Quantifiers, ranges, conventions (offsets, ordering of parameters),
   evidence range actually computed, and a status label (see section 3).
6. **Try to prove the easy sub-cases** (the experiment often suggests the right identity).
7. **Archive the negatives.** Killed candidates, with the reason, go in `LAB_NOTEBOOK.md`; they
   stop the next person (or session) from re-walking the same dead end.

## 3. Evidence levels used for labelling

| label | meaning |
|---|---|
| E0 | pattern seen only in the range in which it was noticed |
| E1 | holds on a held-out range that was not used to find the pattern |
| E2 | independently confirmed (second implementation or certified/exact method) |
| E3 | partial proof (a sub-family, or a proof sketch not yet fully checked) |
| E4 | full proof |
| K | killed (counterexample, already known, or artefact) |

Every statement in this folder should carry one of these labels and the numerical range it refers to.

## 4. Pitfalls observed in this session (AI-specific and general)

* **Numerical root finding lies.** `np.roots` flagged double roots as complex; the fix was
  Newton's inequalities as a screen plus exact / certified root isolation (sympy `real_roots`,
  then python-flint/Arb `complex_roots`, where real roots come back with an exactly-zero imaginary part).
* **Small-n artefacts.** A heuristic "covering number excess <= 2" for conjugacy classes of S_n
  looked solid for n <= 13 and was refuted by the literature (linear growth for large n).
  Checking the literature *before* writing the conjecture prevented a false statement.
* **Indexing/offset slips.** Windows of the Fibonacci sum-graph were first mis-indexed; the OEIS
  entry (A079734) exposed it. Always compare with an authoritative table when one exists.
* **Known phenomena in disguise.** Rowland-type gcd recurrences, square/triangular sum-graph
  Hamiltonicity, greedy 3-term-free sets: all reproduce known behaviour. They are logged as
  "known / not new", not as findings.
* **Subagent / search summaries are secondary sources.** Literature facts quoted in this folder come
  from web-search and web-fetch summaries; they are flagged as such and should be checked against
  the papers before anything is claimed publicly.
* **Heavy scans must write incrementally.** A 30-minute scan that only saved at the end was lost
  when it timed out; later scans append one JSON line per finished parameter pair.
* **OEIS bulk mining is noisy.** A multiplicativity scan over 242,269 sequences produced 582
  candidates after filtering; the first 150 were all already-known families. Mining needs a
  stronger "already explained" filter (cross-references, keywords) before it produces conjectures.

## 5. What an AI agent contributes, and what it should not claim

* Contributes: breadth of probes, exact bookkeeping, tireless re-verification at larger ranges,
  systematic OEIS / literature lookups, clean write-ups of negative results.
* Does not (yet) contribute reliably: sense of which statements matter, deep proofs, and
  guarantees that something is *new*. Statements here are "new as far as these searches show".

## 6. Template for a conjecture card

```
ID / title
Statement (precise, with quantifiers and conventions)
Status label (E0-E4, K) and the exact range computed
Evidence: data files, scripts, command lines to reproduce
Checks that could have killed it, and their outcome
Novelty: OEIS queries (strings, date), literature searched, closest known results
Partial proofs / proof ideas
Open questions / suggested next experiments
```

## 7. Ideas not yet tried (good next steps)

* Extend the spider classification to 4+ legs and to "spiders with a pendant structure" (see
  `spiders/README.md`), and try to prove the stated sub-families with the trigonometric
  parametrisation of path polynomials.
* Generalise: trees with two branch vertices; star-like graphs where legs are cycles; other
  graph polynomials (matching, domination, chromatic-like) for the same families.
* Count real-rooted trees to n ~ 24 with a C tree generator + Newton screen + certified roots and
  test for a hidden finite-state description (the caterpillar counts are the natural first test).
* OEIS mining with a proper "already explained" filter: Gauss/Dold congruences, hypergeometric
  ratios, unflagged coincidences between sequences with long agreement.
