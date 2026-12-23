#![forbid(unsafe_code)]

#[inline(never)]
pub fn call() -> (usize, &'static std::sync::atomic::AtomicUsize) {
    storage::next::<u32, 4>()
}
