# Current System State

**As of:** December 2026  
**Audience:** Engineers using this repository as NASA-aligned C / Rust / Assembly guidance and tooling.

This document is the detailed “what is true now” record. Prefer it over older completion notes that claimed blanket 100% coverage or a single NASA downloadable checker.

---

## 1. What this repository is

A **triple peer corpus** plus tooling:

| Tree | Role |
|------|------|
| `C/` | NASA **C** rules and guides (Power of 10, style, MISRA/JPL alignment, …) |
| `rust/` | Peer **NASA-aligned Rust** standard (same *safety intent*, not nested under C) |
| `asm/` | Peer **NASA-aligned Assembly** standard (boot / ISR / leaf quarantine) |
| `tools/` | Mechanical checkers, fixtures, tests, static-analysis hooks |
| `third_party/cobra` | Git submodule: NASA/JPL-origin **Cobra** analyzer |
| `training_data/` | Labeled **C** examples for ML |
| `ml_models/` | Train / evaluate scripts (checker-first; ML optional) |
| `docs/` | Deployment, API, coverage, and this state document |

`C/`, `rust/`, and `asm/` are **siblings**. Neither Rust nor Assembly lives under `C/`.

---

## 2. Compliance tooling hierarchy (authoritative order)

For mechanical Power of 10 / JPL-style checks, use this order:

1. **`tools/nasa_check.py`** — unified entry for C, Rust, and Assembly  
2. **Cobra** (`third_party/cobra`, via `tools/setup_cobra.sh`) — authoritative for **C** P10/JPL  
3. **Peer engines** — `tools/checkers/rust_p10.py`, `tools/checkers/asm_p10.py`  
4. **`tools/compliance_checker.py`** — local **C heuristics** for ML/training convenience (secondary)  
5. **ML evaluator** — `ml_models/evaluate_compliance.py` delegates to the shared C checker first; models are optional and must be trusted  

There is **no** NASA.gov product named “NASA Compliance Checker.” The open tool that fills that role for C is **Cobra** (v1 at NASA/JPL; current releases under the same license lineage). Commercial **CodeSonar** historically encoded P10 for JPL and is **not** redistributable here.

---

## 3. Multi-language checking

### Routing

| Language | Extensions | Engine | Notes |
|----------|------------|--------|-------|
| C / C++ headers | `.c`, `.h`, `.cc`, `.cpp`, … | **Cobra** `-f p10` / `-f jpl` | Authoritative for P10/JPL patterns |
| Rust | `.rs` | `rust_p10` peer | Encodes `rust/` intent; **not** Cobra |
| Assembly | `.S`, `.s`, `.asm`, … | `asm_p10` peer | Encodes `asm/` intent; **not** Cobra |

Cobra does **not** ship Rust or Assembly Power of 10 libraries. Claiming “Cobra checks Rust/Asm” would be false. Peer engines share rule *intent* and stable-ish ids (`p10_1` …) for reporting, not identical token semantics.

### Setup and usage

```bash
git submodule update --init --recursive third_party/cobra
tools/setup_cobra.sh

tools/nasa_check.py path/to/file.c path/to/file.rs path/to/leaf.S
tools/nasa_check.py -r src/
tools/nasa_check.py --json --also-jpl flight.c
tools/cobra_check.py --ruleset p10 flight.c   # Cobra-only
```

Built binaries land in `third_party/cobra_bin/` (gitignored). Rule libraries live under `third_party/cobra/rules/` (`p10`, `jpl`, MISRA, CWE, …).

### Fixtures and tests

- Fixtures: `tools/fixtures/` (`bad_flight.c`, `bad_flight.rs`, `good_flight.rs`, `bad_leaf.S`, `good_leaf.S`, …)
- Tests: `tools/test_compliance_system.py` (heuristic C tests + static-analysis parsers + unified C/Rust/Asm routing)

---

## 4. What each peer engine checks (summary)

### C (Cobra)

Mechanical patterns from Holzmann / JPL libraries, including (as implemented upstream):

- Complex control flow (goto / setjmp / recursion)
- Loop-bound related patterns
- Dynamic allocation after init
- Function size / assertions / scope helpers (some need `scope_check`)
- Related JPL institutional rules when `-f jpl` is used

Optional: `--also-heuristics` adds `tools/compliance_checker.py` findings (comment/string-aware local heuristics). Optional third-party tools via `static_analysis_integration.py` (cppcheck XML, clang-tidy text, flawfinder CSV, …).

