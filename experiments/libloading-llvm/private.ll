; Control: each linked image owns three zero-initialized counters.
; The host uses indices 0, 1, 2 for <u32, 4>, <f32, 4>, <u32, 8>.
@cells = internal global [3 x i64] zeroinitializer, align 8

define ptr @address(i64 %index) {
  %cell = getelementptr inbounds [3 x i64], ptr @cells, i64 0, i64 %index
  ret ptr %cell
}

define i64 @next(i64 %index) {
  %cell = getelementptr inbounds [3 x i64], ptr @cells, i64 0, i64 %index
  %old = atomicrmw add ptr %cell, i64 1 monotonic, align 8
  ret i64 %old
}
