/* Intentionally non-compliant assembly sample for nasa_check (P10). */

    .global spin_poll
spin_poll:
1:  ldr r0, [r1]
    cmp r0, #0
    beq 1b
    bx lr

    .global jump_reg
jump_reg:
    bx r2

    .global use_heap
use_heap:
    bl malloc
    bx lr

    .global unchecked_index
unchecked_index:
    ldr r0, [r1, r2, lsl #2]
    bx lr

    .macro HIDE_FLOW reg
    bx \reg
    .endm

    .global recurse_ish
recurse_ish:
    bl recurse_ish
    bx lr
