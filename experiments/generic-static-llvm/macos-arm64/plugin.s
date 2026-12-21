	.build_version macos, 14, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_bind_slots
	.p2align	2
_bind_slots:
	.cfi_startproc
	stp	x22, x21, [sp, #-48]!
	stp	x20, x19, [sp, #16]
	stp	x29, x30, [sp, #32]
	.cfi_def_cfa_offset 48
	.cfi_offset w30, -8
	.cfi_offset w29, -16
	.cfi_offset w19, -24
	.cfi_offset w20, -32
	.cfi_offset w21, -40
	.cfi_offset w22, -48
	mov	x19, x0
	mov	w0, #0
	cbz	x19, LBB0_5
	adrp	x21, _cache_u32@PAGE
	ldr	x8, [x21, _cache_u32@PAGEOFF]
	adrp	x22, _cache_f32@PAGE
	ldr	x9, [x22, _cache_f32@PAGEOFF]
	cmp	x8, #0
	ccmp	x9, #0, #0, eq
	b.ne	LBB0_5
	mov	w0, #17
	mov	w1, #1
	mov	w2, #1
	blr	x19
	mov	x20, x0
	mov	w0, #17
	mov	w1, #2
	mov	w2, #1
	blr	x19
	cmp	x0, #0
	ccmp	x20, #0, #4, ne
	ccmp	x20, x0, #4, ne
	b.eq	LBB0_4
	str	x20, [x21, _cache_u32@PAGEOFF]
	str	x0, [x22, _cache_f32@PAGEOFF]
	mov	w0, #1
	b	LBB0_5
LBB0_4:
	mov	w0, #0
LBB0_5:
	ldp	x29, x30, [sp, #32]
	ldp	x20, x19, [sp, #16]
	ldp	x22, x21, [sp], #48
	ret
	.cfi_endproc

	.globl	_address_of
	.p2align	2
_address_of:
Lloh0:
	adrp	x8, _cache_u32@PAGE
Lloh1:
	ldr	x8, [x8, _cache_u32@PAGEOFF]
Lloh2:
	adrp	x9, _cache_f32@PAGE
Lloh3:
	ldr	x9, [x9, _cache_f32@PAGEOFF]
	cmp	x0, #2
	csel	x9, x9, xzr, eq
	cmp	x0, #1
	csel	x0, x8, x9, eq
	ret
	.loh AdrpLdr	Lloh2, Lloh3
	.loh AdrpLdr	Lloh0, Lloh1

	.globl	_increment
	.p2align	2
_increment:
Lloh4:
	adrp	x8, _cache_u32@PAGE
Lloh5:
	ldr	x8, [x8, _cache_u32@PAGEOFF]
Lloh6:
	adrp	x9, _cache_f32@PAGE
Lloh7:
	ldr	x9, [x9, _cache_f32@PAGEOFF]
	cmp	x0, #2
	csel	x9, x9, xzr, eq
	cmp	x0, #1
	csel	x8, x8, x9, eq
	cbz	x8, LBB2_2
	mov	w9, #1
	ldadd	x9, x8, [x8]
	add	x0, x8, #1
	ret
LBB2_2:
	mov	x0, #0
	ret
	.loh AdrpLdr	Lloh6, Lloh7
	.loh AdrpLdr	Lloh4, Lloh5

	.globl	_increment_u32
	.p2align	2
_increment_u32:
Lloh8:
	adrp	x8, _cache_u32@PAGE
Lloh9:
	ldr	x8, [x8, _cache_u32@PAGEOFF]
	mov	w9, #1
	ldadd	x9, x8, [x8]
	add	x0, x8, #1
	ret
	.loh AdrpLdr	Lloh8, Lloh9

	.globl	_address_u32
	.p2align	2
_address_u32:
Lloh10:
	adrp	x8, _cache_u32@PAGE
Lloh11:
	ldr	x0, [x8, _cache_u32@PAGEOFF]
	ret
	.loh AdrpLdr	Lloh10, Lloh11

	.globl	_increment_f32
	.p2align	2
_increment_f32:
Lloh12:
	adrp	x8, _cache_f32@PAGE
Lloh13:
	ldr	x8, [x8, _cache_f32@PAGEOFF]
	mov	w9, #1
	ldadd	x9, x8, [x8]
	add	x0, x8, #1
	ret
	.loh AdrpLdr	Lloh12, Lloh13

	.globl	_address_f32
	.p2align	2
_address_f32:
Lloh14:
	adrp	x8, _cache_f32@PAGE
Lloh15:
	ldr	x0, [x8, _cache_f32@PAGEOFF]
	ret
	.loh AdrpLdr	Lloh14, Lloh15

.zerofill __DATA,__bss,_cache_u32,8,3
.zerofill __DATA,__bss,_cache_f32,8,3
.subsections_via_symbols
