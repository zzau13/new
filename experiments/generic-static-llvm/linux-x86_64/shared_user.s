	.att_syntax
	.file	"shared_user.ll"
	.text
	.globl	increment_u32
	.prefalign	4, .Lfunc_end0, nop
	.type	increment_u32,@function
increment_u32:
	movq	COUNT_u32@GOTPCREL(%rip), %rcx
	movl	$1, %eax
	lock		xaddq	%rax, (%rcx)
	incq	%rax
	retq
.Lfunc_end0:
	.size	increment_u32, .Lfunc_end0-increment_u32

	.globl	address_u32
	.prefalign	4, .Lfunc_end1, nop
	.type	address_u32,@function
address_u32:
	movq	COUNT_u32@GOTPCREL(%rip), %rax
	retq
.Lfunc_end1:
	.size	address_u32, .Lfunc_end1-address_u32

	.globl	increment_f32
	.prefalign	4, .Lfunc_end2, nop
	.type	increment_f32,@function
increment_f32:
	movq	COUNT_f32@GOTPCREL(%rip), %rcx
	movl	$1, %eax
	lock		xaddq	%rax, (%rcx)
	incq	%rax
	retq
.Lfunc_end2:
	.size	increment_f32, .Lfunc_end2-increment_f32

	.globl	address_f32
	.prefalign	4, .Lfunc_end3, nop
	.type	address_f32,@function
address_f32:
	movq	COUNT_f32@GOTPCREL(%rip), %rax
	retq
.Lfunc_end3:
	.size	address_f32, .Lfunc_end3-address_f32

	.section	".note.GNU-stack","",@progbits
