# NASA-Aligned Rust Style and Formatting Standard

## Overview

This document defines how Rust source must be **formatted and written** so it is reviewable and safe in the same way NASA requires of C (Flight Dynamics Division style guide, enhanced readability, JPL “compile clean,” and Power of 10 analyzability).

It is a **writing standard**, not only an architecture standard. Two programs can share the same crate layout and still fail this guide if they use cryptic names, panicking shortcuts, inconsistent formatting, missing documentation, or control-flow styles that hide faults.

**Goals** (parity with NASA C style intent):

1. A reviewer can understand purpose, bounds, and failure modes without guessing  
2. Formatting is mechanical and identical across the codebase  
3. Names carry operational meaning (sensors, modes, units)—not programmer shorthand  
4. Types make illegal states harder to represent  
5. Every public flight function documents contract, errors, and bounds  
6. Tooling (`rustfmt`, Clippy, `deny(warnings)`) enforces the floor; humans enforce meaning  

**Edition**: 2024. Apply to all flight crates; verify/host crates may relax only under `#[cfg(test)]` or clearly separated verify features.

Related: [`README.rst`](README.rst), [`architecture.md`](architecture.md), [`readability.md`](readability.md), [`c_to_rust_mapping.md`](c_to_rust_mapping.md). C style counterpart: [`../c-rules/style_guide.md`](../c-rules/style_guide.md).

---

## 1. Formatting Toolchain (Mandatory)

NASA C mandates consistent indentation, line length, and brace style so humans and tools see one dialect. Rust achieves the same with **checked-in config** and CI failure on drift.

### 1.1 `rustfmt` — required project configuration

Commit `rustfmt.toml` at the workspace root. Prefer a **stable-toolchain-clean** baseline for flight CI so formatting does not depend on nightly. Unstable rustfmt options are called out explicitly below.

**Stable baseline (required for flight CI on stable rustc/rustfmt):**

```toml
edition = "2024"
style_edition = "2024"
max_width = 100
hard_tabs = false
tab_spaces = 4
newline_style = "Unix"
use_small_heuristics = "Default"
fn_params_layout = "Tall"
brace_style = "SameLineWhere"
control_brace_style = "AlwaysSameLine"
trailing_comma = "Vertical"
match_arm_trailing_comma = true
match_block_trailing_comma = true
reorder_imports = true
reorder_modules = true
normalize_doc_attributes = true
```

**Unstable options (optional; require nightly rustfmt):**

These do **not** apply on stable `cargo fmt` unless you use `cargo +nightly fmt` **and** set `unstable_features = true`. On stable they are silently skipped (warning only)—a common false sense of compliance.

```toml
# ONLY if CI pins a nightly for formatting (build/test remain on stable MSRV):
unstable_features = true
imports_granularity = "Crate"
group_imports = "StdExternalCrate"
wrap_comments = true
comment_width = 100
format_code_in_doc_comments = true
blank_lines_upper_bound = 1
blank_lines_lower_bound = 0
normalize_comments = false
```

**NASA-aligned policy**: either (A) stable-only rustfmt config, with human import grouping conventions in review, or (B) pinned nightly **format-only** job plus stable build/test. Do not claim import-granularity compliance from a stable CI that ignores those keys.

**Rationale vs NASA C**:

| NASA C rule | Rust enforcement |
|---|---|
| 4 spaces, no tabs | `hard_tabs = false`, `tab_spaces = 4` |
| Max line length (80–100) | `max_width = 100` (do not raise above 100) |
| K&R / consistent braces | `brace_style` / `control_brace_style` fixed |
| Consistent spacing | rustfmt only—no hand-aligned columns |

**CI rule**: `cargo fmt --check` (or `cargo +nightly fmt --check` under policy B) must pass. Isolate generated BSP code if rustfmt must be skipped there.

**MSRV note**: Rust edition **2024** requires rustc **1.85+**. Pin `rust-version` in the workspace and document the exact toolchain in the safety case (see [`toolchain.md`](toolchain.md)).

### 1.2 Clippy as style and safety floor

