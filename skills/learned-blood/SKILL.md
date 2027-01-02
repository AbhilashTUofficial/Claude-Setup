---
name: learned-blood
description: "Compiled knowledge of the Blood programming language 0.0.30 (blood-lang.org, github.com/anomalyco/blood): ownership without lifetimes, needs/provide services, fails errors, package caps, VM vs native tests, the blood CLI, compiler internals, known safety gaps, Windows setup. Use when reading, writing, debugging or evaluating Blood code, or deciding whether to use Blood instead of Rust, Zig or Go."
metadata:
  knowledge_schema_version: 1
  learned_skill: true
---

# Blood

A pre-alpha, self-hosted systems language (LLVM native + WebAssembly, no GC) built so that AI agents get a full verdict in well under a second. Signatures state what a call can do: parameters **borrow by default**, `mut`/`move` appear in the signature *and* at the call, `needs { Service }` lists effects (satisfied by `provide { Layer }`), `fails { E }` lists errors. Borrow relationships are **inferred from bodies**, so there are no lifetimes, but editing a body can break a caller. `let` is already mutable. Arithmetic, bounds and contracts trap in release too. Pure code runs on a built-in VM; anything touching the host needs Clang and a linker.

Two facts to keep in front of any recommendation: nothing is stable before 1.0, and the checker by its own security policy "still accepts some unsafe programs".

Studied at `v0.0.30` (commit `c28f0905`) as of 2027-01-02, with a look at the development branch `dc13cb11`. See `metadata.yaml` for provenance and `research/unresolved.md` for what is *not* covered (HTTP, UI, sanitizers, large projects, macOS/Linux). Samples were run on the VM and natively on Windows x86-64 with LLVM 23.1.7.

## When to use this / when not to

Use for writing or reading Blood, explaining its ownership or effects, or judging whether to adopt it. Not for production adoption advice beyond `references/decision-guide.md`, and not for the unrelated `jkindrix/blood` language.

**This moves almost daily.** If `blood --version` is not 0.0.30, trust `blood guide <topic>` and `blood show --docs <symbol>` over these files.

## Reference files

Read only what the task needs.

- `references/mental-model.md` — five ideas that explain most behaviour; VM vs native; what each check does not promise; coming from Rust/Zig/Koka/Go
- `references/decision-guide.md` — when NOT to use it, reasonable uses, alternatives
- `references/api.md` — syntax, ownership table, failures, services, collections, concurrency, manifest, CLI
- `references/patterns.md` — CLI shape, fakes in tests, property tests, model checking, SQLite, C, agent loop
- `references/pitfalls.md` — symptom → fix, including a silent wrong-value bug with nested `mut` calls
- `references/performance.md` — who measured what, and how far to trust it
- `references/compiler-internals.md` — pipeline, ownership summaries, IR, prover, incremental engine
- `examples/README.md` — three small programs, compiled and run natively

Do not read `research/` for ordinary questions — it is the cited raw evidence, useful only when `references/` does not answer.

## If this feels stale

Check `freshness` in `metadata.yaml`. If it says `aging` or `stale`, or a newer release is installed, say so and suggest `/knowledge-forge refresh blood`.