### Rust (`rust_p10`) — P10 shape parity with C

Aligned with `rust/power_of_10.md` (peer to `C/power_of_10.md`). Forces the same Holzmann/JPL *shapes* in Rust:

| P10 | Forced checks (examples) |
|-----|---------------------------|
| R1 | Recursion, `catch_unwind` |
| R2 | `loop` / `while true` / `while let` / unbound `for-in` |
| R3 | `Vec`/`Box`/`String`/`alloc`/`HashMap`/`Rc`/`Arc`, `use std::`, `thread::spawn` |
| R4 | >2 parameters; functions >50 lines |
| R5 | Multi-raw-pointers, `dyn`/fn pointers, panicking `[]` |
| R6 | `unsafe`/`MaybeUninit`/`transmute` without `SAFETY:` |
| R7 | `unwrap`/`expect`/`panic!`/`assert!`, discarded `Result` |
| R8 | `macro_rules!`, `include!`, cfg feature sprawl |
| R10 | Glob imports; pair with `rust/flight_lints.toml` + Clippy |

Compile-time forcing: copy `rust/flight_lints.toml` into flight `Cargo.toml`, use `rust/clippy.toml`, `panic = "abort"`. See `rust/toolchain.md`.

### Assembly (`asm_p10`) — P10 shape parity with C/Rust

Aligned with `asm/power_of_10.md` (peer to `C/power_of_10.md`). Forces the same Holzmann/JPL *shapes* for boot/ISR/leaves:

| P10 | Forced checks (examples) |
|-----|---------------------------|
| R1 | Unchecked `bx rN` / `br xN` / `jmp *`; same-unit recursion |
| R2 | Tight `b 1b` / `b .` polls without `MAX_*` |
| R3 | `malloc`/`sbrk`/allocator symbols |
| R4 | ABI headers with >2 regs unless param-block / ≤2 |
| R5 | Indexed/scaled loads without nearby bound |
| R6 | Missing purpose/ABI/bounds/clobber/stack headers |
| R7 | Multiple returns on framed routines |
| R8 | `.macro` / `#ifdef` in leaves |
| SMC | PC-target stores |
| R10 | Pair with `asm/assembler_gates.md` (warnings + listings) |

Asm remains **leaf-scoped** — not an application language. Confirm findings on listings.

---

## 5. Standards corpus status

| Area | State |
|------|--------|
| C guides in `C/` | Complete **for this pack** (Power of 10, style, MISRA/JPL, memory, errors, RT, commands, resources, concurrency, testing, compilers, aerospace, industry notes) |
| Rust peer docs | Established; depth vs full C corpus still **partial** — `rust/review_gaps.md` |
| Asm peer docs | Established for boot/ISR/leaf fitment |
| C training JSON | Available (7 compliant + 4 non-compliant) |
| Rust/Asm training JSON | **Not yet** under `training_data/` |
| DO-178C / tool qualification | **Not claimed** by this pack alone |

---

## 6. ML path (secondary)

- Shared model class: `ml_models/compliance_model.py`
- Train: `ml_models/train_compliance_model.py` (saves NN `state_dict`)
- Evaluate: `ml_models/evaluate_compliance.py`
  - Deterministic checker is source of truth for rule findings
  - Torch load prefers `weights_only=True`
  - Joblib/pickle models load only with explicit trusted-model opt-in

ML scores must not override Cobra/peer critical findings in assurance arguments.

---

## 7. Honesty gates (do not erase)

- Safety **intent** over syntax cloning  
- Peers, not nesting  
- Right layer: app logic in C/Rust; asm minimal  
- No “official NASA certification” or DO-178C credit from running these tools alone  
- Cobra ≠ Rust/Asm checker  
- Heuristic Python checker ≠ Cobra  
- Older docs that said “100% complete / all requirements” without caveats are **superseded** by this file and the root `README.rst` status table  

---

## 8. Related indexes

- Root: [`../README.rst`](../README.rst)  
- Tools: [`../tools/README.rst`](../tools/README.rst)  
- Third-party: [`../third_party/README.rst`](../third_party/README.rst)  
- C / Rust / Asm: [`../C/README.rst`](../C/README.rst), [`../rust/README.rst`](../rust/README.rst), [`../asm/README.rst`](../asm/README.rst)  
- Deploy / API: [`deployment_guide.md`](deployment_guide.md), [`api_reference.md`](api_reference.md)  