NASA/JPL expect warnings-as-errors. Map that to Clippy denies in workspace lints (see [`architecture.md`](architecture.md)). Style-relevant denies:

- `unwrap_used`, `expect_used`, `panic`, `todo`, `unimplemented`
- `indexing_slicing` (force `.get()` / checked access—bounds discipline like NASA C arrays). **Note:** this lint also fires on indexing after a manual bounds check; use a one-line `#[allow(clippy::indexing_slicing)]` with a SAFETY/bounds comment, or refactor to `split_at`/`get_mut` patterns that stay lint-clean
- `undocumented_unsafe_blocks`
- `float_cmp` where floats are allowed at all
- `cast_possible_truncation`, `cast_sign_loss`, `cast_possible_wrap` (elevate)—`as` casts are a primary latent defect class; see §5.5
- `redundant_clone`, `needless_pass_by_value` as warnings elevated for flight crates

### 1.3 What humans still own

rustfmt will not catch short names, missing operational comments, or a 200-line function. Those remain checklist and review items below.

---

## 2. Naming Conventions (NASA Meaning, Rust Mechanics)

NASA C rejects `temp`, `calc`, `init`. Rust’s `snake_case` / `PascalCase` conventions are necessary but **not sufficient**—names must still be descriptive at NASA depth.

### 2.1 Modules and files

| Item | Form | Example |
|---|---|---|
| Files / modules | `snake_case`, one concept | `sensor_validation.rs`, not `sv.rs` |
| Module path | domain hierarchy | `nasa_core::sensor::validation` |

**Non-compliant**: `mod util;`, `mod misc;`, `mod helpers;` as dumping grounds.  
**Compliant**: `mod sensor_bounds;`, `mod actuator_command_decode;`

### 2.2 Functions and methods

| Rule | Detail |
|---|---|
| Case | `snake_case` |
| Form | verb + precise object: `validate_sensor_measurement`, `initialize_guidance_system` |
| Max parameters | ≤ 2 public params (bundle the rest)—see architecture Rule 4 |
| Length | ≤ **50 lines** of body (same numeric cap as NASA C style guide) |

**Compliant**:
```rust
pub fn validate_sensor_measurement(
    ctx: &SensorValidationCtx,
    measurement: SensorMeasurement,
) -> NasaResult<()> {
    // ...
}
```

**Non-compliant**:
```rust
pub fn val(s: &S, m: M) -> Result<(), E> { /* ... */ }
pub fn do_it(a: i32, b: i32, c: i32, d: i32) -> i32 { a + b + c + d }
```

### 2.3 Variables and bindings

| Rule | Detail |
|---|---|
| Case | `snake_case` |
| Booleans | `is_`, `has_`, `was_` prefixes: `is_data_valid`, not `valid` |
| Counters | include unit or role: `sample_index`, `retry_count` |
| Temporaries | still descriptive if live across statements: `scaled_temperature_milli_k` |

**Non-compliant**: `t`, `n`, `tmp`, `data2`, `x1`  
**Allowed short names**: only loop indices `i`/`j` in ≤10-line scopes over fixed arrays, or mathematical `x`/`y`/`z` inside a clearly named geometry function.

### 2.4 Constants

| Rule | Detail |
|---|---|
| Case | `UPPER_SNAKE_CASE` |
| Meaning | full operational name + unit when relevant |
| Type | explicit type on `const` |

**Compliant**:
```rust
pub const MAXIMUM_SENSOR_COUNT: usize = 64;
pub const MINIMUM_TEMPERATURE_MILLI_K: i32 = 200_000;
pub const MAXIMUM_COMMAND_PAYLOAD_BYTES: usize = 256;
```

**Non-compliant**:
```rust
const MAX: usize = 64;
const MIN_T: i32 = 200_000;
```

Prefer `const` over macros for values (Power of 10 Rule 8 intent).

### 2.5 Types, enums, and traits

