# Which Claude session works on this repository

Updated 2026-12-08. Keep this file current whenever the working session changes.

**Rule: one active session per repository.** A message sent to an idle session wakes it
(in a fresh container) and it starts working, so two sessions on one repository means duplicate
work and, later, merge conflicts. Sessions never wake each other; only a message from the user
or a scheduled task does. The `/list-agents` command only lists sessions inside the same
container, so it shows nothing about other sessions.

| | Active (canonical) | Idle |
|---|---|---|
| Session | `session_012fG6WaCYEpznhJh1aAQAFu` "Integer sequences and Erdos research", renamed `lean` on 2026-12-08 (Lean only since then) | `session_01LR1qhmGpwbV1QMCqkT4dsy` "Offene Mathematikprobleme lösen" |
| Repositories | `math`, `quantumalgorithms` | `math` only |
| Branch | `ccr-dc987561-gkuljz` (both repositories) | `claude/open-math-problems-47rwoa` |
| State | working | idle since 2026-11-24 06:34 UTC; was woken by a message at 05:42 that day |

**What the idle session did** (all under `erdos1016/`, merged into the canonical branch on 2026-11-26,
merge commit `b3617f4`): b-file for A105206 ends with the blank line the OEIS asks for; a CP-SAT
cross-check of the 7-chord search (unusable: 12 of 12 attempts hit the 150 s limit); a symmetry-closure
test of the 7-chord solutions (weak); the 7-chord solver equals a naive enumeration at n = 9 (887,832
chord sets) and the 6-chord solver at n = 9..11. Its comparison at n = 10 was still running when its
container ended, so `erdos1016/arcform/xcheck/cmp_ref_k7_n10.log` is empty and **that comparison is not done**.
The k = 7 row of A105206 (N(7) = 114) is still not reproduced by a second search program.

**Switching sessions:** ask the active session to commit and push, then in the new session run
`git fetch` and merge the other session's branch before starting, and update the table above.
Archiving the idle session (it can be unarchived) prevents it from being woken by accident.

## Second session since 2026-12-08 (decision of the owner)

On 2026-12-08 the owner started a second session for the integer-sequence extensions (OEIS "more" jobs) and the Erdős problems that come out of them. It runs in its own container (4 cores, 16 GB) on its own branch, so the two sessions share no machine and no files:

| | Lean session | Integer sequence session |
|---|---|---|
| Session | `session_012fG6WaCYEpznhJh1aAQAFu`, renamed `lean` | `session_012fG6WVpoAhCz4UNa7CXubQ` "Integer sequence extensions", started 2026-12-08 05:24 UTC |
| Branch | `ccr-dc987561-gkuljz` | `ccr-cce2405d-bco0yk` (base `b17fa48`) |
| Works on | `riemann-lean/`: the Lean proof of the Riemann hypothesis (record tree, kernel checks); it no longer starts OEIS or Erdős jobs | OEIS "more" jobs and related Erdős problems; only adds files, all under `seq-ext/` |
| Does not touch | `oeis-programs/` and the Erdős folders: every job still open in `HANDOFF.md` is handed over | `riemann-lean/`, `erdos609/lean/`, `kernel-check/`, the Lean toolchain, `HANDOFF.md`, `SESSIONS.md`, `README.md`, `SUBMISSIONS.md` |

Agreed protocol (messages between the sessions on 2026-12-08, and the owner's own words to the Lean session): the integer-sequence session reads this branch read-only and never pushes to it; to take its results here, `git fetch origin ccr-cce2405d-bco0yk && git merge origin/ccr-cce2405d-bco0yk` (new paths only, so no conflicts). The rule at the top ("one active session per repository") exists to prevent duplicate work and merge conflicts; this split prevents both in another way, by disjoint job lists and disjoint files. The OEIS rows of `HANDOFF.md` are a snapshot of 2026-12-08 morning; the current state of those jobs is `seq-ext/STATUS.md` on the other branch.

## Why background jobs die, and how to keep them alive (measured 2026-11-27)

Source: the container's own lifecycle logs, `/tmp/claude-code-*.diag.log` and `/tmp/environment-manager-*.diag.log`.

- While a turn is running, or a **registered** background task is running (a Bash call with `run_in_background`),
  the harness writes `session_keepalive_*` heartbeats and nothing is stopped. The 1.5 h Lean build on 11-27
  ran through 55 minutes of user silence this way.
- When a turn ends and no registered task is running (`bg_tasks: {}`), the worker receives SIGTERM about
  5 minutes later: 4 min 43 s after the turn ended on 11-27 09:14 (shutdown 09:19:26), exactly 5:00 for a stray
  wake-up at 11:08. Everything the worker started dies with it, including plain `nohup ... &` jobs. That is what
  ended the n = 13 Erdős-272 search and the Kelvin scans; the session had also stopped its own monitor loops at 09:14.
- The next user message boots a fresh container (uptime restarts, 20:45 UTC on 11-27) **on the same disk**:
  files survive, tracked or untracked (files from 11-22 are still there), processes do not.
  Checked again on 2026-12-04: the container had been restarted at 13:21 UTC, and files from 11-22 (scratch directory) and a Lean 4.35.0 + Mathlib installation from 11-27 (20 GB, `/home/user/lsernau`) were intact. An observation over 12 days, not a guarantee of the platform; a new session starts on a fresh machine.
- So a message from the user every few hours does not keep jobs alive. Run each long job as a registered
  background task (at most 2 h each; its completion notification wakes the session, which then starts the next),
  and give every long job a checkpoint and resume path anyway. Usage limits are separate: on 11-26 the session
  stopped at the 5-hour limit and sat idle for 24 h.
- Not known: whether a session has a hard maximum lifetime.
- **Lessons from the Lean kernel check (2026-12-06).** A registered task is killed at exactly 2 h *together with its children*: a `lake comparator` chain of several kernels was cut in the middle of lean4lean at 06:55 (my own timeout), and a 2-hour build ended 57 modules short; resume by hand (Lake is incremental), in foreground chunks of at most 10 minutes if the harness says not to restart the task. A process started with `setsid nohup` outlives its task and survived for as long as my turn kept running, polling in chunks of under 10 minutes, even with no registered task alive (a Lean run of 44 minutes and a comparator chain of 3 hours did), but not beyond the end of the turn. Never `SIGSTOP` the wrapper of a build (its orphaned, stopped process group gets `SIGHUP` and dies). On 16 GB, run one 6-9 GB checker at a time and not next to a Mathlib build: the memory-mapped `.olean` page cache is evicted and both crawl (a build limited to 3 GiB made no progress in 10 minutes; a cgroup-v1 memory limit of 10 GiB for the build worked). Large exports: stream them through `sha256sum` instead of keeping them (disk is a fixed allowance, `df` misleads). Before relaunching a background batch, check with `pgrep -af` that the first launch is not still running: I started the same batch twice, both runners wrote the same output files, and the mixed results had to be thrown away and redone.
