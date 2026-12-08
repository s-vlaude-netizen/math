# seq-ext/ — integer-sequence extensions from the second session

Written by session `session_012fG6WVpoAhCz4UNa7CXubQ` ("Integer sequence extensions"), branch
`ccr-cce2405d-bco0yk`, started 2026-12-08 05:24 UTC on the owner's request, in its own container
(4 cores, 16 GB) next to the canonical session `session_012fG6WaCYEpznhJh1aAQAFu` (branch
`ccr-dc987561-gkuljz`), which is busy with the Lean kernel checks.

## Division of work

* This session: OEIS "more terms" jobs and the Erdős problems that come out of them. No Lean work.
* Canonical session: everything else, in particular `riemann-lean/` and the Lean toolchain.

## Rules that keep the two branches mergeable

* This session only **adds** files, and only under `seq-ext/`. It does not edit `HANDOFF.md`, `SESSIONS.md`,
  `README.md`, `SUBMISSIONS.md`, `.gitignore`, `oeis-programs/` or `erdos*/`.
  (A program that is copied from the other branch is copied to a new path below `seq-ext/`, with its origin named.)
* It never pushes to `ccr-dc987561-gkuljz`.
* To take these results into the canonical branch:
  `git fetch origin ccr-cce2405d-bco0yk && git merge origin/ccr-cce2405d-bco0yk` (new paths only, so no conflicts).

## Files

* `STATUS.md` — what is done, running, planned (kept current).
* `SUBMISSIONS_seq-ext.md` — ready-to-file text for the OEIS (nothing has been submitted; that needs the owner's account).
* `A<number>/` — one directory per sequence: programs, logs, README with the evidence and its limits.

## Standard applied to every new term

A term is reported as new only if (1) the program reproduces all published terms of the entry first, and
(2) the new value is supported by something beyond one run of one program (an independent second program,
or an exact witness check, or a different decomposition), and the README of the sequence says exactly which.
Anything weaker is labelled as such.
