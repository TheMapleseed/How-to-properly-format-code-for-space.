# NASA-Aligned Assembly Toolchain

## Overview

Peer to [`../C/compiler_specific_guidelines.md`](../C/compiler_specific_guidelines.md) and [`../rust/toolchain.md`](../rust/toolchain.md), focused on assembling and linking mixed C/asm flight images.

Index: [`README.rst`](README.rst).

**Repository mechanical check (P10 shape parity with C/Rust):**

```bash
tools/nasa_check.py path/to/leaf.S
```

Implements [`power_of_10.md`](power_of_10.md) via `tools/checkers/asm_p10.py` (not Cobra).  
Also apply [`assembler_gates.md`](assembler_gates.md) (warnings-as-errors, listings).  
See [`../docs/current_system_state.md`](../docs/current_system_state.md).

---

## 1. Pin the toolchain

| Item | Requirement |
|---|---|
| Assembler | Document exact GNU `as` / `clang` integrated assembler / vendor tool + version |
| Same family as C | Asm and C for a core share one toolchain release when possible |
| Flags archived | CPU, FPU, Thumb/ARM mode, endianness in the safety case |
| Listings | Generate and retain assembler listings for review |
| Map files | Linker map under configuration control |

Example (illustrative ARM embedded):

```bash
arm-none-eabi-gcc -c -mcpu=cortex-m4 -mthumb -Wall -Werror \
  -Wa,-adhlns=nasa_asm_memcpy_bounded.lst \
  -o nasa_asm_memcpy_bounded.o nasa_asm_memcpy_bounded.S
```

Treat assembler warnings as errors (`-Werror` / tool equivalent).

---

## 2. Source form

| Prefer | Avoid |
|---|---|
| `.S` (preprocessed) when sharing C headers for error codes / max sizes | Silent drift between C `#define` and asm immediates |
| Explicit `.syntax unified` / CPU directives in file | Relying on ambient undocumented defaults |
| C prototypes in a dedicated header | Undeclared symbols |

---

## 3. Link and memory

- Linker script owns absolute layout; asm references **symbols**, not hard-coded flash addresses (except documented vector/boot cases).
- Keep vector table and boot in known sections.
- Discard dead code sections only with evidence no required handler was GC’d (`KEEP()` where needed).

---

## 4. Mixed language builds

1. C is the primary translation unit owner for applications.  
2. Asm objects listed explicitly in the build.  
3. LTO: if enabled, verify asm symbols are not broken; many programs **exclude** pure asm leaves from LTO or validate thoroughly.  
4. Same `panic`/`fault` strategy as C: fault handlers are asm stubs calling C FDIR when safe.

---

## 5. Disassembly checks

Release gate sample:

```bash
arm-none-eabi-objdump -d flight.elf > flight.dis
# verify: no unexpected absolute jumps; expected symbols present; ISR sizes within budget
```

Compare critical routines against reviewed listings after any toolchain bump.

---

## 6. Inline asm policy

- Prefer standalone `.S` for anything with loops or >~5 instructions.  
- Extended asm: complete clobbers, `volatile`, reviewed like standalone.  
- Ban inline asm in application `.c` files outside HAL/BSP.

---

## 7. Toolchain checklist

- [ ] Assembler/compiler versions pinned  
- [ ] CPU/ABI flags documented  
- [ ] Listings + map files retained  
- [ ] Warnings as errors  
- [ ] Shared constants with C via headers  
- [ ] Objdump/spot-check after tool upgrades  
- [ ] LTO interaction with asm validated or disabled for those objects  

---

## Summary

Assemble like NASA compiles C: pinned tools, warnings denied, listings for humans, linker scripts as the single source of truth for addresses.
