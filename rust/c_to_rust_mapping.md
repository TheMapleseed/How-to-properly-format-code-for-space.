# NASA C → NASA-Aligned Rust Mapping

## Overview

This crosswalk explains **how Rust must be formed and written** to duplicate the safety and formatting intent of the NASA C guidelines in this repository. Use it when porting C flight patterns, training models, or reviewing Rust against the C rule corpus.

Parent C corpus: [`../C/`](../C/power_of_10.md)  
Rust standard: [`rust/`](README.rst) (peer directory, not nested under `C/`)

**Principle**: Preserve the **assurance property**, not the C syntax. Where Rust can make the property unrepresentable (e.g., no unchecked null), require that form. Where Rust allows unsafe shortcuts (`unwrap`, heap, recursion), **forbid them in flight** the same way NASA forbids the C equivalents.

---

## 1. Power of 10

| Power of 10 (C) | Required Rust form | Notes |
|---|---|---|
| R1 No `goto` / `setjmp` / recursion | No recursion; `panic=abort`; no unwind control flow; no async RT without proof | Iterative algorithms only on flight paths |
| R2 Fixed loop bounds | `const` caps; `while i < n && i < MAX`; no unbounded `while let` | Iterator chains must be length-known |
| R3 No dynamic alloc | `#![no_std]` + no `alloc`; `[T;N]` / static pools; no `Vec`/`Box`/`String` | Heap in verify-only |
| R4 ≤2 function args | ≤2 params; param structs; `self` counts as one | Same review pressure as C |
| R5 ≤2 pointer levels | Prefer values/`&`/`&mut`; raw pointers only in HAL/FFI; pool indices over pointer graphs | |
| R6 Decls at scope top | No surprise shadowing; definite init; tight `mut` spans | Intent: analyzability |
| R7 Single return | Documented early-`Err` **or** single terminal `Result`; RAII for cleanup | Pick one crate style |
| R8 Limited preprocessor | `const`/`const fn`; macros only for reviewed boilerplate; cfg at BSP only | |
| R9 No assign-in-expression | No macros that assign-and-yield; bind then test | Language already blocks `if x = y` |
| R10 No multi-assign chains | One mutation per statement for critical state | |

Full rule text + forced shapes: [`power_of_10.md`](power_of_10.md).  
Architecture depth: [`architecture.md`](architecture.md).  
Mechanical gate: `tools/nasa_check.py` (Rust peer). Lint gate: [`flight_lints.toml`](flight_lints.toml).

---

## 2. Style Guide and Readability

| NASA C style / readability | Required Rust writing | Doc |
|---|---|---|
| Descriptive names (`sensor_temperature`) | Same descriptiveness in `snake_case` / `PascalCase` | [`style_formatting.md`](style_formatting.md) |
| Reject `temp`, `calc`, `init` | Reject same shorthand | |
| `UPPER_CASE` constants | `UPPER_SNAKE_CASE` typed `const` | |
| `typedef` / `*_t` | `PascalCase` types; **no** `_t` suffix | |
| Function ≤ 50 lines | Same numeric limit | |
| Header comment (brief/params/return) | rustdoc: params, returns, errors, “does not panic” | |
| 4 spaces, no tabs | `rustfmt` `tab_spaces = 4` | |
| Line length limit | `max_width = 100` | |
| Consistent braces | Locked `rustfmt.toml`; CI `--check` | |
| `switch` + `default` | Exhaustive `match` or reject `_` | |
| `else if` chains with final else | Same structure | |
| Bounds check before index | `.get()` / checks → `NasaError` | |
| Explicit `stdint.h` types | `u8`/`u16`/`u32`/… + newtypes | |
| Fixed buffers + length | `[u8; N]` + `length` field | |
| Cleanup reverse order | `Drop` guards / reverse release; no leak paths | [`readability.md`](readability.md) |

---

## 3. Error Handling

| NASA C error practice | Required Rust form |
|---|---|
| Return error codes; no exceptions | `NasaResult<T>`; `panic = "abort"`; no flight `unwrap` |
| No global errno as API | No thread-local last-error primary API |
| Structured logging | Non-allocating log ring; fixed entry struct |
| Graceful degradation | Mode enum + explicit transitions |
| Check then act | Validate → `Err` → else mutate |

See also [`../C/error_handling_guidelines.md`](../C/error_handling_guidelines.md) and architecture §5.

---

## 4. Memory and Architecture

| NASA C memory practice | Required Rust form |
|---|---|
| Static allocation | Static pools / arrays at compile time |
| Buffer pools | `StaticPool<T, N>` / arena types |
| Bounds-checked access | Safe getters returning `NasaResult` |
| Cache/DMA alignment | `#[repr(align(N))]`, linker sections in BSP |
| Endian clarity | Explicit `to_be_bytes` / `from_le_bytes` |
| Architecture barriers | HAL-only asm wrappers |

---

## 5. Concurrency and Real-Time

