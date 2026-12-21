// These tests assume an experimental compiler with the proposed syntax enabled.
#![forbid(unsafe_code)]
use std::sync::OnceLock;
use std::sync::atomic::AtomicUsize;

#[inline]
pub fn slot<T: 'static + Send + Sync>() -> &'static OnceLock<T> {
    #[per_monomorphization]
    static CELL: OnceLock<T> = OnceLock::new();
    &CELL
}

pub fn count<T>() -> &'static AtomicUsize {
    #[per_monomorphization]
    static COUNT: AtomicUsize = AtomicUsize::new(0);
    &COUNT
}

pub fn other<T>() -> &'static AtomicUsize {
    #[per_monomorphization]
    static COUNT: AtomicUsize = AtomicUsize::new(0);
    &COUNT
}

pub fn constant<const N: usize>() -> &'static usize {
    #[per_monomorphization]
    static WIDTH: usize = N;
    &WIDTH
}

pub fn sizes<T, const N: usize>() -> (usize, usize) {
    #[per_monomorphization]
    static WIDTH: usize = std::mem::size_of::<T>();
    #[per_monomorphization]
    static BYTES: [u8; N] = [0; N];
    (WIDTH, BYTES.len())
}

pub fn borrowed_width<'a>(_: &'a str) -> (usize, usize) {
    sizes::<&'a str, 5>()
}

pub fn callback<T: 'static>() -> &'static OnceLock<fn(&T)> {
    #[per_monomorphization]
    static CELL: OnceLock<fn(&T)> = OnceLock::new();
    &CELL
}

#[cfg(fail_lifetime)]
fn lifetime<'a, T>() {
    #[per_monomorphization]
    static BAD: OnceLock<&'a str> = OnceLock::new();
}

#[cfg(fail_outlives)]
fn outlives<T: Send + Sync>() {
    #[per_monomorphization]
    static BAD: OnceLock<T> = OnceLock::new();
}

#[cfg(fail_runtime)]
fn runtime<T>(x: usize) {
    #[per_monomorphization]
    static BAD: usize = x;
}

#[cfg(fail_nonconst)]
fn nonconst<T>() {
    fn make() -> u32 { 3 }
    #[per_monomorphization]
    static BAD: u32 = make();
}

#[cfg(fail_unsync)]
fn unsync<T>() {
    #[per_monomorphization]
    static BAD: std::cell::Cell<u8> = std::cell::Cell::new(0);
}
