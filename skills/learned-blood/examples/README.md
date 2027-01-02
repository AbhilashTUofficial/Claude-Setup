# Examples (Blood 0.0.30)

Run inside each folder: `blood check`, then `blood test` (add `--engine vm` if there is no Clang).

| Folder | Shows | Result here |
|---|---|---|
| `ledger/` | CLI with a pure core: refinement type, typed errors, JSON, `caps`, property test, `main` tested with fakes | 7 of 7 pass natively (5 on the VM, which refuses the 2 `main` tests). The built program gives exit 0, 2 (bad line, out of range, not UTF-8) and 1 (missing file) |
| `wordfreq/` | a service with a wrapping layer, grouping and sorting, `requires`, property test. Written using only `references/` | 4 of 4 pass on the VM and natively |
| `lock-model/` | `pkg/verify`: an atomic lock is `.Proved`, check-then-set is `.Violated` | run `blood pkg lock` first (downloads `verify`); 2 tests pass, and the third **fails on purpose** to show the printed counterexample |

Run the ledger: `blood build ledger.main -o ledger`, then set `LEDGER=file.csv` and optionally `FORMAT=json`.
