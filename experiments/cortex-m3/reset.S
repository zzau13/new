.syntax unified
.thumb
.section .vectors,"a",%progbits
.word _stack_top
.word reset

.section .text.reset,"ax",%progbits
.global reset
.thumb_func
reset:
    ldr r0, =_bss_start
    ldr r1, =_bss_end
    movs r2, #0
1:
    cmp r0, r1
    bhs 2f
    str r2, [r0], #4
    b 1b
2:
    b run
