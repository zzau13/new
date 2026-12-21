; ModuleID = 'local_owner.ll'
source_filename = "local_owner.ll"
target datalayout = "e-m:o-p270:32:32-p271:32:32-p272:64:64-i64:64-i128:128-n32:64-S128-Fn32"
target triple = "arm64-apple-macosx14.0.0"

@COUNT_u32 = hidden local_unnamed_addr global i64 0, align 8
@COUNT_f32 = hidden local_unnamed_addr global i64 0, align 8
