# Mental model — Blood 0.0.30

Blood is a compiled systems language (native and WebAssembly through LLVM/Clang, no GC) whose bet is: **put enough in signatures and infer enough from bodies that a compiler can give a complete verdict (types, ownership, effects, affected tests) in well under a second**, because the main author is expected to be an AI agent iterating in a loop. The compiler, standard library and packages are written in Blood.

## Five ideas that explain most behaviour

1. **A signature states what a call can do; the body decides the details.** `mut`, `move`, `needs {..}` and `fails {..}` are written in the signature and `mut`/`move` are repeated at the call site. What a returned view points into, and which fields a `mut` call really changes, are *inferred from the body* and used to check callers. (**Documented**, **Verified-in-code**)
   - Consequence: there are no lifetime annotations, and disjoint-field cases Rust refuses are accepted.
   - Cost: editing only a body can make a distant caller stop compiling. Write `-> view str from { a, b }` to pin a public signature. (**Derived**)

2. **Parameters borrow by default; locals are mutable by default.** `fn f(s: str)` reads, `mut s` writes, `move s` takes ownership. `let` is mutable (`let mut` is a syntax error). A loan ends at the last use of whatever holds the view. Values are freed after their **last use**, not at the closing brace. (**Documented**)

3. **Effects are services, not magic.** A function that touches the clock, disk or network says `needs { std.sys.Clock }`. Somebody up the stack says `provide { Layer } { .. }`. `main` gets the live layers. Tests provide fakes. Think *dependency injection resolved at compile time and checked like types*, not Koka-style handlers with resumable continuations. (**Documented**; the comparison is **Judgment**)

4. **Errors are typed values in the signature.** `fails { E }` plus `?` (propagate), `??` (default), `try { } catch { }` (handle). Traps (overflow, bounds, failed contract, bad UTF-8 slice) are bugs, not errors: they end the program, in release builds too. (**Documented**, traps **Verified** by running)

5. **Everything expensive is a cached query.** Checking, testing and code generation are content-addressed stages. Unchanged inputs reuse the old answer, so tests whose reachable code did not change are not rerun. Effects matter here: a test that reaches the real host cannot run on the compile-time VM and has to be built natively. (**Verified-in-code**)

## Two execution engines

| | VM (BIR interpreter) | Native (LLVM IR → Clang → link) |
|---|---|---|
| Needs Clang/linker | no | yes |
| Used for | `const` evaluation, pure tests, property shrinking, `--trace`, deterministic tasks | programs, host effects, `--release`, sanitizers |
| Refuses | host effects: `MemFs`, `Env.Test`, `Stdio.Capture`, `Clock.Test`, SQLite, FFI ("host effects require native execution") | fibers, taped replay |

So on a machine without Clang you can still write, check, lint and unit-test pure code, and nothing else. With Clang and a linker, the same packages passed natively with the same results. (**Verified** on Windows)

## What the checks do and do not promise

- **Ownership checker:** aims at Rust-like memory safety, but the project's own security policy says it "still accepts some unsafe programs". Treat it as strong lint, not proof. See `pitfalls.md` §1–2.
- **`requires` / `ensures` / `where`:** run-time checks. The compiler refuses a call only when it can already see that it always breaks the rule.
- **Property tests (`std.Tape`):** sampling with shrinking.
- **`pkg/verify`:** explores every state of a *finite model you wrote by hand*. `.Proved` says nothing about whether the real code matches the model.
- **`caps` / `Grant`:** limit what host services a package may use. `allow_ffi: true` means trusted native code, not a sandbox.

## Coming from…

- **Rust:** same problem, fewer annotations; `mut`/`move` at call sites; no traits-as-objects, no associated types, no operator overloading for arithmetic; closures that capture cannot be stored.
- **Zig:** similar "no hidden cost" feel and compile-time code, but with checked ownership and effects instead of passing allocators.
- **Koka / Effekt:** `needs` looks similar; there is no resumable handler.
- **Go:** structured concurrency (`scope`/`fork`) instead of free goroutines; errors checked by the compiler.

## Sources

- Repo `anomalyco/blood` @ `v0.0.30`: `docs/guide/{language,ownership,effects,concurrency,testing}.md`, `docs/features/ownership-spec.md` (rules 1–16), `.github/SECURITY.md`
- `compiler/own/sig.blood:6`, `compiler/own/flow.blood:4`, `compiler/runner/selected_test_exec.blood` (engine selection), `pkg/core/query.blood:5,42`
- `../research/experiments.md` (runs), `../research/external-evidence.md`
