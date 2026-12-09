# Standards Coverage Summary

**Role:** Topic map of what the **document corpus** covers  
**Not a claim:** Tool qualification, DO-178C approval, or “ML detects 100% of all NASA requirements”  
**Current tooling/state:** [`current_system_state.md`](current_system_state.md)

---

## Peer trees

| Tree | Coverage intent |
|------|-----------------|
| `C/` | Full NASA C pack for this repo (Power of 10, style, MISRA/JPL alignment, ops guides) |
| `rust/` | Peer mapping of the same *safety intent* into Rust architecture/style/toolchain |
| `asm/` | Peer mapping for quarantined boot/ISR/leaf assembly |

Crosswalks: `rust/c_to_rust_mapping.md`, `asm/c_to_asm_mapping.md`.  
Rust backlog: `rust/review_gaps.md`.

---

## C corpus topics (document coverage)

### Core

- Power of 10 — `C/power_of_10.md`
- Flight Dynamics style — `C/style_guide.md`
- Compliance checklist — `C/compliance_checklist.md`
- MISRA alignment — `C/misra_c_guidelines.md`
- JPL standards — `C/jpl_coding_standards.md`

### Architecture / environment

- Memory & architectures — `C/architecture_memory_guidelines.md`
- Aerospace environment — `C/aerospace_environmental_guidelines.md`
- Compilers / hardening — `C/compiler_specific_guidelines.md`

### Errors, resources, timing, commands

- Error handling — `C/error_handling_guidelines.md`
- Resources — `C/resource_management_guidelines.md`
- Real-time / WCET — `C/real_time_timing_guidelines.md`
- Commands — `C/command_control_guidelines.md`

### Concurrency, readability, testing

- Concurrency — `C/concurrency_thread_safety.md`
- Readability — `C/enhanced_code_readability.md`
- Testing — `C/testing_verification_guidelines.md`, `C/enhanced_testing_verification.md`

### Industry notes

- DO-178C / DO-254 / ARP / ECSS / ISO 26262 / IEC 61508 / FAA-oriented notes —  
  `C/industry_standards_integration.md`  
  (**guidance references**, not certification evidence by themselves)

---

## Mechanical checking coverage (honest)

| Language | Engine | Covers |
|----------|--------|--------|
| C | Cobra `p10` / `jpl` | Upstream pattern libraries for P10/JPL-style C checks |
| C | `compliance_checker.py` | Local heuristics (secondary) |
| C | static analysis hooks | cppcheck / clang-tidy / … when installed |
| Rust | `rust_p10` peer | Recursion, bounds, heap, panics, unsafe hygiene, … |
| Asm | `asm_p10` peer | Headers, polls, indirect jumps, heap symbols, … |

Unified CLI: `tools/nasa_check.py`.  
Cobra does **not** natively provide Rust/Asm P10 libraries.

---

## Training / ML coverage

| Asset | State |
|-------|--------|
| Labeled C JSON (`training_data/`) | 7 compliant + 4 non-compliant |
| Rust/Asm labeled JSON | Not yet |
| Train/eval scripts | Present; checker-first evaluation |
| Assurance use of ML | Advisory only |

---

## How to read “coverage”

- **Document coverage** = topics written and indexed under `C/`, `rust/`, `asm/`.  
- **Checker coverage** = what `nasa_check` / Cobra / peers actually flag.  
- **Mission coverage** = program-specific evidence (reviews, WCET, HIL, qualified tools) — **outside** this pack’s automatic claims.

For deployment and APIs, see [`deployment_guide.md`](deployment_guide.md) and [`api_reference.md`](api_reference.md).  
For verification of the pack itself, see [`final_completion_verification.md`](final_completion_verification.md).