| NASA C practice | Required Rust form |
|---|---|
| Thread safety discipline | `Send`/`Sync` **plus** lock order / SPSC design |
| No unbounded threads | Static tasks at init |
| Deterministic timing | Cyclic executive / static schedule; WCET budgets |
| Priority and deadlock analysis | Still required—Rust does not prove this |

---

## 6. Commands, Resources, Environment

| NASA C practice | Required Rust form |
|---|---|
| Command ACK / reject | Typed status enum; validate before enqueue |
| Resource margins 70/85/95% | `ResourceMargins` + FDIR reactions |
| Watchdog / safe outputs | Pet after valid slice; latch modes |
| Radiation / scrub | Scrub hooks + CRC; language safety ≠ SEE immunity |

---

## 7. JPL / MISRA Intent (Not Literal MISRA-C)

| Intent | Rust enforcement |
|---|---|
| Compile with all warnings | `deny(warnings)`, Clippy denies |
| No unreachable / dead code | Deny dead_code noise; remove or cfg-gate |
| Explicit types | No implicit wild inference on public APIs—annotate signatures |
| Init before use | Compiler definite init; ban careless `MaybeUninit` |
| Analyzable expressions | Simple statements; limited macros |
| `-Wconversion` / cast discipline | `From`/`TryFrom`; deny silent truncating `as` ([`style_formatting.md`](style_formatting.md) §5.5) |
| Warnings as errors | [`toolchain.md`](toolchain.md) deny(warnings) + Clippy |

Literal MISRA-C rules do not apply to Rust source; the **intent** is captured by this standard.

Additional peer docs: [`testing.md`](testing.md), [`toolchain.md`](toolchain.md). Known incompleteness: [`review_gaps.md`](review_gaps.md).

---

## 8. Formatting Example: Same Function, Two Languages

### NASA C (compliant intent)

```c
/**
 * @brief Validates sensor data against operational limits
 * @param data Pointer to sensor data structure
 * @return VALIDATION_PASS or error code
 */
int validate_sensor_data(sensor_data_t* data) {
    int validation_result = VALIDATION_PASS;

    if (data == NULL) {
        validation_result = VALIDATION_FAIL_NULL_POINTER;
    } else if (data->temperature < MIN_TEMPERATURE) {
        validation_result = VALIDATION_FAIL_LOW_TEMPERATURE;
    } else if (data->temperature > MAX_TEMPERATURE) {
        validation_result = VALIDATION_FAIL_HIGH_TEMPERATURE;
    }

    return validation_result;
}
```

### NASA-aligned Rust (required equivalent writing)

```rust
/// Validates sensor data against operational limits.
///
/// # Parameters
/// - `measurement` — candidate sample (by value; no null)
///
/// # Returns
/// - `Ok(())` if within limits
/// - `Err(NasaError::Bounds)` if temperature outside limits
///
/// Does not panic.
pub fn validate_sensor_data(measurement: SensorMeasurement) -> NasaResult<()> {
    let mut validation_result = Ok(());

    if measurement.temperature_milli_k < MINIMUM_TEMPERATURE_MILLI_K {
        validation_result = Err(NasaError::Bounds);
    } else if measurement.temperature_milli_k > MAXIMUM_TEMPERATURE_MILLI_K {
        validation_result = Err(NasaError::Bounds);
    }

    validation_result
}
```

**What changed for safety/format parity**:

- Null check disappears—types make it impossible (stronger than C)  
- Names stay NASA-descriptive  
- Doc header preserved as rustdoc  
- Error codes preserved as `NasaResult`  
- Single-result assignment style mirrors NASA C single-return preference  
- Units encoded in field names  

---

## 9. Non-Equivalent Idioms (Do Not “Idiom Away” Safety)

| Common Rust idiom | Flight verdict | Use instead |
|---|---|---|
| `unwrap()` / `expect()` | Forbidden | `?` / `match` / `ok_or` |
| `Vec` / `format!` | Forbidden | arrays / static buffers |
| `buffer[i]` | Forbidden | `get` + error |
| Recursion / clever trees | Forbidden | iterative bounded worklists |
| `dyn Trait` in hot path | Avoid | generics / concrete types |
| Dense iterator pipelines | Avoid if bounds unclear | indexed `while` with `MAX` |
| `todo!()` | Forbidden in flight | complete path or compile-out stub module |

---

## 10. Using This Mapping in Reviews

1. Identify the NASA C rule or style clause under discussion  
2. Find its row above  
3. Confirm the Rust module follows the **Required Rust form**  
4. Confirm [`style_formatting.md`](style_formatting.md) writing rules (names, docs, rustfmt)  
5. Confirm [`architecture.md`](architecture.md) for crate/`unsafe`/alloc policy  
6. Record gaps on [`compliance_checklist.md`](compliance_checklist.md)  

---

## Summary

NASA wants C that is bounded, explicit, consistently formatted, and fault-visible. NASA-aligned Rust must **read and behave with the same discipline**: descriptive writing, mechanical formatting, `Result`-based faults, static memory, and exhaustive control flow—while using Rust’s type system to exceed C on null/aliasing where possible, never to excuse panics, heap, or cleverness on flight paths.
