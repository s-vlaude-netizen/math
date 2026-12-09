# A401472 — g(n) of Erdős problem 795: largest subset of {1..n} with pairwise distinct subset products

Live entry (2026-12-06): offset 1, 43 terms (n = 1..43, last a(43) = 19; Seiichi Manyama, Oct 2026), keywords `nonn,hard,more`; comments `a(n-1) <= a(n) <= a(n-1)+1` and `a(p) = a(p-1)+1` for primes p.  No program.
A set A of integers >= 2 is *dissociated* if its 2^|A| subset products (the empty product 1 included) are pairwise distinct; 1 can never be used.  a(n) = max |A| over dissociated A inside {2..n}.

**New terms: a(44), ..., a(50) = 19, 19, 19, 20, 20, 21, 21.**  They are derived from the published a(43) = 19 (the chain below uses g(n-1) <= g(n) <= g(n-1)+1 from the entry; both inequalities are trivial: a set inside {2..n-1} is inside {2..n}, and
deleting the largest element of a dissociated set leaves a dissociated set).

| n | g(n) | lower bound | upper bound |
|---|---|---|---|
| 44 | 19 | g(43) = 19 (published) | no dissociated 20-set in {2..44}: UNSAT, LRAT proof accepted (both cardinality encodings) |
| 45 | 19 | g(44) | same for 45 (both encodings) |
| 46 | 19 | g(45) | same for 46 (both encodings) |
| 47 | 20 | witness {6,14,19,21,23,25,26,27,29,31,32,33,34,37,41,42,43,44,45,47} (exact check) | g(46) + 1 |
| 48 | 20 | g(47) | no dissociated 21-set in {2..48}: UNSAT, LRAT proof accepted (both encodings) |
| 49 | 21 | witness {6,10,16,17,19,23,25,27,29,31,32,33,35,37,39,41,43,44,47,48,49} (exact check) | g(48) + 1 |
| 50 | 21 | g(49) | no dissociated 22-set in {2..50}: UNSAT, LRAT proof accepted (both encodings) |