| Item | Form | NASA parallel |
|---|---|---|
| Structs / enums | `PascalCase`, descriptive | C `*_t` types → Rust does **not** use `_t`; use full names: `SensorMeasurement`, `SystemOperationalMode` |
| Enum variants | `PascalCase`, prefixed by concept when needed | `SensorStatus::Calibrating` |
| Traits | capability nouns/adjectives | `GpioPin`, `MonotonicClock` |
| Newtypes | `PascalCase` wrapping explicit width | `SensorId(u16)`, `Milliseconds(u32)` |

**Compliant**:
```rust
#[derive(Copy, Clone, Debug, Eq, PartialEq)]
pub enum SystemOperationalMode {
    Nominal,
    Degraded,
    Emergency,
    SafeHold,
}

#[derive(Copy, Clone, Debug, Eq, PartialEq)]
pub struct SensorIdentifier(u16);
```

**Non-compliant**: `enum Mode { A, B, C }`, `struct S { i: u16 }`

### 2.6 Crates and public API prefixes

If the program uses a `nasa_` prefix in C, Rust may:

- Use crate names `nasa_core`, `nasa_hal`, **or**
- Use module paths `flight::sensor::...` without repeating `nasa_` on every fn  

Pick one scheme and document it. Do not mix `nasa_validate_sensor` functions inside a crate already named `nasa_core`.

---

## 3. Documentation and Comments (Header Parity with NASA C)

NASA C requires every function to have a header: purpose, parameters, return. Rust uses rustdoc; flight code must treat docs as **assurance artifacts**, not optional niceties.

### 3.1 Required rustdoc on public flight items

Every `pub` function, method, struct, enum, and const in flight crates must document:

1. **What** it does (one precise sentence)  
2. **Parameters / fields** (units, ranges, ownership)  
3. **Returns / errors** (`Ok` meaning; each `NasaError` variant that can occur)  
4. **Bounds / timing** when relevant (max iterations, WCET assumptions)  
5. **Panics** — must say `Does not panic` for flight APIs, or must not be a flight API  

**Compliant**:
```rust
/// Validates a sensor measurement against configured operational limits.
///
/// # Parameters
/// - `ctx` — validation limits and latch state for one sensor channel
/// - `measurement` — candidate sample; temperature in milli-Kelvin
///
/// # Returns
/// - `Ok(())` if all checked fields are inside limits
/// - `Err(NasaError::InvalidParameter)` if the sensor id is not configured
/// - `Err(NasaError::Bounds)` if a field is outside limits
/// - `Err(NasaError::FaultLatched)` if the channel has exceeded fault count
///
/// # Errors and side effects
/// On bounds failure, increments `ctx.fault_count`. Does not panic.
///
/// # Bounds
/// Executes in fixed time independent of measurement values.
pub fn validate_sensor_measurement(
    ctx: &mut SensorValidationCtx,
    measurement: SensorMeasurement,
) -> NasaResult<()> {
    // ...
}
```

### 3.2 Inline comments

| Allowed | Forbidden |
|---|---|
| Why a bound exists; FDIR interaction; protocol quirk | Narrating `// increment i` |
| SAFETY comments on every `unsafe` block | Undocumented `unsafe` |
| Reference to requirement ID (`// REQ-FDIR-12`) | Joke / TODO without ticket in flight |

### 3.3 Module-level docs

Each flight module file starts with `//!` explaining subsystem responsibility and what must **not** live here (e.g., “no MMIO; HAL only”).

---

## 4. Function and Module Structure

### 4.1 Function length (NASA C: ≤ 50 lines)

- Soft cap **50 lines** of function body for flight code  
- Split validation, mutation, and telemetry side effects into separate functions when approaching the cap  
- Nesting depth: prefer ≤ 3 levels; use early validation blocks or `match` instead of deep `if` pyramids  

### 4.2 Single responsibility

One function → one reviewable job (`validate_…`, `encode_…`, `apply_…`). Do not combine decode + actuate + telemeter in one 80-line routine.

### 4.3 Import (`use`) formatting

- rustfmt grouping: std/`core` → external → crate  
- Avoid glob imports (`use foo::*`) in flight modules  
- Prefer `core::` explicitly in `no_std` crates over prelude assumptions where clarity matters for reviewers new to embedded Rust  

