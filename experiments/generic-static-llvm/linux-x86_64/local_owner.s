	.att_syntax
	.file	"local_owner.ll"
	.hidden	COUNT_u32
	.type	COUNT_u32,@object
	.bss
	.globl	COUNT_u32
	.p2align	3, 0x0
COUNT_u32:
	.quad	0
	.size	COUNT_u32, 8

	.hidden	COUNT_f32
	.type	COUNT_f32,@object
	.globl	COUNT_f32
	.p2align	3, 0x0
COUNT_f32:
	.quad	0
	.size	COUNT_f32, 8

	.section	".note.GNU-stack","",@progbits
