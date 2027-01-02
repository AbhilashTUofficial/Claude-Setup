# Performance: what is known — Blood 0.0.30

Each row says who measured it. Treat all of it as early numbers on moving software.

## Measured here
Windows 11, Ryzen 7 7445HS (6 cores), Blood 0.0.30, LLVM 23.1.7. Small programs, a laptop, few runs: indications, not benchmarks.

| What | Result |
|---|---|
| Sieve to 50M, `--release`, bounds and overflow checks on, vs the same C at `clang -O3 -march=x86-64-v3` (7 interleaved runs) | 369 ms vs 363 ms median: a tie |
| 8 CPU-bound jobs, `PoolTasks` vs sequential (5 runs) | 104 ms vs 625 ms: 6.0× on 6 cores, same results |
| One-line edit in an 74-line CLI: `check` / `build` / `test` (4 edits) | 0.57 s / 2.6 s / 4.7 s |
| Rerunning unchanged tests | 2.2 s natively; pure ones are reused (`cached=5`) |
| `hello` size, release | 107 KB `.exe`; 7.7 KB WASI module |

The 0.03 s check others report on Linux was not seen here: about 0.5 s of each command looks like fixed start-up cost on this machine. (**Judgment**)

## Measured by others

| Claim | Source | Independent? | Read it as |
|---|---|---|---|
| ~0.2 s check after a one-line change in 3.6M lines | README | vendor | plausible; not reproduced |
| One-line edit, ~1M lines: check 0.078 s vs `cargo check` 0.54 s | `blood-benchmarks` compile-scale (n=3, provisional) | vendor | checking is the strength |
| Same edit, runnable build 9.5 s, ~13× slower than Rust | vendor number, reported by Sulat | vendor, unflattering | linking/codegen of huge programs is the weakness |
| Small programs: check 0.03 s vs 0.15 s; build 2.0–2.4 s vs 6.1–6.4 s (Rust at max optimisation) | Sulat | yes | small projects are quick both ways |
| `bgrep` 2.37× faster than ripgrep on a 50 MB log | website | vendor | **does not generalise** ↓ |
| `bgrep` vs ripgrep: 3.4× faster on one log | Sulat (Linux, 4 cores) | yes | |
| 50 MB log ripgrep 1.9× faster; source tree ripgrep 1.5× faster; 472 MB log `bgrep` 2.0× faster | Bitdoze (Linux, 8 cores) | yes | sign flips with machine and size |
| B-tree ports: 2 of 6 beat Rust original | Sulat | yes | translated back to Rust they were as fast or faster: the **redesign** won, not the language |
| PNG decode 3.24× libpng; zlib 1.27× libdeflate; LZ4 0.94×; 5 small kernels 0.98× of clang | `blood-benchmarks`, v0.0.17, shared VM, "exploratory" | vendor | roughly C-class; most of 41 suites have no published result |
| Wasm modules 25–27% smaller than Rust (gzipped) | wasm bench README | vendor | |

**Bottom line (Judgment):** generated code is in the same class as Rust/C because it is the same LLVM. The distinctive advantage is checking and test selection speed, not run time.

## Writing fast Blood (**Documented**)

- Measure first: `blood profile ENTRY --lines | --alloc | --static`; compare with `--against CMD` (paired runs, 6+) or `--save`/`--compare`.
- Release builds keep overflow checks. Compare with `rustc -C overflow-checks=yes`.
- `@overflow(wrap)` on a hot function, `@budget(max_heap_allocs: 0)` on a test wrapper to lock a property in.
- `str` holds up to 23 bytes inline; longer strings and `Vec` allocate; `.clone()` is always explicit, so grep for it.
- `[u8]` in, `Vec<u8>` out, `std.bytes.Bytes` to build; `Bytes.from_vec(move v)` and `into_vec()` do not copy.
- Default x86-64 target is v3 (AVX2). Use `BLOOD_CPU=generic` for old machines.

## Sources

- `docs/guide/perf.md`, `docs/guide/bytes.md`, `bench/README.md`, `bench/wasm/README.md` @ `v0.0.30`
- `../research/external-evidence.md` for links and dates
