/* Intentionally non-compliant assembly sample for nasa_check. */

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
