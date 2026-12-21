#![forbid(unsafe_code)]
use std::ptr;
use std::sync::Barrier;
use std::sync::atomic::{AtomicUsize, Ordering};
use storage::{borrowed_width, callback, constant, count, other, slot};

type A = for<'a> fn(&'a u8, &'a u8) -> &'a u8;
type Renamed = for<'x> fn(&'x u8, &'x u8) -> &'x u8;
type B = for<'a, 'b> fn(&'a u8, &'b u8) -> &'a u8;
fn second<'a>(_: &'a u8, y: &'a u8) -> &'a u8 { y }

trait Project { type Value; }
struct U;
impl Project for U { type Value = u32; }
type Alias = u32;

fn main() {
    let calls = AtomicUsize::new(0);
    let barrier = Barrier::new(2);
    std::thread::scope(|scope| {
        let start = &barrier;
        let n = &calls;
        for cell in [left::cell as fn() -> &'static std::sync::OnceLock<u32>, right::cell] {
            scope.spawn(move || {
                start.wait();
                assert_eq!(*cell().get_or_init(|| {
                    n.fetch_add(1, Ordering::SeqCst);
                    42
                }), 42);
            });
        }
    });
    assert_eq!(calls.load(Ordering::SeqCst), 1);
    assert!(ptr::eq(left::cell(), right::cell()));
    assert!(ptr::eq(left::cell(), slot::<Alias>()));
    assert!(ptr::eq(slot::<u32>(), slot::<<U as Project>::Value>()));
    assert_eq!(slot::<u32>().get(), Some(&42));
    assert!(slot::<f32>().get().is_none());

    assert!(slot::<A>().set(second).is_ok());
    assert!(ptr::eq(slot::<A>(), slot::<Renamed>()));
    assert!(slot::<B>().get().is_none());
    assert!(callback::<u8>().get().is_none());
    assert!(!ptr::eq(count::<u32>(), count::<f32>()));
    assert!(!ptr::eq(count::<u32>(), other::<u32>()));
    assert!(ptr::eq(constant::<4>(), constant::<{ 2 + 2 }>()));
    assert!(!ptr::eq(constant::<4>(), constant::<5>()));
    assert_eq!(*constant::<4>(), 4);
    let s = String::from("a");
    assert_eq!(borrowed_width(&s), (std::mem::size_of::<&str>(), 5));
}
