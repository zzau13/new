; Handwritten LLVM IR model. Names and numeric tags are illustrative.
; All targets use 64-bit counters, even when the specialization key is u32 or f32.
target triple = "x86_64-pc-windows-msvc"

; Exactly one shared library exports these definitions.
@COUNT_u32 = dllexport global i64 0, align 8
@COUNT_f32 = dllexport global i64 0, align 8
