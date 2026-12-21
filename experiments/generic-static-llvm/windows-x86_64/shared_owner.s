	.def	@feat.00;
	.scl	3;
	.type	0;
	.endef
	.globl	@feat.00
@feat.00 = 0
	.att_syntax
	.file	"shared_owner.ll"
	.bss
	.globl	COUNT_u32
	.p2align	3, 0x0
COUNT_u32:
	.quad	0

	.globl	COUNT_f32
	.p2align	3, 0x0
COUNT_f32:
	.quad	0

	.section	.drectve,"yni"
	.ascii	" /EXPORT:COUNT_u32,DATA"
	.ascii	" /EXPORT:COUNT_f32,DATA"
