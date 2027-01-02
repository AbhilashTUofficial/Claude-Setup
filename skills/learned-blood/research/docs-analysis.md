# Docs analysis — Blood (retrieved 2027-01-02)

Baseline `v0.0.30` (`c28f0905`); HEAD `dc13cb11` (2027-01-01 20:13 -0800), 1,004 commits later.

## Read in full or nearly so
README, AGENTS.md, CONTRIBUTING, `.github/SECURITY.md`; `skills/blood/SKILL.md` and its `references/{language,traps,errors}.md`; `docs/guide/{README,language,ownership,effects,concurrency,testing,perf,traps,packages,ffi,bytes,resilience,upgrading(first 60 lines)}.md`, `http.md` (most); `docs/{compiler-workflow,invariants,blood-defaults,windows-bootstrap,targets}.md`; `docs/features/ownership-spec.md`; release notes 0.0.30 and part of the pending 2027.1.1.

## Key documented facts
- "early pre-alpha… no backward compatibility before 1.0"; MIT; outside pull requests not accepted; issues welcome.
- Platforms: macOS 15+ arm64, Linux x86-64 (v3/AVX2) and arm64, Windows x86-64 experimental; Wasm targets; iOS/Android static libraries.
- SECURITY.md: "the ownership checker is early pre-alpha and still accepts some unsafe programs"; contracts "are not proofs"; `std.Map` "has a predictable hash"; `allow_ffi` "is not a sandbox"; only latest release and `dev` get fixes.
- ownership-spec rule 5: a `mut` call conflicts only with what it can change, "Rust refuses both". Rule 7: arguments run left to right, then a **first** `mut` argument is taken; later-position `mut` arguments are locked from the start. Rule 15 (stored capturing closures) is not built.
- FFI guide: a buffer is freed after last use even if C holds the pointer; pin with `defer keep(v)`.
- Packages: `caps` omitted = all for local packages, none for fetched ones.

## Release vs development branch
`std.tasks.PoolTasks` → `std.tasks.Tasks.Live`; `http.App` → `Routes` with `pkg/http` split into `http`, `http.client`, `http.server`, `http.files`; `Package.batches` and `Workspace.default` removed; typed `catch` arms `e: T =>`; zero-field struct values without braces; new `backend/`, `linker/` trees; new packages (s3, jsonschema, ipc, humanize, jwt.http). Next version is calendar-numbered 2027.1.1. The website and README describe the development branch.

## Docs vs reality
- Hint for `u32 + u64` suggests the narrowing `.to_u32()`, which wraps.
- ownership-spec promises that the same place passed twice, once `mut`, is refused. That holds for direct passing, not for a nested call `f(p, g(mut p))` (see experiments §aliasing).
- `pkg info` in 0.0.30 reads only the lockfile/workspace.
