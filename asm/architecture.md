# NASA-Aligned Assembly Architecture

## Overview

This document is part of the peer **NASA-aligned Assembly standard** in [`asm/`](README.rst). It describes how assembly fits the same safety intent as the NASA C corpus in [`../c-rules/`](../c-rules/README.rst): analyzable control flow, bounded loops and stack, static memory, explicit fault behavior, and reviewable interfaces to C.

**Principle**: Assembly is a **quarantined leaf layer**, not an application language. Prefer C (or NASA-aligned Rust) for logic; use asm only where the safety case requires it.

Index: [`README.rst`](README.rst). Style: [`style_formatting.md`](style_formatting.md). Mapping: [`c_to_asm_mapping.md`](c_to_asm_mapping.md).

---

## 1. Allowed roles for assembly

| Role | Allowed | Notes |
|---|---|---|
| Reset / boot / vector table | Yes | Document entry, MPU/MMU init order |
| Interrupt / exception prologue-epilogue | Yes | Fixed register save set; bounded length |
| Context switch | Yes | Owned by runtime; single approved implementation |
| Memory barriers / cache / TLB ops | Yes | Thin wrappers; no policy logic |
| Privileged system-register access | Yes | Named routines; inventory like Rust `unsafe` |
| Cycle-critical leaf math/bit ops | Conditional | Only with WCET evidence and C-callable ABI |
| Application state machines / FDIR | **No** | Keep in C/Rust |
| Heap managers / dynamic loaders | **No** (unless whole allocator is formally approved) | Align with Power of 10 Rule 3 |
| Self-modifying code | **Forbidden** | Breaks analyzability and cache assumptions |

---

## 2. Placement in the flight stack

```
Application / FDIR / commands     →  C or NASA-aligned Rust (nasa_core)
Runtime / drivers (most)          →  C or reviewed HAL
Privileged / boot / ISR glue      →  asm (this standard)
Hardware                          →  documented memory map
```

**Rules**:

1. Asm modules do not call deep into application logic.
2. C-callable asm exports a fixed symbol ABI; C headers declare prototypes.
3. Every asm source file appears in the software configuration index with ISA, assembler, and review date.
4. Asm LOC and branch count are release metrics (minimize).

---

## 3. Power of 10 → Assembly

### Rule 1: Avoid complex flow control

**C**: No `goto` / `setjmp` / recursion for analyzability.

**Asm**:

- One **entry label** and a small set of **local** labels per routine; no computed `br`/`bx` to arbitrary registers except vetted indirect-call tables with fixed bounds.
- No recursion. Leaf routines only, or clearly documented non-recursive mutual calls with fixed max depth **1** (prefer none).
- Prefer straight-line code + conditional branches forward/back to named labels over jump tables unless the table is `const`/read-only and exhaustively listed in comments.
- No overlapping “spaghetti” entry points into the middle of another routine.

**Non-compliant (ARM-ish pseudocode)**: branch to register holding an unverified function pointer from telemetry.

**Compliant**: `bl approved_c_handler` or a read-only table of `N` fixed handlers with index checked `0 .. N-1` first.

### Rule 2: Fixed upper bounds on loops

Every spin/poll/copy loop has:

1. A named maximum iteration constant (equate / `.equ` / `#define` in a shared header)
2. A counter register or memory location decremented/incremented each iteration
3. An exit path when the bound is hit that signals error to C (`return code` in ABI register) or takes a documented safe action

**Non-compliant**: `1: ...; b 1b` wait-for-flag with no timeout.  
**Compliant**: timeout counter initialized from `MAX_SPI_WAIT_SPINS`; on expiry set error code and return.

### Rule 3: No dynamic memory allocation

- No `sbrk`, heap free-lists, or runtime growth of stacks in flight asm.
- Stacks are **static** per task/ISR, sized at link time; document high-water measurement method.
- Buffers live in named sections (`.bss`, `.data`, DMA regions) with fixed sizes.

### Rule 4: Simple interfaces (≤ 2 “parameters”)

Map to **ABI argument registers** (and one return). Prefer:

- C wrapper with a struct → asm takes a single pointer to a validated param block, **or**
- At most two scalar arguments in the platform ABI

Document the calling convention (AAPCS, Power ABI, SysV, etc.) at the top of each exported symbol.

### Rule 5: Limited indirection

- Avoid chains of pointer chasing in asm; load once into a register, bound-check, then use.
- Double indirection only when implementing a fixed, reviewed table of handlers.
- Never index an array without an explicit unsigned compare against a named length.

