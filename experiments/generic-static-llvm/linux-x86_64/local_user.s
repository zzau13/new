	.att_syntax
	.file	"local_user.ll"
	.text
	.globl	increment_u32
	.prefalign	4, .Lfunc_end0, nop
	.type	increment_u32,@function
increment_u32:
	movl	$1, %eax
	lock		xaddq	%rax, COUNT_u32(%rip)
	incq	%rax
	retq
.Lfunc_end0:
	.size	increment_u32, .Lfunc_end0-increment_u32

	.globl	address_u32
	.prefalign	4, .Lfunc_end1, nop
	.type	address_u32,@function
address_u32:
	leaq	COUNT_u32(%rip), %rax
	retq
.Lfunc_end1:
	.size	address_u32, .Lfunc_end1-address_u32

	.globl	increment_f32
	.prefalign	4, .Lfunc_end2, nop
	.type	increment_f32,@function
increment_f32:
	movl	$1, %eax
	lock		xaddq	%rax, COUNT_f32(%rip)
	incq	%rax
	retq
.Lfunc_end2:
	.size	increment_f32, .Lfunc_end2-increment_f32

	.globl	address_f32
	.prefalign	4, .Lfunc_end3, nop
	.type	address_f32,@function
address_f32:
	leaq	COUNT_f32(%rip), %rax
	retq
.Lfunc_end3:
	.size	address_f32, .Lfunc_end3-address_f32

	.hidden	COUNT_u32
	.hidden	COUNT_f32
	.section	".note.GNU-stack","",@progbits
