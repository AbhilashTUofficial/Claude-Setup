# Experiments — Blood 0.0.30 on Windows 11 x86-64, 2027-01-02

Installed with the official `install.ps1` (archive SHA-256 verified by the script). `blood 0.0.30 (#29ac5249, store vintage #0a10e4f8)`. The first pass had no Clang, so its results are from the VM; LLVM 23.1.7 and VS 2022 Build Tools were then installed and everything was rerun natively (§native). The lab folder was deleted afterwards; the three programs worth keeping are in `../examples/`, and the tables below give enough to rewrite the rest.

## Toolchain
| Command | Result |
|---|---|
| `blood new`, `check`, `lint`, `test --engine vm`, `build --emit ir` | work |
| `blood run`, plain `blood test`, `blood build` without Clang | refused: could not start clang.exe (exit 1 for run, 2 for test) |
| `blood pkg add … --dry-run`, `blood pkg lock` | work (fetch from GitHub) |

## Programs
| Package | VM result |
|---|---|
| ledger | 5 pass, 2 refused (host effects) |
| lang (layers, refinements, contracts, JSON, conversions, map order, const, defer) | 9 pass |
| tasks (race, timeout, channel, par_map under `Tasks.Deterministic`) | 4 pass |
| model (`pkg/verify` lock) | `.Proved` and `.Violated` as expected; asserting driver fails on purpose: "lock breaks state custom:both_inside after 4 steps" |
| fakes | `Clock.Fixed` passes; `Clock.Test`, `MemFs`, `Env.Test`, `Stdio.Capture` refused |
| sqlite | check ok, test refused |
| bundled skill examples (without `idioms`, `kqueue_server`) | 36 of 36 executed pass, 6 refused |
| snippets, elemview | 5 pass, 1 pass: every fix recommended in `pitfalls.md` §1, §5, §7 |
| wordfreq (from `references/` only) | 4 pass after two fixes, see `evals/fixtures.md` |

## Refusals
16 deliberately wrong programs, all refused with the expected code: region_escape_return, service_wiring (×2: missing `needs`, missing cap), type_mismatch, old_syntax, linear_not_consumed, live_view (×2), moved_read_param, non_exhaustive_match, contract_violation_static, stored capturing closure (unsupported), unhandled_failure, use_after_move, view_escapes, cannot_mutate_immutable_borrow. One program Rust would refuse (disjoint field through a `mut` call) is accepted and its test passes.

## Traps
On the VM: assertion_failed (prints `2 != 3`), bounds_check, division_by_zero, integer_overflow, utf8_boundary; a refined constructor reports `assertion_failed`. Shrinking went 535 → 1, 14 of 192 probes, with a `bt1_` token.

## Aliasing
Follow-up to a fault Mast recorded for 0.0.19.

| Call | 0.0.30 |
|---|---|
| `both(p, bump(mut p))`, struct | accepted; got 22, left-to-right value semantics gives 12 |
| `total(v, wipe(mut v))`, `Vec` | accepted; got 72, expected 6 |
| `show(s, swap(mut s))`, `str` | accepted; got "zz0", expected "hello0" |
| `Option`, `str` field, array field, read receiver, through a `mut` parameter | accepted; changed value seen |
| `first(p.n, bump(mut p))`, copied scalar | correct |
| element `v[0]`, `view str` parameter, `match` payload binding | refused, `live_view` |
| `both(p, mut p)`, direct | refused, `aliased_call_arguments` |
| `sum(v[..], wipe(mut v))`, explicit slice | refused, `live_view` |
| `sum(v, wipe(mut v))`, auto-borrowed slice | refused, `live_view` |

Interpretation (**Derived**): whole-value read arguments are references that are not reserved while later arguments are evaluated. Wrong value, no memory fault observed. Native code gives the same wrong values (22, 72, "zz0"). No matching issue found by search; **not reported upstream**.

## Advisories
Reproducers copied from published advisories, `blood check` on 0.0.30:

| Advisory | Now refused with |
|---|---|
| GHSA-3fm7-8g2x-5g6g | cannot_mutate_immutable_borrow |
| GHSA-g3q9-9p8c-499c | live_view |
| GHSA-grfh-x6xf-757m | live_view |
| GHSA-7v7q-6j9q-867j (two programs) | moved_read_param |
| GHSA-8f2p-m5hr-pj66 | view_escapes |

## Native
Same day, LLVM 23.1.7 + VS 2022 Build Tools 17.14.47 (MSVC x64, Windows SDK 26100).

| Package | Native result | Wall time, first run (three at a time) |
|---|---|---|
| hello | runs; test passes; 107,008-byte exe | run 38 s, later release build 1.3 s |
| ledger | 7 of 7 | 44 s |
| fakes | 5 of 5 (`Clock.Test`, `MemFs`, `Env.Test`, `Stdio.Capture`, `Clock.Fixed`) | 40 s |
| lang, tasks, snippets, wordfreq | 9, 4, 5, 4: all pass | 27 s, 2 s, 14 s, 31 s |
| traps | same trap codes as the VM, now with backtraces; `requires` case refused at check | 37 s |
| bundled skill examples | 42 of 42 | 44 s |
| sqlite | 1 of 1 (first attempt stopped by a 100 s limit) | 132 s |
| `examples/c-library` | test passes; `mean 5.0, with 1 of 3 above it` | 8 s |
| ledger program | exit 0 / 2 / 2 / 2 / 1 for good, bad line, out of range, not UTF-8, missing | |
| uncaught failure, trap in `main` | exit 1, exit 101 | |
| hello for `wasm32-wasip1` | 7,653 bytes; prints under Node 26 WASI | 27 s |

Timings (nothing else running): sieve Blood 328–376 ms, C 311–371 ms; threads 617–636 ms sequential, 102–105 ms parallel, 617 ms with `BLOOD_THREADS=1`, 215 ms with 4. A first threading test was discarded because LLVM folded the loop (160M steps in 10 ms). Edit loop, 4 edits: check 558–584 ms, test 4.5–4.9 s, build 2.5–2.6 s, unchanged retest 2.1–2.3 s.
