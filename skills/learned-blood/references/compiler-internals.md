# How the compiler works — Blood 0.0.30

For reading or discussing the compiler. Not needed to write Blood. Everything here is **Verified-in-code** unless tagged.

## Pipeline

```
source → syntax, ingest → resolve → check, derive, eval/comptime
       → cfg → own (ownership) → prove → bir (typed IR) ─┬→ VM (const eval, pure tests)
                                                         └→ codegen/emit/llvm → clang → link
```
Supporting parts: `query`, `store_v2`, `codec` (incremental engine and on-disk store); `drive` (CLI), `runner` (tests), `diag`, `lint`, `lsp`; `dev`, `dev_x64`, `dev_arm64` (fast direct back ends for debug builds). The development branch also has new top-level `backend/` and `linker/` trees (in-house optimiser, code generators, ELF/Mach-O/Wasm linkers) that are **not** in 0.0.30.

Rough size on the development branch: std 579k lines, `pkg` 1.85M, about 3,400 test files. Largest compiler folders: drive, llvm, check, query, emit, own.

## Ownership without lifetimes (`compiler/own`)
1. Each function body is lowered to a control-flow graph, and loans are tracked through it (`flow.blood`). A loan has a source: outside data, a local's frame, a reborrow, heap lent by an owner, an arena, and so on (`enum LoanSource`, `flow.blood:4`).
2. The body is condensed to a *summary*: what the result may point into, which places are written, what is consumed (`sig.blood`).
3. Recursive groups are solved to a fixed point, at most 256 rounds (`MAX_SCC_ROUNDS`, `sig.blood:6`); running out is reported as unsupported (`sig/scc.blood:1430`), never assumed safe.
4. Callers are checked against the summary. That is why `advance(mut g)` only conflicts with views of fields it writes, and why body edits can break callers. (**Derived**)

This is whole-program-flavoured inference made affordable by caching summaries. Rust instead stops at the written signature, which is why it needs lifetimes and refuses the disjoint call.

## BIR (`compiler/bir/types.blood`)
Explicit about what later stages must not guess: `ParamConvention { Read, Inout, Move }` (:25), `Overflow { Trap, Wrap }` (:28), `Bounds { Checked, Proved, IndexMax }` (:730). Checks are removed only when marked proved.

## Prover (`compiler/prove`)
Verifies the IR and removes bounds, overflow and division checks it can discharge by numeric abstract interpretation. `Mode.Infer` upgrades a check to proved; `Mode.Check` re-verifies every claimed proof and fails `ProofInvalid` otherwise; direct emission needs a `VerifiedUnit` token that only the verifier creates. No SMT solver, no `assume`, no bypass flag; if it is unsure the run-time check stays. Its README calls it "not a proof assistant", and it does **not** prove your `requires`/`ensures`.

## Incremental engine
- A stage is `Stage<R>` over `trait Reads` (`pkg/core/query.blood:42`): reading a fact through it records a dependency.
- `Phase` (`pkg/core/query.blood:5`) lists the kinds of fact: `Expand, Members, Contract, Access, Check, Emit, Behavior, Link, Test, …`.
- Facts are split into facets with content digests (BLAKE3). Editing a body without changing its public facet stops invalidation at that function. A test verdict is reused while the behaviour digest of everything it reaches is unchanged.

## Choosing the test engine (`compiler/runner/selected_test_exec.blood`)
`--release` → release; guard/sanitizer → native; explicit `--engine` respected, unless host effects are reached, in which case `--engine vm` is refused; tests needing fibers, traces, search or taped replay → VM; otherwise host effects → native, `std.Tape` and ordinary pure tests → VM.

## Project conventions worth knowing
Changes are largely agent-written under `AGENTS.md`: one owner per concept, no compatibility layers, no new caches outside the store, fixes for outside reports rewritten from scratch. Outside pull requests aren't accepted; issues are.

## Sources
- Paths above @ `v0.0.30`; `compiler/README.md`, `compiler/prove/README.md`, `docs/invariants.md`, `docs/compiler-workflow.md`, `AGENTS.md`
- Notes: `../research/source-analysis.md`
