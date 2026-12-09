# NASA-Aligned Assembly Compliance Checklist

## Overview

Audit assembly against the peer standard in [`asm/`](README.rst). Parallels [`../C/compliance_checklist.md`](../C/compliance_checklist.md) and [`../rust/compliance_checklist.md`](../rust/compliance_checklist.md).

Mark items only with evidence (listings, review records, map files).

---

## A. Scope and placement

- [ ] Asm limited to allowed roles (boot, ISR glue, barriers, approved leaves)—see [`architecture.md`](architecture.md)
- [ ] No application/FDIR/command logic in asm
- [ ] Each asm file listed in configuration management with ISA + tool version

## B. Power of 10 ([`power_of_10.md`](power_of_10.md))

Rule-by-rule (same shapes as C / Rust):

- [ ] **R1** No recursion; no unchecked computed jumps
- [ ] **R2** Every loop/poll has named `MAX_*` / `TIMEOUT_*` + error path
- [ ] **R3** No heap / dynamic stack growth
- [ ] **R4** ≤2 scalar args or one param-block pointer; ABI documented
- [ ] **R5** Bounds check before indexed addressing
- [ ] **R6** Header + fixed prologue discipline
- [ ] **R7** Single epilogue restore path for framed exports
- [ ] **R8** Shared `.equ`/headers; no macro/#ifdef forests in leaves
- [ ] **R9** Clear compare-then-branch; one insn per line
- [ ] **R10** Assembler warnings-as-errors; listings/maps retained
- [ ] No self-modifying code
- [ ] `tools/nasa_check.py` clean on flight `.S`/`.s`

## C. Style and writing ([`style_formatting.md`](style_formatting.md))

- [ ] File and routine headers complete (purpose, ABI, bounds, clobbers, stack)
- [ ] Descriptive symbol names
- [ ] One instruction per line; consistent indent
- [ ] No dead commented-out flight asm

## D. Toolchain ([`toolchain.md`](toolchain.md))

- [ ] Assembler/compiler pinned; warnings as errors
- [ ] Listings and linker map retained
- [ ] Shared error codes / maxima with C headers
- [ ] Objdump/review after toolchain changes
- [ ] `tools/nasa_check.py` run on flight `.S`/`.s` (Asm peer P10 engine — not Cobra)

## E. Interrupts and stack

- [ ] Static stacks sized; limit strategy documented
- [ ] ISR work minimized and bounded
- [ ] Vector table entries point only at known labels

## F. Verification

- [ ] WCET or budget argument for each flight leaf
- [ ] Timeout / bad-length paths tested (HIL or unit via C wrapper)
- [ ] Stack high-water measured in lab

## G. Honesty

- [ ] Asm not used to bypass C/Rust safety reviews
- [ ] Cross-check with [`c_to_asm_mapping.md`](c_to_asm_mapping.md) for project-critical C rules

---

## Scoring guidance

| Band | Meaning |
|---|---|
| Fully compliant | No open items on flight asm scope |
| Minor | Comment/naming gaps only |
| Moderate | Missing bound on a non-ISR path, incomplete headers |
| Major | Infinite poll, heap, self-modifying, unchecked jump table, app logic in asm |

---

## Summary

Pass means the assembly is a thin, bounded, ABI-clean servant of NASA C safety intent—not a parallel unmanaged codebase.
