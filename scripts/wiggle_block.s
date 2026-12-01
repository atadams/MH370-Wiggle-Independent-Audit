.text
.globl _wiggle_block
.globl _dispatcher_return
_wiggle_block:
 pushq %rbp
 movq %rsp,%rbp
 pushq %rbx
 pushq %r12
 pushq %r13
 pushq %r14
 pushq %r15
 subq $0x428,%rsp
 // ABI: rdi entry; esi prop; xmm0 seed; edx numerator; ecx denominator;
 // xmm1 frequency; xmm2 amp; xmm3 octaves; xmm4 mult; r8 out pointer.
 movl %esi,-0x408(%rbp)
 movsd %xmm0,-0x3d0(%rbp)
 movl %edx,-0x2e0(%rbp)
 movl %ecx,-0x2dc(%rbp)
 movsd %xmm1,-0x3d8(%rbp)
 movsd %xmm2,-0x3e0(%rbp)
 movsd %xmm3,-0x3c0(%rbp)
 movsd %xmm4,-0x3c8(%rbp)
 movq %r8,-0x410(%rbp)
 movq $0,-0x3f0(%rbp)
 movq $0,-0x3e8(%rbp)
 movl $3,-0x3f4(%rbp)
 movq $0,-0x300(%rbp)
 movq $0,-0x2f8(%rbp)
 movq $0,-0x2f0(%rbp)
 jmp *%rdi
_dispatcher_return:
 movq -0x410(%rbp),%rax
 movsd -0x300(%rbp),%xmm0
 movsd %xmm0,(%rax)
 movsd -0x2f8(%rbp),%xmm0
 movsd %xmm0,8(%rax)
 movsd -0x2f0(%rbp),%xmm0
 movsd %xmm0,16(%rax)
 leaq -40(%rbp),%rsp
 popq %r15
 popq %r14
 popq %r13
 popq %r12
 popq %rbx
 popq %rbp
 retq
