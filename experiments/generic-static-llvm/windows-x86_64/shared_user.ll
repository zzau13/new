; Handwritten LLVM IR model. Names and numeric tags are illustrative.
; All targets use 64-bit counters, even when the specialization key is u32 or f32.
target triple = "x86_64-pc-windows-msvc"

; A different image imports the cells from the shared owner.
@COUNT_u32 = external dllimport global i64, align 8
@COUNT_f32 = external dllimport global i64, align 8

define dllexport i64 @increment_u32() {
  %old = atomicrmw add ptr @COUNT_u32, i64 1 monotonic, align 8
  %new = add i64 %old, 1
  ret i64 %new
}

define dllexport ptr @address_u32() {
  ret ptr @COUNT_u32
}

define dllexport i64 @increment_f32() {
  %old = atomicrmw add ptr @COUNT_f32, i64 1 monotonic, align 8
  %new = add i64 %old, 1
  ret i64 %new
}

define dllexport ptr @address_f32() {
  ret ptr @COUNT_f32
}