(One line per certificate in `certs/certify_log.txt` (N = 44, 45, 46, both encodings), `certify_log2.txt` (N = 44 again with the larger circuit list, 48, 50; sequential counter), `certify_log3.txt` (N = 48, 50; totalizer); every line gives the number of circuit clauses used and the proof checker's verdict.)

## Method (CEGAR with circuits)

* Variables x_c (c = 2..N): "c is in A".  Cardinality constraint |A| >= t (sequential counter or totalizer).
* **Circuit clauses.**  A *circuit* is a minimal dependent set D: two different subsets of D have the same product, equivalently prod(B) = prod(C) for disjoint B, C with B u C = D, and every proper subset of D is dissociated.  The clause "not all of D" is valid for every N >= max(D) and every target.
  `circ.c` (`./circ SEED RESTARTS e1 ... ek`) takes a candidate set, prints OK if it is dissociated, otherwise up to RESTARTS circuits inside it (collision found by two 61-bit modular hashes of all 2^k products, then verified exactly with prime-exponent vectors, then reduced to a circuit by deleting elements while a collision survives).
  `g795.py` / `g795_inc.py` (incremental version: one persistent CaDiCaL 1.5.3 solver for all n <= 100, the cardinality as a totalizer used under assumptions) loop: solve, extract A, find circuits in A, add their clauses, repeat until A is dissociated (=> g(n) >= target) or the solver says UNSAT (=> g(n) < target).
  Every circuit that is added is re-checked in Python (`not is_dissociated(sorted(c))`), so the clause database contains only valid clauses.
* **Large primes.**  A prime p > N/2 lies in no relation prod(B) = prod(C) of disjoint subsets of {2..N} (p divides a product only through the element p itself, since 2p > N), so adding it to a dissociated set keeps it dissociated; an optimal set may therefore be assumed to contain all primes in (N/2, N]
  (unit clauses).  This is also the reason for the comment `a(p) = a(p-1)+1` in the entry.
* `g795_inc.py N_FROM N_TO NMAX G_START CIRCUIT_FILE` (e.g. `g795_inc.py 48 100 100 20 circuits_inc.txt`): decides for each n whether g(n) = g(n-1) or g(n-1)+1.  `circuits_inc.txt` holds all circuits found so far (about 9 300 lines; one line = the elements of one circuit).
  `run_1_60.log` (first version `g795.py`, n = 1..41), `run_inc_1_100.log` (n = 1..47), `run_inc_48_100.log` (n = 48..; the run goes on).
* Time: the "same" steps (no larger set exists) are the expensive ones: n = 44, 45, 46: 66, 63, 117 s; n = 48: 1130 s; n = 50: 1261 s (heavily loaded 4-core machine); the "up" steps need only a few seconds.

## What is checked, and how

1. **Reproduction.**  The runs reproduce all 43 published terms n = 1..43 (`run_1_60.log`, `run_inc_1_100.log`: g = 0,1,2,3,4,4,5,5,...,18,18,19, compared programmatically with the data line of the entry, 0 mismatches).
2. **Lower bounds (UP steps) are exact:** `verify_witnesses.py LOG ...` re-checks every printed witness (subset of {2..n}, correct size, all 2^|A| subset products distinct as exact integers): 21 witnesses checked, 0 failures (includes the published terms' witnesses n = 2..43 as found by the program, and the new n = 47, 49).
3. **Upper bounds (SAME steps) are certified with proofs** (`certify.py`).  For a spec N:TARGET[:enc], `certify.py` builds the CNF F = {primes p > N/2 forced} + {circuit clauses of the list with max(D) <= N} + {at least TARGET of x_2..x_N} (encoding `seq` = sequential counter, `tot` = totalizer, both from PySAT),
   runs CaDiCaL 2.1.2 (`--lrat --no-binary`), streams the LRAT proof through a named pipe straight into the independent checker `../../erdos609/lrat_check` (about 150 lines, own code, mutation-tested: 17 of 17 deliberate faults detected, see `../../erdos609/README.md`, item 17(g)) and prints "LRAT VERIFIED" only if the checker accepted the empty clause.
   UNSAT with a verified proof means: no set of size TARGET avoids all listed circuits and contains all large primes, so g(N) < TARGET *provided every clause of F is valid*.  The validity of the clauses is checked as follows:
   * every circuit in the list is verified to be dependent by exact integer arithmetic (`check_circuit`: all 2^|D| subset products; the check runs at the start of every `certify.py` run: "ALL OK");
   * the large-prime unit clauses by the argument above;
   * the cardinality encodings: tested on satisfiable instances (the SAT answers of `certify.py` are verified by exact computation of A: `IS dissociated`), and two different cardinality encodings (sequential counter, totalizer) were run for every certified N (44, 45, 46, 48, 50; all UNSAT, all verified); `validate_30_43.log` re-derives the published upper bounds g(N) <= a(N) for N = 30..43 (14 UNSAT instances with target a(N)+1, all `LRAT VERIFIED`)
     from the same circuit list; the 14 SAT instances with target a(N) of that log only show that the circuit list is not complete for those instances (its set A is then not dissociated, as the log says explicitly), apart from N = 30, 31 where the set found is dissociated.
   The proof files (0.1-0.4 GB) are not stored (streamed and discarded); the CNFs are in `certs/` (`n44_t20_seq.cnf`, ..., `n50_t22_*.cnf`), and `certify.py` regenerates everything.  The circuit lists used are `certs/circuits_snapshot.txt` (7413 circuits) and `certs/circuits_snapshot2.txt` (9088 circuits); the CNF of each spec uses the circuits with max(D) <= N.
4. The chain g(43) = 19 (published), g(44) <= 19, g(45) <= 19, g(46) <= 19, witness at 47, g(48) <= 20, witness at 49, g(50) <= 21 then gives the seven new terms.

**What is not independent of the programs:** the SAT/UNSAT claims rest on CaDiCaL 2.1.2 only through proofs accepted by `lrat_check`; the CNF generator `certify.py` (the encoding of "at least TARGET of ..." and of the unit/circuit clauses) was tested as described above but has no formal verification; the correctness of the published a(43) = 19 is assumed.
The first proof-writing version of `certify.py` wrote 100-440 MB LRAT files per instance; the current version streams them.

## Reproduction

```
gcc -O2 -o circ circ.c                     # circuit finder
python3 g795_inc.py 1 60 100 0 circuits_inc.txt        # needs PySAT (pip install python-sat); incremental CEGAR; g795.py: older non-incremental version
python3 verify_witnesses.py run_inc_1_100.log run_inc_48_100.log
python3 certify.py --circuits certs/circuits_snapshot2.txt --outdir certs --log certs/my_log.txt 44:20 48:21 50:22:tot     # needs CaDiCaL (`CADICAL=...`) and ../../erdos609/lrat_check (gcc -O2 -o lrat_check lrat_check.c)
```

`allcirc.c` (all relations with |B|, |C| <= K, `./allcirc N K`) and `dump_cnf.py` (CNF with a sequential counter from a circuit file) were used for experiments / seeding the circuit list; `certify.py` is self-contained.
