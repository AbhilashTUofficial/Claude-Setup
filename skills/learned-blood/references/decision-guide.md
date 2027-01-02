# Decision guide — Blood 0.0.30

**Default answer today: use it to learn, prototype or build throwaway tools; do not ship something other people rely on.** (**Judgment**; the hands-on reviews by Sulat and Bitdoze conclude the same)

## Do NOT use it when

1. **The code must keep compiling.** No backward compatibility before 1.0, near-daily releases, old forms deleted outright. Between the 0.0.30 tag and the development branch a day later there were 1,004 commits, including replacing `http.App` and `std.tasks.PoolTasks`. (**Verified**)
2. **Memory safety is the reason you are choosing it** (untrusted input, multi-tenant services). 44 security advisories were published 25 Dec 2026 – 1 Jan 2027, at least eight of them high-severity memory-safety bugs reachable from *safe* code. They were fixed fast, but the policy still lists the checker as having known gaps. Use Rust.
3. **You need crypto or TLS you can defend in an audit.** Pure-Blood crypto/TLS is unaudited by its own label. `crypto.awslc`/`tls.awslc` wrap AWS-LC but the bindings are unaudited too. Terminate TLS in front (Caddy, nginx).
4. **Windows is your main platform.** x86-64 support is "experimental throughout 0.x". Needs LLVM *and* Visual Studio Build Tools + Windows SDK; no `blood rewrite`, `blood update` or toolchain pin download.
5. **Your loop is dominated by producing binaries of a very large program.** The vendor's own numbers: after a one-line edit in ~1M lines, check is ~0.08 s but a runnable build is ~9.5 s, about 13× slower than Rust.
6. **You need the wider ecosystem**: third-party libraries, hiring pool, debugger/IDE maturity, or upstream contributions (outside pull requests are not accepted).
7. **You want proofs about your code.** Contracts are run-time checks; the model checker covers finite hand-written models.

## Reasonable uses

- Small CLIs, browser/WebAssembly toys, internal experiments you could rewrite in a day.
- Trying an agent-first workflow: fast `blood check`, compact output, bundled `SKILL.md`, effect fakes for tests.
- Studying language design: inferred borrow summaries, per-field mutation effects, effect-as-service, content-addressed compilation.
- Using finished tools written in it (`bgrep`, `bfd`, `bjq`) without writing any Blood. Measure on your own data first.
- Modelling a concurrent protocol with `pkg/verify` beside code written in another language (the Mast project does this).

## Against the alternatives

| Need | Prefer | Why |
|---|---|---|
| Production systems code | Rust | Same goal, mature checker, stable language, ecosystem |
| Small services, fast team onboarding | Go | Stability, tooling, libraries |
| Low-level control, C interop | Zig or C | More mature interop; note Zig is pre-1.0 as well |
| Real algebraic effects with resumption | Koka / Effekt | Blood's `needs`/`provide` does not resume |
| Proofs about code | Dafny, Lean, F*, Verus | Blood has no general prover |
| Agent-written throwaway tool, macOS/Linux | Blood is fair game | Fast feedback, effects faked in tests |

## If you go ahead

- Pin the exact version, and budget time for each upgrade (`blood guide upgrading`).
- Use the docs that ship with the compiler (`blood guide <topic>`, `~/.blood/share/blood/`). The README and website follow the development branch.
- Use the latest release: only it and the `dev` branch get security fixes.
- Put `caps: [..]` on every package of yours; leaving it out allows everything for local packages.
- Keep TLS and secrets outside the Blood process.
- Test ported code on data unlike the benchmark's: in one trial two of six AI ports passed every check by skipping real string comparison.

## Sources

- Repo @ `v0.0.30`: `README.md`, `.github/SECURITY.md`, `docs/windows-bootstrap.md`; advisories via the GitHub API, 2027-01-02
- `github.com/anomalyco/blood-benchmarks` README (compile-scale and losses; labelled exploratory)
- Sulat, 2026-12-23, `https://news.sulat.com/2026/12/23/blood-compiler/`; The Register, 2027-01-01; Bitdoze hands-on, 2026-12-24
- Details and weighting: `../research/external-evidence.md`
