# Pitfalls — Blood 0.0.30

Symptom → cause → fix. "Seen" means reproduced locally on 0.0.30.

## Contents
- Safety: [1](#1-a-nested-mut-call-silently-changes-an-earlier-argument) [2](#2-safe-code-is-not-yet-guaranteed-memory-safe) [3](#3-map-with-untrusted-keys)
- Ownership and types: [4](#4-common-refusals) [5](#5-assigning-to-an-element-view-changes-a-copy) [6](#6-c-reads-freed-memory)
- Errors and tests: [7](#7-misleading-hints) [8](#8-test-or-run-is-refused-although-check-passed) [9](#9-with_timeout)
- Versions, tools, Windows: [10](#10-an-example-from-the-website-does-not-compile) [11](#11-windows-setup) [12](#12-exit-codes-in-ci)

## 1. A nested `mut` call silently changes an earlier argument
```blood
both(p, bump(mut p))      // `both` receives p AFTER the bump
show(s, swap(mut s))      // got "zz0", not "hello0"
```
**Seen** on the VM *and* in native code for a struct, `Vec`, `str` or `Option`, for a `str` or array *field* (`show(g.name, rename(mut g))`), and for a read receiver (`p.plus(bump(mut p))`): `blood check` says ok and the value is wrong. Whole values are passed by reference, and the argument isn't locked while later arguments run. Slices, views and elements *are* caught: `sum(v[..], wipe(mut v))` and an auto-borrowed `sum(v, wipe(mut v))` are `live_view`. Copied scalars (`first(p.n, bump(mut p))`) are right.
**Fix:** never mutate in an argument list. `let n = bump(mut p)` on its own line, or pass `p.clone()`. An outside project (Mast) noted the same fault in 0.0.19.

## 2. "Safe" code is not yet guaranteed memory-safe
The security policy: the checker "still accepts some unsafe programs". Patterns behind past use-after-free advisories: returning a read-only slice made from a `mut` parameter, one writable slice stored in two fields, views of a `const` copy, overwriting a local while a view points into its inline storage. **Seen:** the six published reproducers tried (five advisories) are all refused by 0.0.30. **Fix:** stay on the latest release, prefer owned results (`.to_vec()`, `.clone()`) over returned views in anything important, run `--asan`/`--guard` on native builds (not tried here).

## 3. `Map` with untrusted keys
`std.Map`/`Set` hashing is unseeded, so an attacker can force collisions. Use `std.SecureMap`. Several first-party packages had advisories for exactly this.

## 4. Common refusals
| Code | You wrote | Do |
|---|---|---|
| `old_syntax` | `let mut x` | `let x` |
| `moved_read_param` | stored or returned a plain parameter | `move s: str`, or `s.clone()` |
| `cannot_mutate_immutable_borrow` | `v.push(..)` on a plain parameter | `mut v` in signature and call |
| `live_view` | changed a place while a view is still used | finish with the view, or clone it |
| `view_escapes`, `region_escape_return` | returned a view of a local / arena | `.to_owned()`, `.to_vec()` |
| `service_wiring` | used a service without `needs`, or missing from `caps` | add `needs { .. }`, or the capability |
| `unhandled_failure` | `?` without `fails` | add `fails { E }` or `catch` |
| `linear_not_consumed` | dropped a `linear` value | pass it to its closing function |
| `contract_violation_static` | a literal that always breaks a rule | fix the value |
| `type_mismatch` "type variable still open" | `[]` with no expected type | `Vec.new<T>()` |
| `duplicate_definition` | `test "widen"` beside `fn widen` | test names share the namespace with functions: reword the name |
| `unhandled_failure` on `v.pop()` | expected an `Option` | it `fails { NotFound }`: `v.pop() ?? break`, `?` or `catch` |

A caller can start failing after you edit only a callee's body: summaries are inferred.

## 5. Assigning to an element view changes a copy
`let r = rows[i]; r.n = 5` leaves `rows` alone. Write `rows[i].n = 5`, or `for r in mut rows { r.n = 5 }`. (Documented, rule 6)

## 6. C reads freed memory
A buffer is freed after its last use in Blood, even if C still holds the address. Pin it with `defer keep(v)`. (Documented; open issue 717)

## 7. Misleading hints
- `a: u32 + b: u64` suggests `.to_u32()` on the `u64`, which **silently wraps**. Widen instead: `a.to_u64() + b`. (Seen)
- `unhandled_failure` may name only one of several missing errors. `parse_u64` can fail with both `std.Malformed` and `std.Overflow`. (Seen)
- A postfix `catch` also catches failures raised while evaluating the call's *arguments* (open issue 10929).

## 8. Test or run is refused although check passed
- `could not start clang.exe`: no native toolchain. Use `blood test --engine vm` for pure tests.
- `host effects require native execution`: the test reaches `MemFs`, `Env.Test`, `Stdio.Capture`, SQLite or FFI. Drop `--engine vm` and install the toolchain.
- `external dependency … needs blood pkg lock`: run `blood pkg lock`.

## 9. `with_timeout`
It is a block form, `with_timeout(d) { .. }`, not `std.tasks.with_timeout` (`unbound_name`). It already propagates its failure, so a trailing `?` is `type_mismatch`. A non-positive duration fails at once.

## 10. An example from the website does not compile
README and website follow the development branch. Known differences from 0.0.30: `PoolTasks` → `Tasks.Live`; `http.App` → `Routes` with `http.client`/`http.server`; typed arms `e: T =>` in `catch`. Use `blood guide` and `~/.blood/share/blood/`. The next release is numbered 2027.1.1 (calendar versions).

## 11. Windows setup
- Native builds need LLVM (`clang.exe`, `lld-link.exe`) **and** Visual Studio C++ Build Tools with a Windows SDK. `check`, `lint`, VM tests and `--emit ir` work without them. (Seen)
- What worked: `winget install LLVM.LLVM` (23.1.7) and VS 2022 Build Tools with only `VC.Tools.x86.x64` and `Windows11SDK.26100`, about 5 GB in total. Blood found both without changes to `PATH`. (Seen)
- The first native build of anything is slow: 17–40 s for small programs, 132 s for SQLite. Later builds take 1–3 s. Don't mistake it for a hang. (Seen)
- A shell opened before the install doesn't have `~/.blood/bin` on `PATH`.
- GNU `tar` ahead of System32 on `PATH`, as in Git Bash, can break packages with native archives (open issue 14733).
- Upgrade by rerunning `install.ps1`; `blood update` and `blood rewrite` don't work there.

## 12. Exit codes in CI
`blood test`: 0 pass, 1 failed, **2 for refused tests or no match**. A typo in `-k` is a 2, so don't treat only 1 as failure. Built programs: 1 uncaught failure, 101 trap. Failures reported for refined constructors say `assertion_failed`.

## Sources
- `../research/experiments.md` §aliasing, §refusals, §traps, §advisories; `.github/SECURITY.md`; `docs/features/ownership-spec.md`
- Issues 717, 10929, 14733 in `anomalyco/blood`; `metalsharp/mast` `docs/blood.md`