### Rule 6: Declaration / setup discipline

At routine entry, in a fixed order:

1. Comment block (see style guide)
2. Save callee-saved registers (exact list)
3. Establish frame pointer if required by program policy
4. Load constants / bases
5. Body
6. Restore and return through **one** epilogue label when practical

### Rule 7: Single exit (analyzability)

Prefer one `bx lr` / `ret` epilogue. Multiple early exits are allowed only if each branches to the **same** epilogue label that restores the stack and registers—mirroring NASA C single-return intent.

### Rule 8: No preprocessor sprawl

- Shared constants in one header / `.inc` reviewed like C headers.
- Conditional assembly (`#ifdef`) limited to **board/BSP** files, not sprinkled through leaf math.
- No macro that expands to unbounded loops or hidden stack allocation.

### Rule 9: No “assign in condition” obscurity

Do not combine flag-setting ops with unrelated control in ways that hide the loop bound check. Separate: load → compare → branch → body.

### Rule 10: No multi-assign obscurity

One architectural effect per instruction line in review listings; do not rely on obscure side effects of macros that clobber many registers silently—list clobbers explicitly (for inline asm, the compiler clobber list; for standalone asm, the comment block).

---

## 4. Stack and calling convention

| Requirement | Detail |
|---|---|
| Static stacks | Per task/ISR; linker symbols for base/limit |
| Overflow detection | Guard region and/or canary policy per program |
| ABI compliance | Match C compiler exactly; document ABI variant |
| Red zone | If ABI has a red zone, state whether ISRs honor it |
| Frame records | Use FP when required for trace/WCET tools |
| ISR stack | Separate from task stack when architecture allows |

On entry to an exported function:

```text
; Save required callee-saved regs
; Optionally: cmp sp, stack_limit; b.lo stack_fault
```

---

## 5. Interrupts and exceptions

1. Minimum work in ISR asm: save state → acknowledge hardware → signal task/C handler → restore → return.
2. No unbounded polls inside ISR.
3. Nested interrupts only if program policy allows; document max nesting and stack budget.
4. Vector table is read-only after init; entries point to known labels only.
5. Fault handlers (HardFault, machine check, etc.) capture a **fixed** forensic frame into a static buffer, then reset or safe-hold—never attempt complex recovery in asm.

---

## 6. Memory map and sections

- All absolute addresses come from the **linker script** or approved header; no magic literals without a named symbol.
- Separate sections for: code (`.text`), rodata, data, bss, DMA, vectors.
- Execute-only / non-executable data enforced by MPU where available; asm that needs to write code pages is **forbidden** in flight.
- Endianness: document; multi-byte constants use explicit encodings.

---

## 7. Error reporting to C

Asm does not use C `errno`. Use the platform ABI return register:

| Value | Meaning (example program policy) |
|---|---|
| 0 | Success |
| nonzero | `NasaError`-compatible code agreed with C headers |

C prototypes:

```c
int32_t nasa_asm_copy_bounded(void *dst, const void *src, uint32_t len);
```

On bound failure, asm returns the error code **without** writing past `dst`.

---

## 8. Inline assembly in C

Prefer **standalone** `.S` / `.s` files for anything beyond one barrier.

If GCC/Clang extended asm is used:

- `volatile` when side effects matter
- Complete clobber lists
- No operand constraints that allow the compiler to delete safety checks
- Same loop-bound and review rules as standalone asm
- Quarantine in HAL/BSP translation units only

---

## 9. Relationship to Rust and C

| Language | Typical owner |
|---|---|
| C `c-rules/` | Application, most drivers |
| Rust `rust/` | Optional peer application/HAL with `unsafe` quarantine |
| Asm `asm/` | Boot, vectors, barriers, ISR glue, rare leaves |

Rust `asm!` blocks follow this standard’s Power of 10 and style intent **and** the Rust `unsafe` inventory in [`../rust/architecture.md`](../rust/architecture.md).

---

## 10. Verification

- Assemble with listings (`.lst`) archived for review.
- Objdump of flight image compared to expected symbols.
- WCET: measure leaf routines on target; document compiler/assembler flags.
- Stack analysis: static estimate + HIL high-water.
- Fault injection: timeout paths, bad lengths, deliberate stack near-limit (lab only).

---

## Summary

NASA-aligned assembly is small, bounded, ABI-clean, statically allocated, and written for human and tool review—the Power of 10 applied where the type system cannot help. Keep it thin; keep C/Rust thick.
