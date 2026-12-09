# NASA-Aligned Assembly Style and Formatting

## Overview

How assembly must be **formatted and written** so it is as reviewable as NASA C ([`../c-rules/style_guide.md`](../c-rules/style_guide.md), [`../c-rules/enhanced_code_readability.md`](../c-rules/enhanced_code_readability.md)). Syntax differs by ISA and assembler (GNU `as`, ARMASM, etc.); **meaning and layout rules** do not.

Index: [`README.rst`](README.rst). Architecture: [`architecture.md`](architecture.md).

---

## 1. File and module structure

1. File header comment (purpose, ISA, ABI, assembler, review ID)
2. Includes / `.include` of shared constants (minimal)
3. Section directives (`.syntax`, `.cpu`, `.section`)
4. Exported globals (`.global` / `.globl`) with C names
5. Routines in dependency order (lowest leaves first) or alphabetical within privilege class
6. Local data after code or in dedicated data files—program picks one policy and sticks to it

**One routine family per file** when practical (`boot.S`, `irq_trampoline.S`, `barrier.S`). Avoid mega-files.

---

## 2. Naming

| Item | Form | Example |
|---|---|---|
| Exported C-callable symbol | C ABI name, descriptive | `nasa_asm_memcpy_bounded` |
| Local labels | descriptive or numeric per assembler; prefer descriptive for non-trivial | `copy_loop`, `copy_done`, `copy_err` |
| Constants | `UPPER_SNAKE` via `.equ` / header | `MAX_COPY_BYTES` |
| Registers in comments | architectural names | `r0`/`x0`/`r3` — state role: `dst`, `src`, `len` |

Reject cryptic exports: `f1`, `do`, `tmp_fn`.

---

## 3. Mandatory routine header (NASA C function-header parity)

Every exported symbol and every non-trivial local routine:

```asm
@-----------------------------------------------------------------------------
@ nasa_asm_memcpy_bounded
@ Purpose : Bounded copy; returns 0 or error code
@ ISA     : ARMv7-M, Thumb-2, AAPCS
@ Inputs  : r0 = dst, r1 = src, r2 = len (bytes)
@ Outputs : r0 = 0 success, else NASA error code; memory[dst..] updated only on success path prefix policy documented
@ Clobbers: r3, r4 (callee-saved r4 saved/restored)
@ Bounds  : len <= MAX_COPY_BYTES; fails if dst/src null (0)
@ Stack   : 8 bytes local
@ Notes   : No overlap support (memcpy not memmove)
@-----------------------------------------------------------------------------
        .global nasa_asm_memcpy_bounded
        .type   nasa_asm_memcpy_bounded, %function
nasa_asm_memcpy_bounded:
```

Adapt comment marker (`@`, `#`, `;`) to the assembler; keep the **fields**.

---

## 4. Layout and readability

| Rule | Requirement |
|---|---|
| Indent | Consistent instruction indent (typically one tab or 8 spaces); labels in column 0 |
| One instruction per line | No multiple instructions separated by `;` on one line in flight code |
| Blank lines | One blank line between routines; none randomly inside tight loops except before bound-check comments |
| Columns | Optional mild alignment of operands; do not fight reviewer diffs with elaborate spacing art |
| Case | Directives lowercase (GAS); opcodes per ISA convention—pick one and keep it file-wide |

**Compliant loop shape**:

```asm
        mov     r3, #0                  @ bytes_copied
copy_loop:
        cmp     r3, r2
        bhs     copy_done
        cmp     r3, #MAX_COPY_BYTES
        bhs     copy_err
        ldrb    r4, [r1, r3]
        strb    r4, [r0, r3]
        adds    r3, r3, #1
        b       copy_loop
copy_done:
        movs    r0, #0
        b       copy_epilogue
copy_err:
        movs    r0, #ERR_BOUNDS
copy_epilogue:
        ...
        bx      lr
```

---

## 5. Comments

| Required | Forbidden |
|---|---|
| Why a bound exists; ISR latency assumption | Restating `adds r3, #1` as “increment r3” |
| Clobber / ABI notes | Jokes, TODOs without ticket |
| Memory-ordering rationale for barriers | Commented-out dead code left in flight |

---

## 6. Constants and magic numbers

- No bare timeouts or sizes in instructions without a named `.equ` / include
- Share limits with C via a common header generated or maintained in lockstep (`MAX_COPY_BYTES` must match C)

---

## 7. Control-flow writing style

- Forward conditional branches for error paths when readable
- Every backward branch is a **loop** and must show the bound in adjacent comments + counter
- Fall-through into another routine is **forbidden**; use explicit branch to entry label
- Switch-like dispatch: table in `.rodata` with length equate and bounds check before index scale

---

## 8. Data and literals

- Put large immediates in literal pools / `.rodata` with labels
- Align as required by ISA (`ALIGN` / `.align`); document packed exceptions
- Do not embed mutable file-scope state without `nasa_` / module prefix and ownership comment

---

## 9. Inline asm style (C side)

```c
/* Barrier: full system DSB+ISB. Clobbers memory. */
#define NASA_ASM_FULL_FENCE() \
    __asm__ volatile ("dsb sy\n\tisb sy" ::: "memory")
```

- Macro names `UPPER_SNAKE`, NASA-descriptive
- Always `volatile` + memory clobber for fences
- No loop macros without a C-visible bound parameter

---

## 10. Style checklist

- [ ] File + routine headers complete  
- [ ] Descriptive exported names  
- [ ] One instruction per line; consistent indent  
- [ ] Named constants for all bounds/timeouts  
- [ ] Loops show counter + max  
- [ ] Single epilogue restore path for exports  
- [ ] Clobbers / stack depth documented  
- [ ] No dead commented-out asm in flight  

---

## Summary

Write assembly like NASA writes C: descriptive names, documented contracts, visible bounds, boring layout. The assembler will not enforce meaning—reviewers and listings must.
