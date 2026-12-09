# NASA-Aligned Rust Compliance Checklist

## Overview

Use this checklist to audit Rust flight software against the NASA-aligned Rust standard in [`rust/`](README.rst) (peer to `C/`). It parallels [`../C/compliance_checklist.md`](../C/compliance_checklist.md) for C, with Rust-specific writing and architecture items.

Mark each item only when evidence exists (code, CI log, review record).

---

## A. Section Placement and Process

- [ ] Changes reviewed against `rust/` (not only general Rust idiom guides)
- [ ] Edition 2024 on all flight crates
- [ ] `Cargo.lock` committed; versions pinned for release

## B. Formatting and Writing ([`style_formatting.md`](style_formatting.md))

- [ ] `rustfmt.toml` locked; `cargo fmt --check` passes
- [ ] Clippy denies for unwrap/expect/panic/indexing/undocumented unsafe pass
- [ ] Identifiers meet NASA descriptiveness (not merely snake_case)
- [ ] Constants `UPPER_SNAKE_CASE` with explicit types and units in names where needed
- [ ] Types `PascalCase` without meaningless abbreviations
- [ ] Public flight items have rustdoc: purpose, params, returns/errors, does not panic
- [ ] Functions ≤ 50 lines
- [ ] No glob imports in flight modules
- [ ] File section order: docs → uses → consts → types → impls → fns → tests

## C. Readability ([`readability.md`](readability.md))

- [ ] Module `//!` docs state responsibility and non-goals
- [ ] Validation visually separated from side effects
- [ ] Structs used instead of opaque tuples for multi-field data
- [ ] No dead or commented-out flight code
- [ ] FDIR branches readable in `match` form

## D. Architecture and Power of 10 ([`architecture.md`](architecture.md), [`power_of_10.md`](power_of_10.md))

Rule-by-rule (same shapes as C):

- [ ] **R1** No recursion / unwind control flow; `panic = "abort"`
- [ ] **R2** All loops/polls bounded by named `MAX_*` / `TIMEOUT_*` / `0..MAX`
- [ ] **R3** No heap (`Vec`/`Box`/`String`/`alloc`/`HashMap`/…) on flight paths; `no_std` core
- [ ] **R4** ≤ 2 parameters (param structs); functions ≤ 50 lines
- [ ] **R5** Limited indirection; checked access; no raw multi-pointers in core
- [ ] **R6** Analyzable scopes; `unsafe`/`MaybeUninit` inventoried with `SAFETY:`
- [ ] **R7** No `unwrap`/`expect`/`panic!`; Results handled (no silent `let _ =`)
- [ ] **R8** Limited macros/cfg; const preferred; cfg at BSP
- [ ] **R9** Bind then test; no side-effecting conditions
- [ ] **R10** `flight_lints.toml` + Clippy denies applied; warnings are defects
- [ ] Layered crates; `nasa_core` forbids `unsafe_code`
- [ ] Verify/fault-inject not linked into flight image
- [ ] `tools/nasa_check.py` clean on flight `.rs` (peer P10 engine)

## E. Errors, Resources, Timing, Commands

- [ ] Closed `NasaError` / `NasaResult`; no discarded `Result`s
- [ ] Static pools with margins and high-water metrics
- [ ] Schedule/WCET budgets with overrun reaction
- [ ] Commands: validate → ACK/reject → execute → complete
- [ ] Watchdog petted only after valid work slice

## F. C Parity Spot-Check ([`c_to_rust_mapping.md`](c_to_rust_mapping.md))

- [ ] Each critical C rule used on the project has a satisfied Rust row in the mapping
- [ ] No “idiom exceptions” (`unwrap`, `Vec`, panicking index) waived without written safety case

## G. Tooling Evidence ([`toolchain.md`](toolchain.md))

- [ ] `rust-toolchain.toml` / `rust-version` pinned (1.85+ for edition 2024)
- [ ] `cargo fmt --check` under documented stable or nightly-format policy
- [ ] `cargo build --profile flight` (target triple documented)
- [ ] `cargo clippy … -D warnings` on flight crates
- [ ] `cargo deny` reviewed; **unsafe inventory** audited (geiger heuristic optional)
- [ ] `tools/nasa_check.py` run on flight `.rs` (Rust peer P10 engine — not Cobra)
- [ ] Tool qualification status stated (qualified / not claimed)

## H. Testing ([`testing.md`](testing.md))

- [ ] Unit/off-nominal tests for core command and bounds paths
- [ ] Fault-inject not in flight image
- [ ] Coverage / HIL / WCET evidence referenced as required by program

## I. Honesty gate ([`review_gaps.md`](review_gaps.md))

- [ ] Team has read known gaps; no overclaim of DO-178C or full C-corpus parity without evidence

---

## Scoring Guidance (ML / audit)

| Band | Meaning |
|---|---|
| Fully compliant | No open checklist items on flight scope |
| Minor | Style/doc gaps only; no panic/heap/unbounded loop |
| Moderate | Some bounds/API/doc failures; no heap/panic in hot path |
| Major | Heap, panic paths, unbounded loops, or unmanaged `unsafe` in flight |

---

## Summary

Pass means the Rust is not only “safe Rust” but **NASA-aligned**: formatted, named, documented, and structured like NASA C is expected to be, with architecture that preserves Power of 10 properties.
