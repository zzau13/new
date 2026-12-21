	.att_syntax
	.file	"plugin.ll"
	.text
	.globl	bind_slots
	.prefalign	4, .Lfunc_end0, nop
	.type	bind_slots,@function
bind_slots:
	.cfi_startproc
	pushq	%r15
	.cfi_def_cfa_offset 16
	pushq	%r14
	.cfi_def_cfa_offset 24
	pushq	%rbx
	.cfi_def_cfa_offset 32
	.cfi_offset %rbx, -32
	.cfi_offset %r14, -24
	.cfi_offset %r15, -16
	xorl	%ebx, %ebx
	testq	%rdi, %rdi
	je	.LBB0_7
	cmpq	$0, cache_u32(%rip)
	jne	.LBB0_7
	cmpq	$0, cache_f32(%rip)
	jne	.LBB0_7
	movq	%rdi, %r14
	movl	$17, %edi
	movl	$1, %esi
	movl	$1, %edx
	callq	*%r14
	movq	%rax, %r15
	movl	$17, %edi
	movl	$2, %esi
	movl	$1, %edx
	callq	*%r14
	cmpq	%rax, %r15
	je	.LBB0_7
	testq	%r15, %r15
	je	.LBB0_7
	testq	%rax, %rax
	je	.LBB0_7
	movq	%r15, cache_u32(%rip)
	movq	%rax, cache_f32(%rip)
	movl	$1, %ebx
.LBB0_7:
	movl	%ebx, %eax
	popq	%rbx
	.cfi_def_cfa_offset 24
	popq	%r14
	.cfi_def_cfa_offset 16
	popq	%r15
	.cfi_def_cfa_offset 8
	retq
.Lfunc_end0:
	.size	bind_slots, .Lfunc_end0-bind_slots
	.cfi_endproc

	.globl	address_of
	.prefalign	4, .Lfunc_end1, nop
	.type	address_of,@function
address_of:
	cmpq	$2, %rdi
	jne	.LBB1_1
	movq	cache_f32(%rip), %rax
	cmpq	$1, %rdi
	je	.LBB1_4
	jmp	.LBB1_5
.LBB1_1:
	xorl	%eax, %eax
	cmpq	$1, %rdi
	jne	.LBB1_5
.LBB1_4:
	movq	cache_u32(%rip), %rax
.LBB1_5:
	retq
.Lfunc_end1:
	.size	address_of, .Lfunc_end1-address_of

	.globl	increment
	.prefalign	4, .Lfunc_end2, nop
	.type	increment,@function
increment:
	xorl	%eax, %eax
	movl	$0, %ecx
	cmpq	$2, %rdi
	je	.LBB2_1
	cmpq	$1, %rdi
	je	.LBB2_3
.LBB2_4:
	testq	%rcx, %rcx
	je	.LBB2_6
.LBB2_5:
	movl	$1, %eax
	lock		xaddq	%rax, (%rcx)
	incq	%rax
.LBB2_6:
	retq
.LBB2_1:
	movq	cache_f32(%rip), %rcx
	cmpq	$1, %rdi
	jne	.LBB2_4
.LBB2_3:
	movq	cache_u32(%rip), %rcx
	testq	%rcx, %rcx
	jne	.LBB2_5
	jmp	.LBB2_6
.Lfunc_end2:
	.size	increment, .Lfunc_end2-increment

	.globl	increment_u32
	.prefalign	4, .Lfunc_end3, nop
	.type	increment_u32,@function
increment_u32:
	movq	cache_u32(%rip), %rcx
	movl	$1, %eax
	lock		xaddq	%rax, (%rcx)
	incq	%rax
	retq
.Lfunc_end3:
	.size	increment_u32, .Lfunc_end3-increment_u32

	.globl	address_u32
	.prefalign	4, .Lfunc_end4, nop
	.type	address_u32,@function
address_u32:
	movq	cache_u32(%rip), %rax
	retq
.Lfunc_end4:
	.size	address_u32, .Lfunc_end4-address_u32

	.globl	increment_f32
	.prefalign	4, .Lfunc_end5, nop
	.type	increment_f32,@function
increment_f32:
	movq	cache_f32(%rip), %rcx
	movl	$1, %eax
	lock		xaddq	%rax, (%rcx)
	incq	%rax
	retq
.Lfunc_end5:
	.size	increment_f32, .Lfunc_end5-increment_f32

	.globl	address_f32
	.prefalign	4, .Lfunc_end6, nop
	.type	address_f32,@function
address_f32:
	movq	cache_f32(%rip), %rax
	retq
.Lfunc_end6:
	.size	address_f32, .Lfunc_end6-address_f32

	.type	cache_u32,@object
	.local	cache_u32
	.comm	cache_u32,8,8
	.type	cache_f32,@object
	.local	cache_f32
	.comm	cache_f32,8,8
	.section	".note.GNU-stack","",@progbits
