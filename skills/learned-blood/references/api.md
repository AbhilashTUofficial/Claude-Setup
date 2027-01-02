# Language and CLI cheat sheet — Blood 0.0.30

Every snippet marked ✔ was compiled and run (VM, and natively on Windows). Exact signatures: `blood show --docs std.Vec.get`, `blood map --sig std/bytes.blood`. Don't guess names; look them up.

## Contents
- [Shape of a program](#shape-of-a-program)
- [Ownership](#ownership)
- [Failures](#failures)
- [Services, layers, capabilities](#services-layers-capabilities)
- [Types, contracts, numbers](#types-contracts-numbers)
- [Concurrency](#concurrency)
- [Tests](#tests)
- [Manifest and packages](#manifest-and-packages)
- [CLI](#cli)
- [Not in the language](#not-in-the-language)

## Shape of a program

```blood
namespace hello                                   // no imports: use full paths (std.sys.Stdio)

pub fn greet(name: str) -> str { "hello, $name" } // "$x" and "${expr}" interpolate

pub fn main() needs { std.sys.Stdio } fails { std.sys.IoError } {
    std.sys.Stdio.write_out("${greet("world")}\n")?
}
test "greets" { assert greet("blood") == "hello, blood" }
```
`let` is mutable. The last expression is the value. `if`/`match` are expressions. Leading-dot variants (`.Some(x)`) use the expected type. Write `pub`/`priv` explicitly. Only `//` and `///` comments.

## Ownership

| Write | Meaning | Error if wrong |
|---|---|---|
| `f(s: str)` | read borrow (default) | `cannot_mutate_immutable_borrow`, `moved_read_param` |
| `f(mut g: G)` … `f(mut g)` | exclusive write | `live_view`, `call_aliases` |
| `f(move s: str)` … `f(move s)` | takes ownership | `use_after_move` |
| `let w = v[0]` | a view of the element, not a copy | `live_view` if `v` changes while `w` is used |
| `-> view str from { a, b }` | result may point into `a` or `b` (optional; inferred) | `view_escapes` |
| `.clone()` / `.to_owned()` / `.to_vec()` | own a value / a `view T` / a slice | |
| `linear struct T` | must be consumed exactly once | `linear_not_consumed` |
| `@derive(Copy)` | copied implicitly | |

✔ Accepted, though Rust refuses it: a view of one field survives a `mut` call that only changes another.
```blood
fn advance(mut g: G) { g.score += 1 }
let w: view str = g.name
advance(mut g)          // ok; rename(mut g), which writes g.name, is `live_view`
w.len()
```
You may move a field out of a `mut` parameter if you put a value back before every exit (no `mem::replace`).

## Failures

```blood
fn load(p: str) -> Cfg needs { std.sys.Fs } fails { std.sys.IoError, std.Malformed, BadCfg } { .. }
let a = load(p)?                                  // propagate
let b = parse(s) ?? 0                             // default
let c = parse(s) catch { NotFound {} => fail BadCfg { .. } }
try { .. } catch { E.A { line } => .., std.Malformed { .. } => .. }   // exhaustive
let r = try parse(s)                              // Result<T, E>
```
`defer` runs last-in-first-out on every exit; `errdefer` only when failing (✔ `"d2 e d1 "`). Exit codes of a built program: uncaught failure 1, trap 101 (✔).

## Services, layers, capabilities

```blood
service Greeter { fn greet(name: str) -> str; }
layer Greeter.Plain: Greeter { fn greet(name: str) -> str { "hi $name" } }
layer Greeter.Loud: Greeter needs { Greeter } { fn greet(name: str) -> str { "${Greeter.greet(name)}!" } }
fn welcome() -> str needs { Greeter } { Greeter.greet("ada") }
provide { Greeter.Plain, Greeter.Loud } { assert welcome() == "hi ada!" }   // ✔ a layer that needs its own service wraps the base
```
Standard ones: `std.sys.{Fs, Net, Env, Stdio, Clock, Random, Process}`. Fakes: `std.sys.MemFs`, `std.sys.Env.Test`, `std.sys.Stdio.Capture`, `std.sys.Clock.{Fixed, Test}`, `std.sys.Random.Fixed`. On the VM only `Clock.Fixed` ran; `Clock.Test`, `MemFs`, `Env.Test` and `Stdio.Capture` need native tests, where all passed ✔.

## Types, contracts, numbers

```blood
type Percent = u64 where self <= 100              // Percent.check(n) -> Option; Percent(n) traps
fn div(a: u64, b: u64) -> u64 requires b > 0 ensures { r => r <= a } { a / b }
@derive(std.Json, Eq, Show, Default) struct Cfg { name: str = "x", port: u64 = 80 }
std.json.decode<Cfg>(text)?   std.json.encode(c)
const TABLE: [u64; 5] = squares()                 // ordinary function, run at compile time
```
- Arithmetic traps on overflow in every build; `@overflow(wrap)` per function or `.wrapping_add`.
- No `as`. `n.to_u8()` between integers **wraps** (✔ 300 → 44, -1 → `u64.MAX`). Float → int **saturates**, NaN → 0.
- Comparing `u32 < u64` works; adding them is `type_mismatch`: widen the smaller one.

### Collections: which calls fail, which return `Option`
(signatures from `blood show`, 0.0.30)

| Call | Result |
|---|---|
| `v[i]` | view; traps `bounds_check` |
| `v.get(i)`, `v.pop()`, `v.remove(i)` | `fails { NotFound }` |
| `v.push(x)`, `v.truncate(n)`, `v.sort_by { a, b => .. }` | no failure |
| `m.get(k)` | clones, `fails { NotFound }` |
| `m.lookup(k)` | clones, `Option<V>`: use with `is .Some(x)` |
| `m.insert(k, v)` | replaces; takes ownership |
| `m.remove(k)` | `Option<V>`; moves the last entry into the hole |
| `s.split_once(sep)` | `Pair { before, after }`, `fails { NotFound }` |

`for x in v`, `for x in mut v`, `for i in 0..n`. No `.iter()`.

## Concurrency

```blood
scope { let t = fork { work() }; std.tasks.Task.join_ok(move t) }
let s = race { { slow()? }, { fast()? }, }
let got = try { with_timeout(std.time.millis(5)) { std.tasks.sleep(std.time.millis(50))?; 1u64 } } catch { _ => 0 }
std.tasks.par_map(v, { x => x * x })              // keeps order
```
✔ under `provide { std.tasks.Tasks.Deterministic } { .. }` (virtual time). Real threads ✔: `provide { std.tasks.PoolTasks } { .. }` in 0.0.30 (`BLOOD_THREADS` sets the width), renamed `std.tasks.Tasks.Live` on the development branch. Channels: `std.sync.Channel.new<T>(cap)`, `send`, `recv`, `close`, then `release(move ch)`.

## Tests

```blood
test "name" { assert f(1) == 2 }                                   // failure prints both values
test "prop" (seed: u64, mut t: std.Tape) { let n = t.pick(1000); assert .. }   // 8 seeds, shrinks, prints a bt1_ token
```
Live in `*_tests.blood` beside the code (or inline). `?` and `provide` are allowed. `@tag`, `@skip`, `@timeout(ms: 500)`.

## Manifest and packages

```blood
Package {
    name: "ledger"
    entry: "ledger.main"
    caps: [.Env, .Fs, .Stdio]
    deps: [Dep { name: "sql", source: .Blood, caps: [.Clock] }]
    test_deps: [Dep { name: "verify", source: .Blood }]
}
```
`source: .Blood` = first-party package at the compiler's own tag; also `.Git { url, tag }`, `.Path { path }`. After editing deps run `blood pkg lock`. Transitive packages that need host access need a `Grant { via: [..], source, caps }`; `blood pkg add NAME --dry-run` prints them. Capabilities: `.Fs .Net .Process .Env .Stdio .Tty .Clock .Random .Db .Scheduler`.

## CLI

| Command | Note |
|---|---|
| `blood new NAME` / `check` / `lint` | run **inside** the package; no Clang needed |
| `blood test [-k TEXT] [--engine vm\|native] [--failed]` | no match or a refused test exits 2; a failed one exits 1 |
| `blood test --replay bt1_…`, `--fuzz 30s`, `--trace TEST` | reproduce, search, step through |
| `blood run`, `blood build app.main -o out [--release]` | need Clang and a linker |
| `blood build … --emit ir` | LLVM IR without Clang ✔ |
| `blood build … --target wasm32-wasip1` | ✔ ran in Node's WASI; WASI gives stdio only; use Clang 19+ (18 failed for a reviewer) |
| `blood show --docs SYM`, `blood map --sig PAT` | look up real signatures |
| `blood guide TOPIC` | docs matching the installed version |
| `blood pkg search\|add\|lock\|why` | |
| `blood bench`, `blood profile` | |

## Not in the language

`let mut`, `as`, imports, block comments, `dyn`/trait objects, associated types, generic trait methods, arithmetic operator overloading, `Vec.iter()`, storable closures that capture, global mutable state, async/await, macros (use `@derive` and compile-time functions).

## Sources

- Bundled skill and guides @ `v0.0.30` (`skills/blood/SKILL.md`, `references/language.md`, `docs/guide/*.md`)
- Runs: `../research/experiments.md`; runnable copies in `../examples/`
