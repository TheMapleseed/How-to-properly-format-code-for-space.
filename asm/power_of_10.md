# Power of 10 — NASA-Aligned Assembly

## Overview

Peer to [`../C/power_of_10.md`](../C/power_of_10.md) and [`../rust/power_of_10.md`](../rust/power_of_10.md). Same Holzmann / JPL *shapes*, applied where assembly is allowed: boot, vectors, ISR glue, barriers, and justified leaves.

Assembly has **no** type system. NASA compliance is forced by **structure + named bounds + ABI docs + mechanical checks**.

**Mechanical enforcement:** `tools/nasa_check.py` → `tools/checkers/asm_p10.py`  
**Build gates:** [`assembler_gates.md`](assembler_gates.md), [`toolchain.md`](toolchain.md)  
**Crosswalk:** [`c_to_asm_mapping.md`](c_to_asm_mapping.md)

---

## Rule 1 — No complex control flow

**Forbid:** recursion; spaghetti mid-routine entry; unchecked computed jumps (`bx rN`, `br xN`, `jmp *`) without a fixed table + index check.

**Require:** one entry per export; local labels only; forward/back branches to named labels; leaf call graphs.

```asm
@ Non-compliant: branch to unverified register
    bx  r2

@ Compliant: bounded table index then load handler
    cmp r0, #N_HANDLERS
    bhs .Lerr
    adr r1, handler_table
    ldr r1, [r1, r0, lsl #2]
    blx r1
```

---

## Rule 2 — Fixed upper bounds on loops

**Forbid:** `b .` / `beq 1b` polls with no counter; backward edges without a named max.

**Require:** `.equ MAX_*` (or shared header); counter init; timeout/error path to C ABI.

```asm
    .equ MAX_SPI_WAIT_SPINS, 1000
    mov r1, #MAX_SPI_WAIT_SPINS
1:  @ ... poll ...
    subs r1, r1, #1
    bne 1b
    @ timeout → error code in return reg
```

---

## Rule 3 — No dynamic allocation

**Forbid:** `malloc`/`free`/`sbrk`/`brk`; runtime stack growth; heap free-lists in asm.

**Require:** static stacks/buffers in named sections; sizes at link time.

---

## Rule 4 — At most two “parameters”

**Forbid:** informal multi-register ABIs without a param-block pointer.

**Require:** ≤2 scalar ABI args **or** one pointer to a validated param block; document in the routine header `abi:` line.

---

## Rule 5 — Limit indirection

**Forbid:** scaled/indexed loads without a preceding unsigned bound compare; pointer-chasing chains in leaves.

**Require:** load base once; `cmp` / `bhs` against named length; then access.

---

## Rule 6 — Fixed prologue / setup discipline

**Forbid:** body instructions before documented save/frame setup on non-leaf routines.

**Require:** header block; then save → frame → loads → body (see [`style_formatting.md`](style_formatting.md)).

---

## Rule 7 — Single epilogue restore path

**Forbid:** many scattered `bx lr` / `ret` restore sequences with divergent register restores.

**Require:** one labeled epilogue (`.Lret` / `done:`) that restores and returns; errors branch there with a status code.

---

## Rule 8 — Limited preprocessor equivalents

**Forbid:** large unreviewed `.macro` packages that hide control flow; `#ifdef` forests inside leaves.

**Require:** shared `.equ` / C headers for maxima and error codes; macros only for reviewed boilerplate.

---

## Rule 9 — Separated compare / branch

**Forbid:** packing unrelated side effects into flag-setting sequences that obscure the branch predicate.

**Require:** clear `cmp`/`tst` then branch; one concern per instruction line.

---

## Rule 10 — Warnings and listings are defects gates

**Forbid:** ignored assembler warnings; shipping without listings/maps for reviewed leaves.

**Require:** warnings-as-errors; retain `.lst` + linker map; run `tools/nasa_check.py` on flight `.S`/`.s`.

---

## Forced shape summary

| Shape | Forced by |
|-------|-----------|
| No unchecked computed jumps / recursion | `asm_p10` |
| Named loop bounds + timeout | `asm_p10` |
| No heap | `asm_p10` |
| Header ABI/bounds/clobbers | `asm_p10` |
| Single epilogue / leaf size | `asm_p10` |
| Warnings / listings | [`assembler_gates.md`](assembler_gates.md) |

This forces **NASA P10 intent for asm leaves** — not DO-178C credit by itself.
