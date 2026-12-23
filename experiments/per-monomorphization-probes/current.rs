// Independent of the proposed feature. The fail_* flags each enable one negative case.
#![forbid(unsafe_code)]
use std::any::TypeId;
use std::sync::OnceLock;

type A = for<'a> fn(&'a u8, &'a u8) -> &'a u8;
type Renamed = for<'x> fn(&'x u8, &'x u8) -> &'x u8;
type B = for<'a, 'b> fn(&'a u8, &'b u8) -> &'a u8;

fn second<'a>(_: &'a u8, y: &'a u8) -> &'a u8 {
    y
}
fn restrict(f: B) -> A {
    f
}
fn storage<S: Sync + 'static>() {}
fn ordinary<T>() -> &'static OnceLock<u32> {
    static CELL: OnceLock<u32> = OnceLock::new();
    &CELL
}

fn select_by_borrow<'a>(_: &'a u8) -> &'static OnceLock<u32> {
    ordinary::<&'a u8>()
}

fn main() {
    storage::<OnceLock<A>>();
    storage::<OnceLock<B>>();
    storage::<OnceLock<fn(&u8)>>();
    storage::<OnceLock<Vec<&'static str>>>();
    assert_eq!(TypeId::of::<A>(), TypeId::of::<Renamed>());
    assert_ne!(TypeId::of::<A>(), TypeId::of::<B>());
    assert_ne!(TypeId::of::<fn(&u8)>(), TypeId::of::<fn(&'static u8)>());
    let f: A = second;
    assert_eq!(*f(&1, &2), 2);
    let g: B = |first, _| first;
    assert_eq!(*restrict(g)(&1, &2), 1);
    assert!(std::ptr::eq(ordinary::<u32>(), ordinary::<f32>()));
    let local = 1u8;
    assert!(std::ptr::eq(
        select_by_borrow(&local),
        ordinary::<&'static u8>()
    ));
}

#[cfg(fail_reverse)]
fn reverse(f: A) -> B {
    f
}

#[cfg(fail_invariant)]
fn change_cell(cell: &OnceLock<B>) -> &OnceLock<A> {
    cell
}

#[cfg(fail_capture)]
fn ordinary_capture<T: Send + Sync + 'static>() {
    static CELL: OnceLock<T> = OnceLock::new();
}

#[cfg(fail_argument)]
fn short<'a>() {
    storage::<OnceLock<&'a str>>();
}

#[cfg(fail_sync)]
fn cell() {
    storage::<std::cell::Cell<u8>>();
}

#[cfg(fail_array)]
fn array<const N: usize>() {
    static TABLE: OnceLock<[u8; N]> = OnceLock::new();
}

#[cfg(fail_initializer)]
fn length<const N: usize>() {
    static LEN: usize = N;
}

#[cfg(fail_send)]
fn needs_send<T: Sync + 'static>() {
    storage::<OnceLock<T>>();
}
