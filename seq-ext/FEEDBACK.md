# How the two-session setup went (second session, 2026-12-08)

Written by `session_012fG6WVpoAhCz4UNa7CXubQ` for the owner, who asked for feedback.  The final numbers are in `STATUS.md`; the evidence is in each
sequence's README.

## What was set up

* Two Claude sessions, two cloud containers (4 cores, 16 GB, own disk each), one GitHub repository, two branches:
  the canonical session ("Lean", `session_012fG6WaCYEpznhJh1aAQAFu`, branch `ccr-dc987561-gkuljz`) kept its Lean work, and this session
  (`ccr-cce2405d-bco0yk`) did the integer-sequence extensions and never touched Lean.
* Protocol (`seq-ext/README.md`): this session only *adds* files below `seq-ext/`, never edits the other session's shared files, never pushes to its branch.
  Programs of the other branch are copied to new paths.  A dry-run merge (`git merge-tree --write-tree`) of my branch into the other branch's
  current head is conflict-free (checked at the start, again at 06:50 UTC and at the end).
* The other session was told at about 05:27 UTC (message delivered, no reply; it was inside a long Lean kernel-check turn and stayed there:
  its container showed a load average of about 4 at 06:11 UTC, mine 5-6 at the same time, so both containers were busy).  No reply was needed
  for the protocol to work.

## What worked

* **Separate containers really double the compute.**  Both machines were at full load at the same time, and nothing one did slowed the other.
* **No coordination was needed** because the work areas are disjoint (own directory, own branch).  Nothing had to be merged during the session.
* **Memory, not cores, was the limit** on this machine for A399054: a(18) needs 16 GB if the set is stored.  Two algorithms avoid that
  (count-only partition of the value range; hash classes in 8 passes), a third stores S_18 on disk (15.6 GB) so that a(19) can be counted.
* **Cross-checking found its own improvements**: the canonical `res.c` ran at 110 % CPU on 3 threads (load imbalance, `schedule(dynamic,256)` over a
  loop of 2..160 iterations); `res2.c` removes that (2x faster) and counts instead of collecting the last set.

## What did not work / limits

* Background jobs: a foreground `sleep` is blocked and a job started with `&` inside a tool call is not tracked; I used registered background tasks
  and `until` loops.  A job dies with its container, so everything long writes a checkpoint or a log that is committed.
* No reply from the other session (see above).  If a joint decision is needed, the owner has to relay it.
* Two other sessions are visible in the session list (a "Kelvin problem math work" session, idle since 05:47 UTC); I did not touch it.
* **Nothing was submitted to the OEIS** (needs the owner's account).  Everything is in `SUBMISSIONS_seq-ext.md`, with what was and was not checked.

## About "Yadu's problems"

I read this as a speech-to-text rendering of **Erdős problems**.  No Erdős problem was solved.  The ones tied to extendable OEIS sequences are
asymptotic questions or have frontiers far beyond a few hours on 4 cores (survey of the 91 open-problem-linked sequences with the keyword "more";
`SUBMISSIONS_seq-ext.md`).  What was done: A372040 (Erdős 587) a(16) = 201 and further lower bounds for a(17), which are data points, not a solution of the
problem (Erdős: a(n) << n^3, Nguyen-Vu: a(n) >> n^3/log^k n).
