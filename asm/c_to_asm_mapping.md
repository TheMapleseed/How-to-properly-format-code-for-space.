# NASA C → NASA-Aligned Assembly Mapping

## Overview

Crosswalk from the NASA C corpus ([`../C/`](../C/README.rst)) to required assembly practice. Preserve **assurance properties**, not C syntax.

Parent: [`README.rst`](README.rst). Full P10 text: [`power_of_10.md`](power_of_10.md).  
Gates: [`assembler_gates.md`](assembler_gates.md). Details: [`architecture.md`](architecture.md), [`style_formatting.md`](style_formatting.md).  
Mechanical: `tools/nasa_check.py` (Asm peer).

---

## 1. Power of 10

| Power of 10 (C) | Required assembly form | Forced by |
|---|---|---|
| R1 No goto/setjmp/recursion | No spaghetti labels; no recursion; no unchecked computed jumps | `asm_p10` |
| R2 Fixed loop bounds | Counter + named max on every backward branch; timeout on polls | `asm_p10` |
| R3 No dynamic alloc | Static stacks/buffers; no heap in asm | `asm_p10` |
| R4 ≤2 parameters | ABI: ≤2 scalars or one pointer to validated block | `asm_p10` + headers |
| R5 Limited indirection | Bound-check before index; avoid pointer chains | `asm_p10` |
| R6 Decls at scope top | Fixed prologue order: save → FP → loads → body | headers + style |
| R7 Single return | One epilogue restore label (framed routines) | `asm_p10` |
| R8 Limited preprocessor | Shared `.equ`/headers; cfg only in BSP | `asm_p10` |
| R9 No assign-in-expression | Separate compare/branch from unrelated ops | style review |
| R10 Warnings as defects | Assembler `-Werror`; listings/maps | [`assembler_gates.md`](assembler_gates.md) |

---

## 2. Style and readability

| NASA C style | Assembly writing |
|---|---|
| Descriptive names | Descriptive globals/labels |
| Function ≤ 50 lines | Prefer short leaves; split if listing exceeds ~50–80 instructions of logic |
| Header comments | Routine header block (purpose, ABI, bounds, clobbers, stack) |
| 4-space / consistent braces | Consistent indent; labels column 0; one insn/line |
| Explicit widths (`stdint`) | Explicit load sizes (`ldrb`/`ldrh`/`ldr`); document width |
| Bounds before index | `cmp`/`bhs` before scaled index |
| Error return codes | ABI return register; shared error codes with C |
| Fixed buffers | Linker-sized regions; length in registers checked |

---

## 3. Errors, RT, concurrency, commands

| NASA C practice | Assembly form |
|---|---|
| Return codes, no exceptions | Integer status in return reg; no “panic” loops without FDIR label |
| WCET / deterministic timing | Bounded loops; measure leaves; no hidden retries |
| Thread safety | ISR vs task: separate stacks; critical sections shortest possible |
| Command validate→ACK | **Not in asm** — stay in C/Rust; asm only moves bytes/acks hardware |
| Resource margins | Static sizes; expose symbols for usage telemetry if needed |
| Watchdog | Pet from C schedule; asm may hit kick register only in approved stub |

---

## 4. Compiler / JPL intent

| Intent | Assembly enforcement |
|---|---|
| Warnings as errors | Assembler warnings denied; unused entry points reviewed |
| Listings for review | Keep `.lst` / map files in config management |
| No dead code | No unreachable labels in flight images |
| Init before use | Clear BSS / load data before use; boot owns zeroing |

---

## 5. Side-by-side: bounded copy

### NASA C (intent)

```c
int nasa_copy_bounded(uint8_t *dst, const uint8_t *src, uint32_t len) {
    uint32_t i;
    if (dst == NULL || src == NULL) {
        return ERROR_INVALID_PARAMETER;
    }
    if (len > MAX_COPY_BYTES) {
        return ERROR_BOUNDS;
    }
    for (i = 0U; i < len; i++) {
        dst[i] = src[i];
    }
    return 0;
}
```

### NASA-aligned asm (intent; ARM Thumb-2 sketch)

```asm
@ See style_formatting.md for full header fields
        .global nasa_asm_memcpy_bounded
nasa_asm_memcpy_bounded:
        cmp     r0, #0
        beq     .Lerr_param
        cmp     r1, #0
        beq     .Lerr_param
        cmp     r2, #MAX_COPY_BYTES
        bhi     .Lerr_bounds
        movs    r3, #0
.Lloop:
        cmp     r3, r2
        bhs     .Lok
        ldrb    r4, [r1, r3]
        strb    r4, [r0, r3]
        adds    r3, r3, #1
        b       .Lloop
.Lok:
        movs    r0, #0
        bx      lr
.Lerr_param:
        movs    r0, #ERR_INVALID_PARAMETER
        bx      lr
.Lerr_bounds:
        movs    r0, #ERR_BOUNDS
        bx      lr
```

(Production code must save/restore callee-saved regs per ABI—omitted here for brevity; required in flight.)

---

## 6. Anti-patterns

| Pattern | Verdict |
|---|---|
| Infinite `wfi`/`spin` without supervised recovery policy | Fail (unless idle thread with documented wake) |
| Self-modifying code | Forbidden |
| Undocumented `svc`/`smc`/`msr` | Forbidden until inventoried |
| Jump via unverified function pointer from uplink | Forbidden |
| Using asm for whole command decoder | Fail — belongs in C/Rust |
| Hidden stack allocation via large immediates | Fail |

---

## 7. Review use

1. Identify the NASA C rule  
2. Find the row above  
3. Confirm asm listing satisfies the assembly column  
4. Check [`style_formatting.md`](style_formatting.md) headers/bounds  
5. Record on [`compliance_checklist.md`](compliance_checklist.md)  

---

## Summary

Assembly that “fits” NASA C is assembly that a Power of 10 reviewer can bound, that talks to C through a clean ABI, and that never takes on jobs the C/Rust layers should own.
