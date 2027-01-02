# Patterns — Blood 0.0.30

## Contents
- [Small CLI](#small-cli) · [Group and sort](#group-and-sort) · [Swap the outside world in tests](#swap-the-outside-world-in-tests) · [Property test](#property-test) · [Model-check a protocol](#model-check-a-protocol) · [SQLite](#sqlite) · [Calling C](#calling-c) · [Retries and limits](#retries-and-limits) · [Working loop for an agent](#working-loop-for-an-agent)

## Small CLI
Pure core, thin `main`: the core has no `needs`, so its tests run on the VM without Clang. `main` returns `u8` as exit code and handles every failure in one `catch`.
```blood
pub fn main() -> u8 needs { std.sys.Env, std.sys.Fs, std.sys.Stdio } {
    let path = std.sys.Env.var("LEDGER") ?? "ledger.csv"
    try {
        let rows = balances(std.sys.Fs.read_text(path)?)?
        std.sys.Stdio.write_out(render(rows))?
        0
    } catch {
        LedgerError.BadLine { line } => { std.sys.Stdio.eprintln("line $line: expected account,cents"); 2 }
        LedgerError.OutOfRange { line } => { std.sys.Stdio.eprintln("line $line: amount out of range"); 2 }
        std.Malformed { .. } => { std.sys.Stdio.eprintln("$path is not UTF-8"); 2 }
        std.sys.IoError { path: p, .. } => { std.sys.Stdio.eprintln("cannot read $p"); 1 }
    }
}
```
Full program and tests: `../examples/ledger/`. For real argument parsing use `pkg/cli` (`@derive(cli.Command)`).

## Group and sort
Keep an index map plus a `Vec`; don't hold a view into the `Vec` while pushing.
```blood
if index.lookup(key) is .Some(i) { out[i].count += 1 } else { index.insert(key.clone(), out.len()); out.push(Row { key, count: 1 }) }
out.sort_by { a, b => match b.count.cmp(a.count) { .Equal => a.key.cmp(b.key), o => o } }
```
Don't rely on `Map` order after `remove` (the last entry moves into the hole).

## Swap the outside world in tests
```blood
test "main end to end" {
    provide { std.sys.Env.Test, std.sys.MemFs, std.sys.Stdio.Capture } {
        std.sys.Env.Test.set("LEDGER", "/l.csv")
        std.sys.write_text("/l.csv", "ada,5\n")?
        assert main() == 0
        assert std.sys.Stdio.Capture.stdout_text()? == "ada: 5 (1)\n"
    }
}
```
✔ passes natively; the VM refuses it. Use `std.sys.Clock.Fixed` when a pure test only needs a time.

## Property test
```blood
test "sum is preserved" (seed: u64, mut t: std.Tape) {
    for _ in 0..t.pick(20) { .. t.pick(2001) .. }
    assert total(rows) == want
}
```
A failure shrinks (seen: 535 → 1) and prints `bt1_…`; rerun with `blood test --replay TOKEN`.

## Model-check a protocol
Write the protocol as a small state machine: `impl verify.Model<State, Action> for M` with `init`, `actions`, `step -> Option<State>`, `check`; plus `verify.Named<Action>`. Then
```blood
let sp = verify.spec<Lock, S, Act>(Lock { atomic: true })
assert sp.try_explore(.{ name: "lock" }).verdict is .Proved { .. }
```
Always add the broken variant and assert `.Violated`, so you know the model can fail. Full file: `../examples/lock-model/`.

## SQLite
`@derive(sql.Row)` on a struct, `sql.exec`, `sql.query_as<Order>(text, [sql.int(100)])`, layer `sql.sqlite.Memory` in tests. The manifest needs caps on both deps and one `Grant` (run `blood pkg add sql.sqlite --dry-run` to print it). ✔ natively; the first compile took over two minutes, so raise CI timeouts.

## Calling C
```blood
extern service Stats { fn mean(xs: [f64]) -> f64 = "stats_mean" }   // a slice passes (pointer, length)
```
Manifest: `ffi: Ffi { symbols: ["stats_*"], common: Link { c_sources: ["stats.c"] } }`. If C keeps a pointer past the call, pin the value: `defer keep(v)`, with `fn keep<T>(_v: T) {}`, because values die at last use. ✔ The repository's `examples/c-library`, including a C-to-Blood callback, passes.

## Retries and limits
`pkg/schedule` (`exponential(..).jittered(.Full)?.capped(..)?`, `retry(sched, seed, op)`), `pkg/ratelimit`, `pkg/pool`, `std.sync.Semaphore`, `SingleFlight`. There is no circuit-breaker package. Documented only.

## Working loop for an agent
1. `blood guide language` and `blood show --docs NAME` before writing; don't port Rust by reflex.
2. Edit → `blood check` → read the *first* rejection; its hint is usually right (exceptions in `pitfalls.md`).
3. `blood test -k NAME --engine vm` for pure code, plain `blood test` before finishing.
4. `blood lint`, then run on data that doesn't look like your fixtures.

## Sources
- `docs/guide/{effects,testing,ffi,resilience,packages}.md`, `examples/c-library`, `examples/llm-gateway`, `pkg/verify/README.md` @ `v0.0.30`
- `../research/experiments.md`
