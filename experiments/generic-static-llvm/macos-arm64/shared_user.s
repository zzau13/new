	.section	__TEXT,__text,regular,pure_instructions
	.build_version macos, 14, 0
	.globl	_increment_u32
	.p2align	2
_increment_u32:
Lloh0:
	adrp	x8, _COUNT_u32@GOTPAGE
Lloh1:
	ldr	x8, [x8, _COUNT_u32@GOTPAGEOFF]
	mov	w9, #1
	ldadd	x9, x8, [x8]
	add	x0, x8, #1
	ret
	.loh AdrpLdrGot	Lloh0, Lloh1

	.globl	_address_u32
	.p2align	2
_address_u32:
Lloh2:
	adrp	x0, _COUNT_u32@GOTPAGE
Lloh3:
	ldr	x0, [x0, _COUNT_u32@GOTPAGEOFF]
	ret
	.loh AdrpLdrGot	Lloh2, Lloh3

	.globl	_increment_f32
	.p2align	2
_increment_f32:
Lloh4:
	adrp	x8, _COUNT_f32@GOTPAGE
Lloh5:
	ldr	x8, [x8, _COUNT_f32@GOTPAGEOFF]
	mov	w9, #1
	ldadd	x9, x8, [x8]
	add	x0, x8, #1
	ret
	.loh AdrpLdrGot	Lloh4, Lloh5

	.globl	_address_f32
	.p2align	2
_address_f32:
Lloh6:
	adrp	x0, _COUNT_f32@GOTPAGE
Lloh7:
	ldr	x0, [x0, _COUNT_f32@GOTPAGEOFF]
	ret
	.loh AdrpLdrGot	Lloh6, Lloh7

.subsections_via_symbols
