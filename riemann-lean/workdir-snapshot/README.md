# Snapshot of the working folder `/home/user/lsernau` (2026-12-07)

All scripts, Lean check files, configs and logs of the Riemann-proof checks that were not yet in git (898 files, 1.6 MB).
Left out because they are large and can be regenerated: the Lean toolchain and Mathlib (`.elan`, `.lake`), the authors' clones `grh-lean/`
(upstream `lsernau/grh-lean`, commit `72fead10`; the compacter source is in `../grh-compacter-src/`), the downloaded `alpoge-full/`,
the Rust build trees, compiled binaries, and the 5 GB `.ndjson` export files (their sha256 is in `kernel/export_main.ndjson.sha256`).
Scripts find the working folder at `$LSERNAU` (default `~/lsernau`, i.e. `$HOME/lsernau`) and the guard script next to themselves; nothing is tied to one machine. Write-up: `../KERNEL_CHECK.md`.
