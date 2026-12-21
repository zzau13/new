; ModuleID = 'plugin.ll'
source_filename = "plugin.ll"
target datalayout = "e-m:w-p270:32:32-p271:32:32-p272:64:64-i64:64-i128:128-f80:128-n8:16:32:64-S128"
target triple = "x86_64-pc-windows-msvc"

@cache_u32 = internal unnamed_addr global ptr null, align 8
@cache_f32 = internal unnamed_addr global ptr null, align 8

define dllexport range(i32 0, 2) i32 @bind_slots(ptr nofree readonly captures(address_is_null) %resolve) local_unnamed_addr {
entry:
  %old_i = load ptr, ptr @cache_u32, align 8
  %old_f = load ptr, ptr @cache_f32, align 8
  %free_i = icmp eq ptr %old_i, null
  %free_f = icmp eq ptr %old_f, null
  %free = and i1 %free_i, %free_f
  %valid = icmp ne ptr %resolve, null
  %ready = and i1 %valid, %free
  br i1 %ready, label %resolve_cells, label %common.ret

resolve_cells:                                    ; preds = %entry
  %ci = tail call ptr %resolve(i64 17, i64 1, i64 1)
  %cf = tail call ptr %resolve(i64 17, i64 2, i64 1)
  %ok_i = icmp ne ptr %ci, null
  %ok_f = icmp ne ptr %cf, null
  %both = and i1 %ok_i, %ok_f
  %different = icmp ne ptr %ci, %cf
  %ok = and i1 %different, %both
  br i1 %ok, label %install, label %common.ret

common.ret:                                       ; preds = %entry, %resolve_cells, %install
  %common.ret.op = phi i32 [ 1, %install ], [ 0, %resolve_cells ], [ 0, %entry ]
  ret i32 %common.ret.op

install:                                          ; preds = %resolve_cells
  store ptr %ci, ptr @cache_u32, align 8
  store ptr %cf, ptr @cache_f32, align 8
  br label %common.ret
}

; Function Attrs: mustprogress nofree norecurse nosync nounwind willreturn memory(read, argmem: none, inaccessiblemem: none, target_mem: none)
define dllexport ptr @address_of(i64 %tag) local_unnamed_addr #0 {
  %i.i = load ptr, ptr @cache_u32, align 8
  %f.i = load ptr, ptr @cache_f32, align 8
  %is_i.i = icmp eq i64 %tag, 1
  %is_f.i = icmp eq i64 %tag, 2
  %r.i = select i1 %is_f.i, ptr %f.i, ptr null
  %p.i = select i1 %is_i.i, ptr %i.i, ptr %r.i
  ret ptr %p.i
}

; Function Attrs: mustprogress norecurse nounwind willreturn memory(readwrite, inaccessiblemem: none, target_mem: none)
define dllexport i64 @increment(i64 %tag) local_unnamed_addr #1 {
entry:
  %i.i = load ptr, ptr @cache_u32, align 8
  %f.i = load ptr, ptr @cache_f32, align 8
  %is_i.i = icmp eq i64 %tag, 1
  %is_f.i = icmp eq i64 %tag, 2
  %r.i = select i1 %is_f.i, ptr %f.i, ptr null
  %p.i = select i1 %is_i.i, ptr %i.i, ptr %r.i
  %valid.not = icmp eq ptr %p.i, null
  br i1 %valid.not, label %common.ret, label %found

common.ret:                                       ; preds = %entry, %found
  %common.ret.op = phi i64 [ %new, %found ], [ 0, %entry ]
  ret i64 %common.ret.op

found:                                            ; preds = %entry
  %old = atomicrmw add ptr %p.i, i64 1 monotonic, align 8
  %new = add i64 %old, 1
  br label %common.ret
}

; Function Attrs: mustprogress norecurse nounwind willreturn memory(readwrite, inaccessiblemem: none, target_mem: none)
define dllexport i64 @increment_u32() local_unnamed_addr #1 {
  %p = load ptr, ptr @cache_u32, align 8
  %old = atomicrmw add ptr %p, i64 1 monotonic, align 8
  %new = add i64 %old, 1
  ret i64 %new
}

; Function Attrs: mustprogress nofree norecurse nosync nounwind willreturn memory(read, argmem: none, inaccessiblemem: none, target_mem: none)
define dllexport ptr @address_u32() local_unnamed_addr #0 {
  %p = load ptr, ptr @cache_u32, align 8
  ret ptr %p
}

; Function Attrs: mustprogress norecurse nounwind willreturn memory(readwrite, inaccessiblemem: none, target_mem: none)
define dllexport i64 @increment_f32() local_unnamed_addr #1 {
  %p = load ptr, ptr @cache_f32, align 8
  %old = atomicrmw add ptr %p, i64 1 monotonic, align 8
  %new = add i64 %old, 1
  ret i64 %new
}

; Function Attrs: mustprogress nofree norecurse nosync nounwind willreturn memory(read, argmem: none, inaccessiblemem: none, target_mem: none)
define dllexport ptr @address_f32() local_unnamed_addr #0 {
  %p = load ptr, ptr @cache_f32, align 8
  ret ptr %p
}

attributes #0 = { mustprogress nofree norecurse nosync nounwind willreturn memory(read, argmem: none, inaccessiblemem: none, target_mem: none) }
attributes #1 = { mustprogress norecurse nounwind willreturn memory(readwrite, inaccessiblemem: none, target_mem: none) }
