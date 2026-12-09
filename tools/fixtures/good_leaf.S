/*
 * purpose: bounded SPI wait leaf
 * abi: r0 = status out; AAPCS
 * bounds: MAX_SPI_WAIT_SPINS
 * clobbers: r0, r1, r2
 * stack: none
 */

    .equ MAX_SPI_WAIT_SPINS, 1000

    .global spi_wait_ready
spi_wait_ready:
    mov r1, #MAX_SPI_WAIT_SPINS
1:  ldr r2, [r0]
    tst r2, #1
    bne 2f
    subs r1, r1, #1
    bne 1b
    mov r0, #1          /* timeout */
    bx lr
2:  mov r0, #0          /* ok */
    bx lr