**Non-compliant**:
```rust
use super::*;
use crate::stuff::*;
```

**Compliant**:
```rust
use crate::sensor::types::{SensorIdentifier, SensorMeasurement};
use crate::types::{NasaError, NasaResult};
use core::result::Result;
```

### 4.4 File layout order (conventional, review-friendly)

1. Module docs (`//!`)  
2. Crate/module attributes if any  
3. `use` imports  
4. Consts  
5. Types (structs/enums)  
6. Impl blocks  
7. Free functions  
8. Tests (`#[cfg(test)]`) at bottom  

---

## 5. Types and Safety Writing Style

Mirror NASA C “explicit integer widths” and “bounds before access.”

### 5.1 Explicit widths

**Compliant**: `u8`, `u16`, `u32`, `u64`, `i16`, `i32`  
**Non-compliant on the wire / in telemetry structs**: bare `usize`, `isize`, `c_int` without conversion notes  

Convert `usize` only at buffer-index boundaries; document why.

### 5.2 No panicking access patterns

Write bounds the way NASA C writes array checks:

**Non-compliant** (panics on fault—unlike NASA return codes):
```rust
let sample = buffer[index];
let mode = modes[i].unwrap();
```

**Compliant**:
```rust
let sample = buffer.get(index).ok_or(NasaError::Bounds)?;
let mode = modes.get(i).copied().ok_or(NasaError::InvalidParameter)?;
```

### 5.3 Arithmetic style

Prefer explicit policy per module:

- `checked_*` → map `None` to `NasaError::Bounds`  
- or `saturating_*` when saturation is the approved control behavior  
- Deny silent wrap in flight profiles unless wrapping is the documented protocol math (`wrapping_add` for checksums only)

### 5.4 Floating point

NASA C: prefer `double` for calc, `float` for storage when needed. Rust flight policy:

- Prefer fixed-point newtypes for control laws when possible  
- If `f64`/`f32` used: reject NaN/Inf at boundaries; no `==` on floats (`float_cmp` deny)  
- Document numerical requirements in the function header  

```rust
pub fn ensure_finite(value: f64) -> NasaResult<f64> {
    if value.is_finite() {
        Ok(value)
    } else {
        Err(NasaError::InvalidParameter)
    }
}
```

### 5.5 Casts and conversions (NASA C `Wconversion` parity)

NASA C treats implicit conversions as defects. Rust `as` is **explicit but unchecked**—it truncates and reinterprets without error. Flight writing rules:

| Allowed | Forbidden without waiver |
|---|---|
| `u16::from(u8_value)` / `From`/`TryFrom` | `as u16` when fallible widening is not the point—prefer `From` |
| `TryFrom` → `NasaError::Bounds` on failure | `x as u8` on `u32` without range check |
| `value as u32` only after proving range in prior statements with a comment | Chain casts `as i64 as u32` |
| Pointer casts only in HAL/`unsafe` inventory | `as` between unrelated structs |

**Compliant**:
```rust
fn payload_len_as_usize(len: u16) -> usize {
    usize::from(len)
}

fn clamp_u32_to_u16(value: u32) -> NasaResult<u16> {
    u16::try_from(value).map_err(|_| NasaError::Bounds)
}
```

**Non-compliant**:
```rust
fn shrink(value: u32) -> u16 {
    value as u16 // silent truncation
}
```

---

## 6. Control-Flow Writing Style

### 6.1 Prefer exhaustive `match` (NASA `switch` + `default`)

NASA C requires `default` on switches. Rust flight enums used for commands/modes must be matched exhaustively. Avoid `_` wildcards that swallow new variants **unless** the arm explicitly rejects:

```rust
pub fn handle_system_command(command: SystemCommand) -> NasaResult<()> {
    match command {
        SystemCommand::Status => get_system_status(),
        SystemCommand::SensorRead => read_all_sensors(),
        SystemCommand::ActuatorControl => control_actuators(),
        SystemCommand::TelemetrySend => send_telemetry_data(),
        SystemCommand::Reset => reset_system(),
    }
}
```

