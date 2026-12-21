/* QEMU Stellaris LM3S6965EVB */
ENTRY(reset)
MEMORY {
    FLASH (rx)  : ORIGIN = 0x00000000, LENGTH = 256K
    RAM   (rwx) : ORIGIN = 0x20000000, LENGTH = 64K
}
_stack_top = ORIGIN(RAM) + LENGTH(RAM);

SECTIONS {
    .vectors : { KEEP(*(.vectors)) } > FLASH
    .text : { *(.text .text.*) *(.rodata .rodata.*) } > FLASH
    .ARM.exidx : { *(.ARM.exidx*) } > FLASH
    .data : { *(.data .data.*) } > RAM
    .bss (NOLOAD) : ALIGN(4) {
        _bss_start = .;
        *(.bss .bss.* COMMON)
        . = ALIGN(4);
        _bss_end = .;
    } > RAM
}
ASSERT(SIZEOF(.vectors) == 8, "expected stack pointer and Thumb reset vector")
ASSERT(SIZEOF(.data) == 0, "startup only initializes .bss")
ASSERT(_bss_end + 4096 <= _stack_top, "keep at least 4 KiB for the stack")
