	.def	@feat.00;
	.scl	3;
	.type	0;
	.endef
	.globl	@feat.00
@feat.00 = 0
	.att_syntax
	.file	"shared_user.ll"
	.def	increment_u32;
	.scl	2;
	.type	32;
	.endef
	.text
	.globl	increment_u32
	.p2align	4
increment_u32:
	movq	__imp_COUNT_u32(%rip), %rcx
	movl	$1, %eax
	lock		xaddq	%rax, (%rcx)
	incq	%rax
	retq

	.def	address_u32;
	.scl	2;
	.type	32;
	.endef
	.globl	address_u32
	.p2align	4
address_u32:
	movq	__imp_COUNT_u32(%rip), %rax
	retq

	.def	increment_f32;
	.scl	2;
	.type	32;
	.endef
	.globl	increment_f32
	.p2align	4
increment_f32:
	movq	__imp_COUNT_f32(%rip), %rcx
	movl	$1, %eax
	lock		xaddq	%rax, (%rcx)
	incq	%rax
	retq

	.def	address_f32;
	.scl	2;
	.type	32;
	.endef
	.globl	address_f32
	.p2align	4
address_f32:
	movq	__imp_COUNT_f32(%rip), %rax
	retq

	.section	.drectve,"yni"
	.ascii	" /EXPORT:increment_u32"
	.ascii	" /EXPORT:address_u32"
	.ascii	" /EXPORT:increment_f32"
	.ascii	" /EXPORT:address_f32"
