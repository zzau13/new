#![forbid(unsafe_code)]
use std::sync::atomic::{AtomicUsize, Ordering};

#[cfg_attr(never, inline(never))]
#[cfg_attr(hint, inline)]
#[cfg_attr(always, inline(always))]
pub fn next<T, const N: usize>() -> (usize, &'static AtomicUsize) {
    static COUNT: AtomicUsize = AtomicUsize::new(0);
    (COUNT.fetch_add(1, Ordering::Relaxed), &COUNT)
}
