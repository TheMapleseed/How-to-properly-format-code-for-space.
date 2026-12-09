# Power of 10 — NASA-Aligned Rust

## Overview

This is the **Rust peer** to [`../C/power_of_10.md`](../C/power_of_10.md). Same Holzmann / JPL *shapes*: analyzable control flow, fixed bounds, no heap on flight paths, simple interfaces, limited indirection, explicit faults, and tooling that treats warnings as defects.

Rust does not get a free pass because it is “memory safe.” Flight crates must still make NASA-illegal shapes **unrepresentable** or **CI-failing**.

**Mechanical enforcement:** `tools/nasa_check.py` → `tools/checkers/rust_p10.py`  
**Lint enforcement:** [`flight_lints.toml`](flight_lints.toml), [`clippy.toml`](clippy.toml), [`toolchain.md`](toolchain.md)  
**Crosswalk:** [`c_to_rust_mapping.md`](c_to_rust_mapping.md)

---

## Rule 1 — No complex control flow

**Forbid:** recursion; `catch_unwind` as control flow; async task graphs without a proven bound; computed “goto-like” indirection (`fn()` tables without bounds).

**Require:** iterative algorithms; `panic = "abort"`; structured `Result` / `match`.

```rust
// Non-compliant
fn factorial(n: u32) -> u32 {
    if n <= 1 { 1 } else { n * factorial(n - 1) }
}

// Compliant
fn factorial_iter(n: u32) -> u32 {
    let mut result = 1u32;
    let mut i = 2u32;
    while i <= n {
        result = result.saturating_mul(i);
        i = i.saturating_add(1);
    }
    result
}
```

---

## Rule 2 — Fixed upper bounds on all loops

**Forbid:** bare `loop {}`; `while true`; unbounded `while let` / iterator chains without a named cap.

**Require:** named `const MAX_*` / `*_BOUND` / `TIMEOUT_*` in the loop condition or an explicit counter with error exit.

```rust
const MAX_POLL: u32 = 1_000;

// Compliant
fn poll_ready(flag: &AtomicBool) -> Result<(), NasaError> {
    let mut spins = 0u32;
    while !flag.load(Ordering::Acquire) {
        if spins >= MAX_POLL {
            return Err(NasaError::Timeout);
        }
        spins = spins.saturating_add(1);
    }
    Ok(())
}
```

---

## Rule 3 — No dynamic allocation on flight paths

**Forbid:** `Vec`, `Box`, `String`, `format!`, `vec!`, `alloc::`, `HashMap` / heap collections, `Rc`/`Arc`/`Cow` on flight crates.

**Require:** `#![no_std]` + no `alloc` on `nasa_core`; `[T; N]` and static pools.

```rust
// Non-compliant
fn collect(xs: &[u8]) -> Vec<u8> { xs.to_vec() }

// Compliant
const MAX_COPY: usize = 32;
fn collect(xs: &[u8], out: &mut [u8; MAX_COPY]) -> Result<usize, NasaError> {
    if xs.len() > MAX_COPY {
        return Err(NasaError::BufferTooSmall);
    }
    let mut n = 0usize;
    while n < xs.len() {
        out[n] = xs[n]; // prefer get/get_mut in new code; bound already proven
        n += 1;
    }
    Ok(n)
}
```

---

## Rule 4 — At most two parameters (plus structured params)

**Forbid:** functions with more than two parameters (methods: `self` counts as one).

**Require:** param structs / newtypes for multi-field inputs.

```rust
// Non-compliant
fn process(a: u32, b: u32, c: u32, d: u32) -> u32 { a + b + c + d }

// Compliant
struct ProcessParams { a: u32, b: u32, c: u32, d: u32 }
fn process(p: ProcessParams) -> u32 { p.a + p.b + p.c + p.d }
```

---

## Rule 5 — Limit indirection

**Forbid:** multi-level raw pointers (`*mut *mut T`); pointer graphs in core; unchecked indexing as the default API.

**Require:** values, `&` / `&mut`, pool indices; HAL/FFI raw pointers only with `SAFETY:` comments.

---

## Rule 6 — Declarations / analyzable scopes

**Forbid:** surprising shadowing of critical state; `MaybeUninit` / `transmute` without inventory.

**Require:** tight `mut` spans; definite initialization; clear validate-then-mutate blocks.

---

## Rule 7 — Explicit, total exits

**Forbid:** discarded `Result` (`let _ = …` on fallible calls without justification); flight `unwrap` / `expect` / `panic!`.

**Require:** crate-wide style: early-`Err` **or** single terminal `Result`; document “does not panic” on public flight APIs.

---

## Rule 8 — Limited “preprocessor” equivalents

**Forbid:** cfg sprawl inside core logic; unreviewed `macro_rules!` that hide control flow; `include!` of generated logic without review.

**Require:** `const` / `const fn`; macros only for reviewed boilerplate; `cfg` at BSP boundaries.

---

## Rule 9 — No hidden assignment / side effects in conditions

**Forbid:** macros that assign-and-yield into `if`/`while` conditions; side-effecting conditions.

**Require:** bind, then test (Rust already blocks `if x = y`).

---

## Rule 10 — All warnings are defects

**Forbid:** shipping with Clippy allows for `unwrap_used`, `expect_used`, `panic`, `indexing_slicing`, `undocumented_unsafe_blocks`.

**Require:** workspace `deny(warnings)`; Clippy `-D warnings` on flight profiles; pinned toolchain ([`toolchain.md`](toolchain.md), [`clippy.toml`](clippy.toml)).

---

## Forced shape summary

| Shape | Forced by |
|-------|-----------|
| No recursion / panic control flow | `rust_p10` + Clippy + architecture review |
| Bounded loops | `rust_p10` |
| No heap | `rust_p10` + `no_std`/feature policy + deny |
| ≤2 params | `rust_p10` |
| Checked access / documented unsafe | `rust_p10` + Clippy |
| Warnings as errors | `flight_lints.toml` / CI |

This is **compliance forcing for NASA P10 intent**, not a DO-178C certificate.
