; Same indices and C entry points as private.ll, with host-owned storage.
; Installation is single-threaded and non-reentrant. Only cache cell pointers.
@slots = internal global [3 x ptr] zeroinitializer, align 8

define i32 @bind_slots(ptr %resolve) {
entry:
  %first = load ptr, ptr @slots, align 8
  %empty = icmp eq ptr %first, null
  %valid = icmp ne ptr %resolve, null
  %ready = and i1 %empty, %valid
  br i1 %ready, label %lookup, label %reject

lookup:
  ; resolve(declaration, type tag, const argument, ABI version)
  %a = call ptr %resolve(i64 17, i64 1, i64 4, i64 1)
  %b = call ptr %resolve(i64 17, i64 2, i64 4, i64 1)
  %c = call ptr %resolve(i64 17, i64 1, i64 8, i64 1)
  %has_a = icmp ne ptr %a, null
  %has_b = icmp ne ptr %b, null
  %has_c = icmp ne ptr %c, null
  %has_ab = and i1 %has_a, %has_b
  %complete = and i1 %has_ab, %has_c
  %ab = icmp ne ptr %a, %b
  %ac = icmp ne ptr %a, %c
  %bc = icmp ne ptr %b, %c
  %unique_a = and i1 %ab, %ac
  %distinct = and i1 %unique_a, %bc
  %ok = and i1 %complete, %distinct
  br i1 %ok, label %install, label %reject

install:
  store ptr %a, ptr @slots, align 8
  store ptr %b, ptr getelementptr ([3 x ptr], ptr @slots, i64 0, i64 1), align 8
  store ptr %c, ptr getelementptr ([3 x ptr], ptr @slots, i64 0, i64 2), align 8
  ret i32 1

reject:
  ret i32 0
}

define internal ptr @cached(i64 %index) alwaysinline {
  %slot = getelementptr inbounds [3 x ptr], ptr @slots, i64 0, i64 %index
  %cell = load ptr, ptr %slot, align 8
  ret ptr %cell
}

; Returns null before installation, including after a rejected attempt.
define ptr @address(i64 %index) {
  %cell = call ptr @cached(i64 %index)
  ret ptr %cell
}

; The host calls next only after successful installation.
define i64 @next(i64 %index) {
  %cell = call ptr @cached(i64 %index)
  %old = atomicrmw add ptr %cell, i64 1 monotonic, align 8
  ret i64 %old
}
