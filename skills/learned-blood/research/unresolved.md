# Unresolved / coverage notes — Blood 0.0.30

## Inspected
Docs listed in `docs-analysis.md`; compiler areas in `source-analysis.md`; about 35 small packages in `experiments.md`, on the VM and natively on Windows; all 44 advisory titles and the ownership ones in full.

## Not run
1. Sanitizers, `--guard`, `--fuzz`, `blood bench`, `blood profile`, PGO/LTO.
2. HTTP client/server, UI, terminal UI, crypto/TLS packages, Wasm beyond hello.
3. Data races, cancellation under load, long-running parallel programs. Only a CPU-bound `par_map` was run on real threads.
4. Whether any variant of the nested-`mut` argument bug (`pitfalls.md` §1) reaches a memory fault rather than a wrong value. About a dozen shapes were tried, two under `--guard`, and none did; `--asan` not tried.
5. macOS and Linux. All local results are Windows x86-64.
6. Large-scale claims: 0.2 s check on 3.6M lines, slow builds at 1M lines, 2.37× ripgrep.

## Unconfirmed
7. Rust's refusal of the disjoint-field call: stated by Blood's spec and consistent with Rust's signature-based rules; no Rust compiler here to run it.
8. "An optional SMT contract prover is being discussed": ChatGPT only.
9. Whether the nested-`mut` fault is known to the maintainers: issue search found nothing, and it was not reported. Development-branch behaviour in general was read, never built.

## Intentionally skipped
10. Guides `ui`, `tui`, `telemetry`, `style`, `naming`; `docs/style.md`, `docs/releasing.md`; skill reference `packages.md`; most of `std` and `pkg` source (over 2M lines); back ends and linkers.
11. Open issues (about 3,880): only keyword searches for soundness, miscompile, use-after-free and Windows.

## Volatile
Everything version-specific. Refresh before relying on this if the installed version is not 0.0.30.
