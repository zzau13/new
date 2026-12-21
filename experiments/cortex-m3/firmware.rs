#![no_std]
#![no_main]

use core::arch::asm;
use core::panic::PanicInfo;
use core::sync::atomic::{AtomicU32, Ordering::Relaxed};

extern "C" {
    fn left(id: u32) -> *mut u32;
    fn right(id: u32) -> *mut u32;
    fn increment(p: *mut u32) -> u32;
}

fn ordinary<T, const N: u32>() -> &'static AtomicU32 {
    static VALUE: AtomicU32 = AtomicU32::new(0);
    &VALUE
}

#[no_mangle]
pub extern "C" fn run() -> ! {
    let a = ordinary::<u32, 4>();
    let b = ordinary::<f32, 4>();
    let c = ordinary::<u32, 8>();
    assert!(core::ptr::eq(a, b) && core::ptr::eq(a, c));
    assert_eq!(a.fetch_add(1, Relaxed), 0);
    assert_eq!(b.fetch_add(1, Relaxed), 1);
    assert_eq!(c.fetch_add(1, Relaxed), 2);

    for key in 0..3 {
        // Both object files return pointers to live, aligned 32-bit C++ statics.
        // Only C++ accesses their contents. Rust compares opaque addresses.
        unsafe {
            let p = left(key);
            let q = right(key);
            assert!(!p.is_null() && p == q);
            for earlier in 0..key {
                assert!(p != left(earlier));
            }
            assert_eq!(increment(p), 0);
            assert_eq!(increment(q), 1);
        }
    }
    finish(true)
}

#[panic_handler]
fn panic(_: &PanicInfo<'_>) -> ! {
    finish(false)
}

fn finish(ok: bool) -> ! {
    let text: &[u8] = if ok { b"PASS cortex-m3\n\0" } else { b"FAIL cortex-m3\n\0" };
    let status = [0x20026_u32, if ok { 0 } else { 1 }]; // ADP_Stopped_ApplicationExit
    // Arm semihosting SYS_WRITE0 and SYS_EXIT_EXTENDED, only under QEMU.
    // The string is NUL terminated and both argument buffers live across the trap.
    unsafe {
        asm!("bkpt 0xab", inout("r0") 4u32 => _, inout("r1") text.as_ptr() => _);
        asm!("bkpt 0xab", in("r0") 0x20u32, in("r1") status.as_ptr(), options(noreturn));
    }
}
