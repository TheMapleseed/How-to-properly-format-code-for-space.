# Rust Standard — Accuracy Review and Known Gaps

## Overview

This register records **review findings** against the NASA C corpus in `C/` and against technical accuracy of the Rust guidance. It is part of keeping the standard honest: incomplete topics are listed rather than silently implied as “100% covered.”

Index: [`README.rst`](README.rst).

---

## 1. Corrections applied (accuracy)

| Issue | Severity | Resolution |
|---|---|---|
| `rustfmt` `imports_granularity` / `group_imports` / `wrap_comments` / etc. presented as if they work on stable | High | Documented as **unstable / nightly-format**; stable baseline separated ([`style_formatting.md`](style_formatting.md)) |
| Example labeled “SPSC” used plain `&mut` indices (not ISR-safe) | High | Renamed to `BoundedQueue`; added real SPSC requirements ([`architecture.md`](architecture.md) §8) |
| `NasaError::SuccessPlaceholder` anti-pattern | Medium | Removed; success stays `Ok`, wire codes separate |
| `#[repr(C, packed)]` wire header encouraged | Medium | Prefer encode/decode byte buffers; packed only with ABI waiver |
| `cargo geiger` as primary unsafe gate | Low–Med | Demoted to heuristic; inventory + deny primary ([`toolchain.md`](toolchain.md)) |
| Edition in source attributes implied | Low | Clarified: edition is Cargo.toml-only; MSRV 1.85+ |
| Silent `as` casts under-specified vs NASA `-Wconversion` | Medium | Added cast/`TryFrom` writing rules ([`style_formatting.md`](style_formatting.md) §5.5) |

---

## 2. Coverage vs C corpus (`C/`)

| C document | Rust coverage | Status |
|---|---|---|
| `power_of_10.md` | Peer [`power_of_10.md`](power_of_10.md) + `rust_p10` + Clippy denies | **P10 enforcement parity** |
| `style_guide.md` / `enhanced_code_readability.md` | Strong in style + readability | Adequate |
| `architecture_memory_guidelines.md` | Partial (pools, DMA notes); little per-ISA asm/cache cookbook | **Gap — expand if targeting multi-ISA HAL** |
| `error_handling_guidelines.md` | Partial (Result, log ring, modes); less on centralized monitoring / retention | **Gap — medium** |
| `concurrency_thread_safety.md` | Improved SPSC/critical-section notes; thinner than C’s full patterns | **Gap — medium** |
| `real_time_timing_guidelines.md` | Schedule/WCET sketch only | **Gap — medium** |
| `resource_management_guidelines.md` | Margins sketch | **Gap — light** |
| `command_control_guidelines.md` | Accept/ACK sketch; weak on arm/fire, anti-replay details | **Gap — medium** |
| `testing_verification_guidelines.md` / enhanced | Now [`testing.md`](testing.md); still no full stress/reliability cookbook | **Improved; residual gap** |
| `compiler_specific_guidelines.md` | Now [`toolchain.md`](toolchain.md) | **Improved; residual gap** (sanitizers on host, etc.) |
| `aerospace_environmental_guidelines.md` | Scrub/CRC/TMR seams only | **Gap — light** (env is mostly systems eng.) |
| `industry_standards_integration.md` | High-level DO-178C table only; no objectives matrix | **Gap — high for cert programs** |
| `misra_c_guidelines.md` / `jpl_coding_standards.md` | Intent mapping only | Adequate as intent; not literal MISRA-Rust |
| `compliance_checklist.md` | Peer checklist exists | Adequate |

---

## 3. Topics still worth expounding (recommended backlog)

1. **DO-178C / NPR evidence mapping** — objective-by-objective how Rust artifacts (reqs, reviews, coverage, WCET, config control of crates) satisfy or do not satisfy each objective; name tool qualification explicitly.  
2. **cFS / CFE / F' interop** — NASA flight frameworks are often C; expand FFI patterns, message headers, time services, and table loads without heap.  
3. **ISA-specific HAL cookbooks** — ARM Cortex-M/R, PowerPC, RISC-V barriers/cache/MPU in Rust asm modules (parity with C architecture guide).  
4. **Formal/model-based options** — when to use model checking on state machines; limits of MIRI for embedded.  
5. **Numeric / control-law policy** — fixed-point libraries, libm in `no_std`, NaN contracts, saturation laws.  
6. **Boot, loader, and OTA** — image signing, dual-bank, CRC of .text—only sketched via scrub hooks.  
7. **ML training data** — still **no** Rust labeled examples under `training_data/`; C-only today.  
8. **Concurrency recipes** — priority inheritance with specific RTOSes (RTEMS, VxWorks, FreeRTOS) and Rust bindings policy.  
9. **Host sanitizers** — Address/Leak/Memory sanitizers on `std` verify builds (C guide has rich sanitizer content).  
10. **Supply chain** — vendoring, mirror registries, reproducible builds (`--locked`, source auth).  

---

## 4. Things this standard must not overclaim

* Rust memory safety ≠ radiation hardness or DO-178C compliance  
* `Send`/`Sync` ≠ absence of deadlock or priority inversion  
* Clippy clean ≠ Power of 10 complete (e.g. recursion, heap via approved allocator crates still need review)  
* Exhaustive `match` ≠ valid operational FDIR  
* Stable `cargo fmt` ≠ unstable import-granularity settings applied  
* **Cobra does not analyze Rust** — `tools/nasa_check.py` uses the peer `rust_p10` engine; that is intent checking, not Holzmann’s Cobra C libraries  

Pack-wide tooling state: [`../docs/current_system_state.md`](../docs/current_system_state.md).

---

## 5. Suggested next edits (priority)

| Priority | Action |
|---|---|
| P1 | Add `industry_assurance.md` with DO-178C-oriented evidence checklist for Rust |
| P1 | Add Rust samples to `training_data/` with tags from style/architecture |
| P2 | Expand command control (arm/fire, sequence windows) into a dedicated doc |
| P2 | Expand RT/WCET measurement procedure for Rust binaries |
| P3 | Per-ISA HAL appendix |

---

## Summary

**Power of 10 compliance forcing** for Rust is at parity with the C *shape* model: dedicated [`power_of_10.md`](power_of_10.md), mechanical `rust_p10` checks, and `flight_lints.toml` / Clippy denies. That is **not** the same as depth parity for every long-form C guide (concurrency cookbooks, DO-178C matrices, ISA HAL, ML labels). Use this register for remaining depth work — P10 rule shapes are the enforcement baseline.
