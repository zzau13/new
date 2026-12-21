; Handwritten LLVM IR model. Names and numeric tags are illustrative.
; All targets use 64-bit counters, even when the specialization key is u32 or f32.
target triple = "x86_64-pc-windows-msvc"

; One strong definition per key in the final image.
@COUNT_u32 = dso_local global i64 0, align 8
@COUNT_f32 = dso_local global i64 0, align 8
