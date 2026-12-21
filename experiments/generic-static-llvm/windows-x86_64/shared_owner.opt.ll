; ModuleID = 'shared_owner.ll'
source_filename = "shared_owner.ll"
target datalayout = "e-m:w-p270:32:32-p271:32:32-p272:64:64-i64:64-i128:128-f80:128-n8:16:32:64-S128"
target triple = "x86_64-pc-windows-msvc"

@COUNT_u32 = dllexport local_unnamed_addr global i64 0, align 8
@COUNT_f32 = dllexport local_unnamed_addr global i64 0, align 8
