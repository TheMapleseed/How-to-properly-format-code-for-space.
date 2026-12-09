# NASA-Aligned Rust Toolchain and Compiler Guidance

## Overview

Peer to [`../C/compiler_specific_guidelines.md`](../C/compiler_specific_guidelines.md). NASA/JPL expect **warnings-as-errors**, pinned toolchains, and reproducible builds. This document states how to achieve that with **rustc / Cargo / rustfmt / Clippy**, and where Rust differs from GCC/Clang C flags.

Index: [`README.rst`](README.rst).

**Repository mechanical check (P10 intent):** in addition to Clippy/fmt, run:

```bash
tools/nasa_check.py path/to/flight.rs
```

That uses the **Rust peer engine** (`tools/checkers/rust_p10.py`), not Cobra. Cobra remains the C analyzer. See [`../docs/current_system_state.md`](../docs/current_system_state.md).

---

## 1. Toolchain pinning (mandatory)

| Item | Requirement |
|---|---|
| Edition | `2024` on all flight crates |
| Minimum rustc | **1.85+** (edition 2024 stable baseline) |
| Pinning | `rust-toolchain.toml` **and** `package.rust-version` / workspace `rust-version` |
| Lockfile | Commit `Cargo.lock` for flight binaries/workspaces |
| Channel | Stable for **build, test, clippy**; nightly only if explicitly adopted for **format-only** (see [`style_formatting.md`](style_formatting.md)) |

Example `rust-toolchain.toml`:

```toml
[toolchain]
channel = "1.85.0"
components = ["rustfmt", "clippy", "llvm-tools-preview"]
profile = "minimal"
```

Bump the pin deliberately; re-run WCET and regression evidence after compiler upgrades (codegen can change timing).

---

## 2. Cargo workspace accuracy notes

```toml
[workspace]
resolver = "3"
# edition = "2024" on members implies resolver 3 for packages;
# virtual workspaces must set resolver explicitly (shown above).

[workspace.package]
edition = "2024"
rust-version = "1.85"
```

**Do not** put `#![edition = "2024"]` in `.rs` sources—the edition belongs in `Cargo.toml`. Inner attributes in docs that suggest otherwise are illustrative only.

Flight profile:

```toml
[profile.flight]
inherits = "release"
panic = "abort"
lto = true
codegen-units = 1
overflow-checks = true
opt-level = "s"   # or "z"; document the choice vs WCET measurements
debug = false
strip = "symbols"
```

**LTO caveat**: Link-time optimization can improve size/speed but complicates WCET attribution and debug. Record whether flight evidence was gathered with the same LTO setting as the flown binary.

**Overflow checks**: Keeping them on matches defensive NASA practice; if disabled for hot loops, require a written numeric proof and tests.

---

## 3. Warning and lint policy (JPL “compile clean”)

| Layer | Policy |
|---|---|
| `rustc` | `deny(warnings)` on flight crates |
| Clippy | Deny panic/`unwrap`/`expect`/`todo`/`unimplemented`, undocumented unsafe, and cast lints elevated per [`style_formatting.md`](style_formatting.md) |
| rustfmt | `--check` in CI under the chosen stable or nightly-format policy |
| `cargo deny` | Licenses, bans, advisories, sources |

Illustrative CI:

```bash
cargo fmt --check
cargo clippy --workspace --all-targets --profile flight -- -D warnings
cargo test --workspace
cargo build -p flight_app --profile flight --target <triple>
cargo deny check
```

---

## 4. Target triples and embedded brings-up

Document for each flight computer:

* Target triple (e.g. `thumbv7em-none-eabihf`)
* CPU/FPU flags (`-C target-cpu=…`)
* Soft vs hard float ABI
* Linker script / memory map owner (BSP)
* Boot crate (e.g. `cortex-m-rt` or program-approved equivalent) and its `unsafe` surface

Core logic crates stay target-agnostic (`no_std`, no inline asm). Asm, registers, and vector tables stay in HAL/BSP.

---

## 5. Panic, abort, and personality

* `panic = "abort"` in flight profiles—no unwinding across tasks  
* Provide a `#[panic_handler]` in the flight binary crate that logs what it can (fixed buffer) and resets/halts per FDIR  
* Never use panic for nominal error handling  

---

## 6. Dependency and advisory hygiene

* Default features **off** for flight deps; enable only reviewed features  
* Prefer crates with `no_std`, small TCB, active maintenance  
* Record SPDX licenses; ban copyleft in flight images if program policy requires  
* Run advisory checks (`cargo deny` advisories) on a cadence  
* Treat new transitive `unsafe` as a design change  

**About `cargo geiger`:** useful as a **heuristic** unsafe counter, but it is not a substitute for an audited `unsafe` inventory and may lag Cargo editions. Primary evidence remains the inventory table in [`architecture.md`](architecture.md) plus code review.

---

## 7. Qualified / certified toolchains (accuracy)

Language safety and this coding standard **do not** equal tool qualification under DO-178C.

* Programs needing qualified compilers must follow their assurance plan (e.g. qualified rustc distributions / Ferrocene-class offerings, or other approved tool chains)—**name the actual product and revision in the safety case**  
* Open-source rustc used without qualification evidence is a **gap**, not a silent pass  
* This repository’s Rust rules support *coding* assurance arguments; they do not claim a specific qualified toolchain  

---

## 8. Optimization vs observability

| Knob | Flight concern |
|---|---|
| `opt-level` | Affects WCET; freeze for evidence builds |
| `lto` | Same |
| `debug-assertions` | Off in flight profile unless explicitly required |
| `overflow-checks` | Prefer on; waiver with proof |
| Symbol strip | On for flight image; retain unstripped artifacts for lab |

---

## 9. Toolchain checklist

- [ ] `rust-toolchain.toml` pins exact version  
- [ ] `rust-version = "1.85"` (or later approved)  
- [ ] Edition 2024; workspace `resolver = "3"` when virtual  
- [ ] Flight profile: `panic = abort`, documented LTO/opt  
- [ ] Clippy + deny(warnings) green  
- [ ] rustfmt policy documented (stable vs nightly-format)  
- [ ] Target triple, linker, boot crate documented  
- [ ] Dependency advisories reviewed  
- [ ] Tool qualification status explicitly stated (qualified / not claimed)  

---

## Summary

Treat the Rust toolchain like NASA treats GCC/Clang: pinned, warning-clean, reproducible, and honest about what is—and is not—qualified for certification credit.
