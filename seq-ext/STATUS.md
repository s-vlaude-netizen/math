# seq-ext status (second session)

Session `session_012fG6WVpoAhCz4UNa7CXubQ`, branch `ccr-cce2405d-bco0yk`. Last updated: 2026-12-08 06:10 UTC.
Nothing here has been submitted to the OEIS (needs the owner's account). Details and the OEIS-ready text: `SUBMISSIONS_seq-ext.md`.

| Job | State | Notes |
|---|---|---|
| A372040 a(16) (Erdős 587) | **done: a(16) = 201** | witness 16 integers <= 201 with no subset sum a square (exact check); K = 200 refuted by `sqsum4`, its 4-thread version `sqsum4p` and `sqsum2` (16 shares); see `A372040/README.md` |
| A399054 a(17) (series-parallel resistances) | **done: 538606442** | two programs agree: `res.c` (hash table, P = 3 passes, 898 s) and `rsp.cpp` (value-interval partition, 86 s) |
| A399054 a(18) | see `A399054/README.md` | `rsp` (count only); confirmation with `res2.c` planned |
| A399054 a(19) | planned | `rsp_disk` (S_18 on disk, about 16 GB) |
| survey of live OEIS "more" entries tied to open Erdős problems | done | nothing quick to win, see `SUBMISSIONS_seq-ext.md` / final report |

Questions sent to the canonical session (at the start of this session, about 05:27 UTC): is A399277 a(17) still running; did A260873 a(22), A403256 a(17), A401472 n >= 51 die with an old container.  No reply so far; the canonical session is working on the Lean RH tree (its branch `ccr-dc987561-gkuljz` keeps moving, mine only adds files under `seq-ext/`).
