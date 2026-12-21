; Handwritten LLVM IR model. Names and numeric tags are illustrative.
; All targets use 64-bit counters, even when the specialization key is u32 or f32.
target triple = "x86_64-pc-windows-msvc"

; The host calls bind_slots once during single-threaded installation.
; The resolver must return aligned, live i64 cells for (declaration, type, ABI).
; No thread may use this module until the host publishes it after success.
@cache_u32 = internal global ptr null, align 8
@cache_f32 = internal global ptr null, align 8

define dllexport i32 @bind_slots(ptr %resolve) {
entry:
  %old_i = load ptr, ptr @cache_u32, align 8
  %old_f = load ptr, ptr @cache_f32, align 8
  %free_i = icmp eq ptr %old_i, null
  %free_f = icmp eq ptr %old_f, null
  %free = and i1 %free_i, %free_f
  %valid = icmp ne ptr %resolve, null
  %ready = and i1 %free, %valid
  br i1 %ready, label %resolve_cells, label %fail

resolve_cells:
  %ci = call ptr %resolve(i64 17, i64 1, i64 1)
  %cf = call ptr %resolve(i64 17, i64 2, i64 1)
  %ok_i = icmp ne ptr %ci, null
  %ok_f = icmp ne ptr %cf, null
  %both = and i1 %ok_i, %ok_f
  %different = icmp ne ptr %ci, %cf
  %ok = and i1 %both, %different
  br i1 %ok, label %install, label %fail

install:
  store ptr %ci, ptr @cache_u32, align 8
  store ptr %cf, ptr @cache_f32, align 8
  ret i32 1

fail:
  ret i32 0
}

; These three functions model the C++ prototype's type-tagged test ABI.
define internal ptr @select_cell(i64 %tag) alwaysinline {
entry:
  %i = load ptr, ptr @cache_u32, align 8
  %f = load ptr, ptr @cache_f32, align 8
  %is_i = icmp eq i64 %tag, 1
  %is_f = icmp eq i64 %tag, 2
  %r = select i1 %is_f, ptr %f, ptr null
  %p = select i1 %is_i, ptr %i, ptr %r
  ret ptr %p
}

define dllexport ptr @address_of(i64 %tag) {
  %p = call ptr @select_cell(i64 %tag)
  ret ptr %p
}

define dllexport i64 @increment(i64 %tag) {
entry:
  %p = call ptr @select_cell(i64 %tag)
  %valid = icmp ne ptr %p, null
  br i1 %valid, label %found, label %missing

found:
  %old = atomicrmw add ptr %p, i64 1 monotonic, align 8
  %new = add i64 %old, 1
  ret i64 %new

missing:
  ret i64 0
}

; Specialized entry points below. Only valid after successful installation.
define dllexport i64 @increment_u32() {
  %p = load ptr, ptr @cache_u32, align 8
  %old = atomicrmw add ptr %p, i64 1 monotonic, align 8
  %new = add i64 %old, 1
  ret i64 %new
}

define dllexport ptr @address_u32() {
  %p = load ptr, ptr @cache_u32, align 8
  ret ptr %p
}

define dllexport i64 @increment_f32() {
  %p = load ptr, ptr @cache_f32, align 8
  %old = atomicrmw add ptr %p, i64 1 monotonic, align 8
  %new = add i64 %old, 1
  ret i64 %new
}

define dllexport ptr @address_f32() {
  %p = load ptr, ptr @cache_f32, align 8
  ret ptr %p
}
