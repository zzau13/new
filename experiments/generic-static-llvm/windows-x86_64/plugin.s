	.def	@feat.00;
	.scl	3;
	.type	0;
	.endef
	.globl	@feat.00
@feat.00 = 0
	.att_syntax
	.file	"plugin.ll"
	.def	bind_slots;
	.scl	2;
	.type	32;
	.endef
	.text
	.globl	bind_slots
	.p2align	4
bind_slots:
.seh_proc bind_slots
	pushq	%rsi
	.seh_pushreg %rsi
	pushq	%rdi
	.seh_pushreg %rdi
	pushq	%rbx
	.seh_pushreg %rbx
	subq	$32, %rsp
	.seh_stackalloc 32
	.seh_endprologue
	xorl	%esi, %esi
	testq	%rcx, %rcx
	je	.LBB0_7
	cmpq	$0, cache_u32(%rip)
	jne	.LBB0_7
	cmpq	$0, cache_f32(%rip)
	jne	.LBB0_7
	movq	%rcx, %rdi
	movl	$17, %ecx
	movl	$1, %edx
	movl	$1, %r8d
	callq	*%rdi
	movq	%rax, %rbx
	movl	$17, %ecx
	movl	$2, %edx
	movl	$1, %r8d
	callq	*%rdi
	cmpq	%rax, %rbx
	je	.LBB0_7
	testq	%rbx, %rbx
	je	.LBB0_7
	testq	%rax, %rax
	je	.LBB0_7
	movq	%rbx, cache_u32(%rip)
	movq	%rax, cache_f32(%rip)
	movl	$1, %esi
.LBB0_7:
	movl	%esi, %eax
	.seh_startepilogue
	addq	$32, %rsp
	popq	%rbx
	popq	%rdi
	popq	%rsi
	.seh_endepilogue
	retq
	.seh_endproc

	.def	address_of;
	.scl	2;
	.type	32;
	.endef
	.globl	address_of
	.p2align	4
address_of:
	cmpq	$2, %rcx
	jne	.LBB1_1
	movq	cache_f32(%rip), %rax
	cmpq	$1, %rcx
	je	.LBB1_4
	jmp	.LBB1_5
.LBB1_1:
	xorl	%eax, %eax
	cmpq	$1, %rcx
	jne	.LBB1_5
.LBB1_4:
	movq	cache_u32(%rip), %rax
.LBB1_5:
	retq

	.def	increment;
	.scl	2;
	.type	32;
	.endef
	.globl	increment
	.p2align	4
increment:
	xorl	%eax, %eax
	movl	$0, %edx
	cmpq	$2, %rcx
	je	.LBB2_1
	cmpq	$1, %rcx
	je	.LBB2_3
.LBB2_4:
	testq	%rdx, %rdx
	je	.LBB2_6
.LBB2_5:
	movl	$1, %eax
	lock		xaddq	%rax, (%rdx)
	incq	%rax
.LBB2_6:
	retq
.LBB2_1:
	movq	cache_f32(%rip), %rdx
	cmpq	$1, %rcx
	jne	.LBB2_4
.LBB2_3:
	movq	cache_u32(%rip), %rdx
	testq	%rdx, %rdx
	jne	.LBB2_5
	jmp	.LBB2_6

	.def	increment_u32;
	.scl	2;
	.type	32;
	.endef
	.globl	increment_u32
	.p2align	4
increment_u32:
	movq	cache_u32(%rip), %rcx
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
	movq	cache_u32(%rip), %rax
	retq

	.def	increment_f32;
	.scl	2;
	.type	32;
	.endef
	.globl	increment_f32
	.p2align	4
increment_f32:
	movq	cache_f32(%rip), %rcx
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
	movq	cache_f32(%rip), %rax
	retq

	.lcomm	cache_u32,8,8
	.lcomm	cache_f32,8,8
	.section	.drectve,"yni"
	.ascii	" /EXPORT:bind_slots"
	.ascii	" /EXPORT:address_of"
	.ascii	" /EXPORT:increment"
	.ascii	" /EXPORT:increment_u32"
	.ascii	" /EXPORT:address_u32"
	.ascii	" /EXPORT:increment_f32"
	.ascii	" /EXPORT:address_f32"
