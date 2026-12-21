// This source is compiled twice under distinct crate names.
#![forbid(unsafe_code)]
use std::sync::OnceLock;

#[inline(never)]
pub fn cell() -> &'static OnceLock<u32> { storage::slot::<u32>() }
