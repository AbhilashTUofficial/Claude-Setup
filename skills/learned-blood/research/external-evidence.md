# External evidence — Blood (retrieved 2027-01-02)

Weighting: primary (repo, advisories) > hands-on third party > press > ChatGPT.

## Security advisories (primary)
44 published 2026-12-25 to 2027-01-01: 2 critical, 22 high, 15 medium, 5 low. Every one lists a fixed version.
- High-severity memory safety from safe code (8): 3fm7-8g2x-5g6g, g3q9-9p8c-499c, grfh-x6xf-757m, 7v7q-6j9q-867j, 8f2p-m5hr-pj66 (fixed 0.0.24), p33w-9c3h-p5cv (0.0.21), hfm9-25p7-gm9h (0.0.20), q6xh-4cr9-gqgc (0.0.30).
- Critical: q227-638j-wvfx (bsqlite passes SQL format strings to `vsnprintf`), mq3g-3x9j-x2rh (`tls/awslc` missing digest and key-size checks), both fixed 0.0.29.
- Others worth knowing: capability bypass through derive helpers (2vp4, cjp6), unseeded maps (rfwf, v33x, g8fj), a Windows installer path issue (6gpg, fixed 0.0.29).
- Reading: many published in a week shows both immaturity and active auditing. (**Judgment**)

## Independent, hands-on
- **Sulat**, JP Caparas, 2026-12-23, 0.0.19, Linux, `https://news.sulat.com/2026/12/23/blood-compiler/`. Six AI models ported a Rust B-tree; two beat it; translated back to Rust those designs were as fast or faster. Two ports skipped real string comparison and failed on other keys. Small-project check and build faster than Rust. Advises playing, not shipping. Author discloses an OpenAI/Firecrawl/Devin ambassador role; results within ~15% are noise.
- **Bitdoze**, 2026-12-24, 0.0.22, Ubuntu, `https://www.bitdoze.com/blood-programming-language/`. `bgrep` slower than ripgrep on a 50 MB log and a source tree, 2× faster on 472 MB. Could not build a UI app on Linux outside the Blood repo. "Not for production services."
- **Mast** project, `https://github.com/metalsharp/mast/blob/main/docs/blood.md`, 0.0.19. Uses Blood for byte-processing functions and `verify` models; 1.5M fuzz rounds on cabinet readers without a trap; documents the nested-`mut` argument fault; avoids Blood's crypto.

## Press
- **The Register**, 2027-01-01, `https://www.theregister.com/devops/2027/01/01/meet-blood-an-agent-first-programming-language-coders-actually-enjoy/5318776`. Repeats vendor figures; says not near production; quotes a Python parser rewrite 1.5× faster in Blood, then 2× faster in Rust.

## Vendor benchmarks
`github.com/anomalyco/blood-benchmarks` README: v0.0.17 receipts on a shared 8-vCPU cloud VM, self-labelled "exploratory"; 6 of 41 suites have results in the table, of which 1 is "qualified". Publishes losses.

## ChatGPT cross-check (temporary chat, free tier; low trust)
Asked to challenge four claims and find independent evidence. It agreed with all four (inferred summaries; disjoint-field call; services rather than resumable handlers; run-time contracts and finite models), so that is weak corroboration only. All four are also supported by the docs or local runs. Its leads (Sulat, The Register, Mast, the advisory) were useful and each was opened and checked. Its statement that there was "a serious ownership-checker soundness bug" understates it: there were at least eight. It also said an optional SMT contract prover is under open discussion: not checked.

## Not read
- `capitalandcompute.net`: blocked automated access (HTTP 403).
- Flavio Copes, essamamdani.com, The New Stack: found, not used.
