# Eval fixtures — Blood 0.0.30

Answered **using only `references/`** (2027-01-02). Gaps found are listed under the implementation check; both were fixed.

## Known-answer questions

1. **Q:** A view of `g.name` is live and you call `advance(mut g)`, which only writes `g.score`. Does it compile? And `rename(mut g)`?
   **A:** The first yes (Rust refuses it), the second is `live_view`. — `api.md` Ownership, `mental-model.md` idea 1.

2. **Q:** Why can editing only a function's body break its callers?
   **A:** Result origins and written places are inferred from the body into a summary that callers are checked against. Pin with `from { .. }`. — `mental-model.md` idea 1, `compiler-internals.md`.

3. **Q:** What is wrong with `both(p, bump(mut p))`?
   **A:** It compiles, but `both` sees `p` after the bump. Move the `mut` call to its own line or pass `p.clone()`. — `pitfalls.md` §1.

4. **Q:** `blood test --engine vm` says "host effects require native execution". Why?
   **A:** The test reaches something like `MemFs` or `Stdio.Capture`, which the VM doesn't run. Drop the flag and have Clang plus a linker. — `pitfalls.md` §8, `mental-model.md` engines table.

5. **Q:** What do `300u64.to_u8()` and a NaN converted to `u64` give?
   **A:** 44 (wraps) and 0 (saturating conversion). — `api.md` Types.

6. **Q:** Does `requires b > 0` prove the function is never called with 0?
   **A:** No, it is a run-time check; only calls that visibly always break it are refused. — `mental-model.md` checks.

7. **Q:** Is `bgrep` faster than ripgrep?
   **A:** It depends: 2.37× on the vendor's log, 3.4× and 2.0× in some independent runs, but 1.5–1.9× *slower* in others. — `performance.md`.

8. **Q:** `let x = []` then `type variable still open`. Fix?
   **A:** `Vec.new<T>()`. — `pitfalls.md` §4.

9. **Q:** What exit code does `blood test -k typo` give?
   **A:** 2 (no match). — `pitfalls.md` §12.

10. **Q:** Which Windows commands work without LLVM and the Build Tools?
    **A:** `check`, `lint`, VM tests and `build --emit ir`. — `pitfalls.md` §11.

## Implementation check

**Task:** Word-frequency library with a stop-word service, a wrapping layer, JSON output, a typed error, a precondition and a property test.
**Result:** Written from `references/` alone, kept as `examples/wordfreq/`. The first version was refused once: `v.pop()` fails with `NotFound` instead of returning an `Option`. A companion snippet was refused because a test shared its name with a function. Neither was in `references/`; both were added (`api.md` Collections, `pitfalls.md` §4). After that fix, `blood check` is ok and 4 of 4 tests pass, on the VM and natively.

## When-NOT-to-use check

**Q:** Give a concrete scenario where Blood is the wrong choice.
**A:** A multi-tenant service parsing untrusted input, chosen for memory safety: at least eight high-severity memory-safety advisories came from safe code in the first weeks, and the checker has admitted gaps. Use Rust. — `decision-guide.md` "Do NOT use it when" #2, consistent.
