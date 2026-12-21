; ModuleID = 'shared_user.ll'
source_filename = "shared_user.ll"
target datalayout = "e-m:w-p270:32:32-p271:32:32-p272:64:64-i64:64-i128:128-f80:128-n8:16:32:64-S128"
target triple = "x86_64-pc-windows-msvc"

@COUNT_u32 = external dllimport global i64, align 8
@COUNT_f32 = external dllimport global i64, align 8

; Function Attrs: mustprogress norecurse nounwind willreturn memory(readwrite, argmem: none, inaccessiblemem: none, target_mem: none)
define dllexport i64 @increment_u32() local_unnamed_addr #0 {
  %old = atomicrmw add ptr @COUNT_u32, i64 1 monotonic, align 8
  %new = add i64 %old, 1
  ret i64 %new
}

; Function Attrs: mustprogress nofree norecurse nosync nounwind willreturn memory(none)
define dllexport noundef nonnull ptr @address_u32() local_unnamed_addr #1 {
  ret ptr @COUNT_u32
}

; Function Attrs: mustprogress norecurse nounwind willreturn memory(readwrite, argmem: none, inaccessiblemem: none, target_mem: none)
define dllexport i64 @increment_f32() local_unnamed_addr #0 {
  %old = atomicrmw add ptr @COUNT_f32, i64 1 monotonic, align 8
  %new = add i64 %old, 1
  ret i64 %new
}

; Function Attrs: mustprogress nofree norecurse nosync nounwind willreturn memory(none)
define dllexport noundef nonnull ptr @address_f32() local_unnamed_addr #1 {
  ret ptr @COUNT_f32
}

attributes #0 = { mustprogress norecurse nounwind willreturn memory(readwrite, argmem: none, inaccessiblemem: none, target_mem: none) }
attributes #1 = { mustprogress nofree norecurse nosync nounwind willreturn memory(none) }