When matching `u16` opcodes from the wire (open set), always have an explicit reject arm:

```rust
match opcode {
    OPCODE_STATUS => get_system_status(),
    OPCODE_SENSOR_READ => read_all_sensors(),
    _ => Err(NasaError::Rejected),
}
```

### 6.2 If/else chains

Use `else if` for mutually exclusive mode handling; final `else` must handle unknown/unsafe residual state (log + safe transition), matching NASA readability examples.

### 6.3 Loops

Write the bound in the condition, named, uppercase const—same visual cue as NASA C:

```rust
const MAXIMUM_SENSOR_COUNT: usize = 64;
let mut sensor_index = 0usize;
while sensor_index < sensor_count && sensor_index < MAXIMUM_SENSOR_COUNT {
    process_one(sensor_index)?;
    sensor_index += 1;
}
```

Avoid dense iterator chains longer than ~3 adapters in flight code; prefer a simple loop a reviewer can bound-check by eye.

### 6.4 Error path formatting

NASA C returns error codes immediately after checks. Rust flight style:

```rust
pub fn process_telemetry(frame: &TelemetryFrame) -> NasaResult<()> {
    if !frame.is_checksum_valid() {
        return Err(NasaError::Checksum);
    }
    if frame.payload_length as usize > MAXIMUM_TELEMETRY_PAYLOAD_BYTES {
        return Err(NasaError::Bounds);
    }
    store_telemetry(frame)?;
    Ok(())
}
```

Do not bury error mapping in opaque combinators (`map_err` chains of 6+) when a local `match` is clearer for assurance review.

---

## 7. Error and Result Writing Conventions

| Rule | Requirement |
|---|---|
| Return type | `NasaResult<T>` (or crate-local alias) on fallible flight APIs |
| No global errno | No thread-local “last error” as primary API |
| No discard | `let _ = fallible()` forbidden; use `?` or explicit match |
| Naming | `something_result` only for the `Result` value; prefer verb phrases for functions |
| Mapping | HAL errors map to `NasaError` at the boundary in one function |

Format `match` on results for multi-way FDIR clearly:

```rust
match acquire_sensor_bus(ctx) {
    Ok(bus) => use_bus(bus),
    Err(NasaError::Timeout) => enter_degraded(ctx),
    Err(NasaError::Hardware) => latch_safe_hold(ctx),
    Err(other) => Err(other),
}
```

---

## 8. Memory and Buffer Writing Style

NASA C: fixed buffers + explicit length. Rust writing rules:

```rust
pub struct TelemetryBuffer {
    data: [u8; MAXIMUM_TELEMETRY_BUFFER_BYTES],
    length: usize,
}

impl TelemetryBuffer {
    /// Appends `input` if capacity remains. Does not panic.
    pub fn append(&mut self, input: &[u8]) -> NasaResult<()> {
        let end = self
            .length
            .checked_add(input.len())
            .ok_or(NasaError::Bounds)?;
        if end > self.data.len() {
            return Err(NasaError::ResourceExhausted);
        }
        self.data[self.length..end].copy_from_slice(input);
        self.length = end;
        Ok(())
    }
}
```

**Writing rules**:

- Capacity is a named `const`, not a magic literal mid-function  
- Length field updated only after successful copy  
- Never use `String`/`Vec` in flight formatting of messages  

---

## 9. `unsafe` and FFI Formatting

Even when architecture allows `unsafe` in HAL, **writing style** is part of compliance:

```rust
// SAFETY(U-014): `register_address` is the BSP-validated MMIO address for
 // UART0 status; aligned u32; device powered in this mode. Reviewed 2026-03-01.
unsafe {
    core::ptr::write_volatile(register_address, value);
}
```

Rules:

- `SAFETY` (or `SAFETY(ID)`) comment immediately above every `unsafe` block  
- Braces on their own clear block; no `unsafe fn` without documenting full preconditions in rustdoc  
- Prefer safe wrappers named with operational verbs (`write_uart_status`) wrapping the unsafe details  

---

## 10. Tests Formatting vs Flight Formatting

