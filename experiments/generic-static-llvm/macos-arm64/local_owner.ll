; Handwritten LLVM IR model. Names and numeric tags are illustrative.
; All targets use 64-bit counters, even when the specialization key is u32 or f32.
target triple = "arm64-apple-macosx14.0.0"

; One strong definition per key in the final image.
@COUNT_u32 = hidden global i64 0, align 8
@COUNT_f32 = hidden global i64 0, align 8
