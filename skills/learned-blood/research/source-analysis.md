# Source analysis — Blood @ v0.0.30

Selective reading of a ~3.6M-line repository (vendor figure). Line numbers are for the tag.

| Topic | Where | Finding |
|---|---|---|
| Loan sources | `compiler/own/flow.blood:4` `enum LoanSource` | External, FrameLocal, Reborrow, LentHeap, MoveParamStorage, CopiedStrParam, Arena, ScopedCell, SplitHalf, Static |
| Function summaries | `compiler/own/sig.blood`, `compiler/own/sig/scc.blood` | two-phase fixed point over recursive groups (ascending may-sets, then descending must-sets); `MAX_SCC_ROUNDS = 256` at `sig.blood:6`; `scc.blood:1430` fails `Unsupported { FixedPoint }` when exhausted |
| Ownership diagnostics | `compiler/own/check.blood:20` `enum Why` | reason codes behind `live_view`, `view_escapes`, … |
| IR conventions | `compiler/bir/types.blood:25,28,730` | ParamConvention, Overflow, Bounds |
| Prover | `compiler/prove/README.md`, `verify_bir.blood`, `kernel.blood`, `domain.blood` | "a certificate-checking verifier, not a proof assistant"; `Mode.Infer`/`Mode.Check`; `VerifiedUnit` token required for direct emission; no `assume`; SMT only offline as a soundness oracle |
| Query engine | `pkg/core/query.blood:5,42`, `compiler/query/`, `compiler/store_v2/` | `Phase` enum, `trait Reads` records dependencies, per-facet digests |
| Test engine choice | `compiler/runner/selected_test_exec.blood` `vm_only_reason`, `selected_engine` | source of "host effects require native execution" and of the VM/native rules in `compiler-internals.md` |
| Services | `std/sys*.blood`, `std/sim/*.blood` | standard services, fakes, simulated disk |
| Collections | `blood show std.Vec.pop` etc. | which calls fail vs return Option |

Folder sizes were measured on HEAD, not the tag: std 579k lines, pkg 1.85M, 3,438 `_tests.blood` files; drive 343k, llvm 218k, check 187k, query 184k, emit 182k, own 138k, eval 115k, drive_core 107k, prove 94k.