| Concern | Flight | `#[cfg(test)]` / `nasa_verify` |
|---|---|---|
| `unwrap` / `expect` | Denied | Allowed for assertions |
| Heap | Denied | Allowed |
| Line length / rustfmt | Same | Same |
| Naming quality | Required | Required (tests document intent) |

Keep tests in the same file under `#[cfg(test)] mod tests` or in `tests/` for integration—do not weaken flight module style to make tests shorter.

---

## 11. Side-by-Side: NASA C Style → Rust Writing

| NASA C style expectation | Required Rust writing form |
|---|---|
| Descriptive `snake_case` names | Same, with equal descriptiveness—not Rust-short idioms |
| `UPPER_CASE` constants | `UPPER_SNAKE_CASE` `const` with explicit type |
| `typedef … _t` | `PascalCase` types / newtypes (no `_t` suffix) |
| Function ≤ 50 lines | Same cap |
| Function header comments | rustdoc with params, returns, errors, “does not panic” |
| Explicit `stdint.h` widths | `u8`/`u16`/`u32`/… + newtypes |
| Bounds check before index | `.get()` / explicit checks → `NasaError` |
| `switch` + `default` | Exhaustive `match` or reject `_` arm |
| Return error codes | `NasaResult<T>`; no panic |
| Fixed buffers | `[T; N]` + length; no `Vec` |
| 4-space indent, brace discipline | `rustfmt.toml` locked + `cargo fmt --check` |
| Warnings as errors | `deny(warnings)` + Clippy denies |

---

## 12. Anti-Patterns (Style/Writing Failures)

| Pattern | Why it fails NASA-aligned writing |
|---|---|
| `unwrap()`, `expect()`, `[i]` | Panic ≠ NASA error-code style |
| `temp`, `buf`, `val`, `handle` | Fails NASA naming bar |
| 120-char hand-wrapped art | Fights rustfmt; hides diffs |
| Missing rustdoc on `pub` API | Fails NASA header-comment bar |
| `use crate::*` | Obscures dependencies for review |
| Nested iterator one-liners | Hard to prove loop bounds |
| `todo!()` left in flight | JPL unclean build / incomplete path |
| Comments that restate code | Noise; misses FDIR/bounds intent |
| Mixed `Result` and panic in one module | Dual fault philosophies |

---

## 13. ML / Review Labels for Style

When labeling samples for training or audit:

- `RS-NAME` — non-descriptive identifier  
- `RS-FMT` — rustfmt drift / style_edition mismatch  
- `RS-DOC` — missing or inadequate rustdoc  
- `RS-LEN` — function over 50 lines  
- `RS-CTRL` — non-exhaustive / missing reject arm  
- `RS-BOUND` — panicking index or missing bounds  
- `RS-ERR` — discarded `Result` or panic-based errors  
- `RS-TYPE` — weak typing (`usize` on wire, bare primitives for IDs)  

Pair each non-compliant snippet with a compliant rewrite under this standard.

---

## 14. Style Compliance Checklist

- [ ] `rustfmt.toml` present; `cargo fmt --check` clean  
- [ ] Clippy style/safety denies clean on flight crates  
- [ ] Names meet NASA descriptiveness (not merely Rust case rules)  
- [ ] Public items have full rustdoc (params, errors, no-panic)  
- [ ] Functions ≤ 50 lines; modules single-purpose  
- [ ] Explicit integer widths / newtypes at boundaries  
- [ ] Bounds via `get`/checks; no flight panics  
- [ ] Exhaustive `match` or explicit reject default  
- [ ] `NasaResult` used; no discarded results  
- [ ] Fixed buffers with named capacities  
- [ ] Every `unsafe` block has `SAFETY` documentation  
- [ ] Imports non-glob; file section order followed  

---

## Summary

NASA-aligned Rust is **written** like NASA C is written: clear names, bounded operations, documented contracts, consistent formatting, and visible error paths—expressed with `rustfmt`, rustdoc, `Result`, newtypes, and exhaustive `match` instead of C headers, `stdint`, and `switch`. Architecture chooses the skeleton; this standard governs every line reviewers read.
