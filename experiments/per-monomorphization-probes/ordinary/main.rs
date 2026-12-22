#![forbid(unsafe_code)]
use std::hint::black_box;
use std::ptr;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::{Barrier, OnceLock};

static REF: &OnceLock<u32> = storage::slot::<u32>();

fn main() {
    let a = black_box(left::cell());
    let b = black_box(right::cell());
    assert!(ptr::eq(a, b));
    assert!(ptr::eq(a, black_box(REF)));
    assert!(ptr::eq(a, black_box(storage::slot::<f32>())));
    #[cfg(many_users)]
    for user in storage::USERS {
        assert!(ptr::eq(a, black_box(user)()));
    }
    let other = black_box(storage::other());
    assert!(!ptr::eq(a, other));

    let start = Barrier::new(2);
    let calls = AtomicUsize::new(0);
    std::thread::scope(|scope| {
        for cell in [a, b] {
            let (start, calls) = (&start, &calls);
            scope.spawn(move || {
                start.wait();
                let value = cell.get_or_init(|| {
                    calls.fetch_add(1, Ordering::Relaxed);
                    42
                });
                assert_eq!(*value, 42);
            });
        }
    });
    let count = calls.load(Ordering::Relaxed);
    assert_eq!(count, 1);
    assert_eq!(REF.get(), Some(&42));
    assert!(other.get().is_none());
    println!("shared_addresses=1 init_calls={count} other_empty=true");
}
