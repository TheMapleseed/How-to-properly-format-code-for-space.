/*
 * purpose: bounded SPI wait leaf
 * abi: r0 = device status pointer in / status code out; AAPCS (≤2 scalars)
 * bounds: MAX_SPI_WAIT_SPINS
 * clobbers: r0, r1, r2
 * stack: none
 */

    .equ MAX_SPI_WAIT_SPINS, 1000
    .equ MAX_COPY_WORDS, 32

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

/*
 * purpose: bounded word copy leaf
 * abi: one param-block pointer in r0 (dst, src, len); AAPCS
 * bounds: MAX_COPY_WORDS
 * clobbers: r0-r3
 * stack: none
 */
    .global copy_words_bounded
copy_words_bounded:
    @ r0 = &{dst, src, len} param block (fields loaded below)
    ldr r1, [r0, #4]          @ src
    ldr r2, [r0, #8]          @ len
    ldr r0, [r0, #0]          @ dst
    cmp r2, #MAX_COPY_WORDS
    bhi .Lerr
    movs r3, #0
.Lloop:
    cmp r3, r2
    bhs .Lok
    ldr r0, [r1, r3, lsl #2]
    adds r3, r3, #1
    b .Lloop
.Lok:
    movs r0, #0
    bx lr
.Lerr:
    movs r0, #2
    bx lr
