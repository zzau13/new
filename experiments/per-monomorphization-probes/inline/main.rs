#![forbid(unsafe_code)]

fn main() {
    let (first, a) = std::hint::black_box(left::call());
    let (second, b) = std::hint::black_box(right::call());
    assert_eq!((first, second), (0, 1));
    let same_address = std::ptr::eq(a, b);
    assert!(same_address);
    println!("values={first},{second} same_address={same_address}");
}
