#![forbid(unsafe_code)]
use std::sync::OnceLock;

#[inline]
pub const fn slot<T>() -> &'static OnceLock<u32> {
    static SHARED: OnceLock<u32> = OnceLock::new();
    &SHARED
}

#[inline(never)]
fn local<T>() -> &'static OnceLock<u32> {
    static PRIVATE: OnceLock<u32> = OnceLock::new();
    &PRIVATE
}

pub fn other() -> &'static OnceLock<u32> {
    local::<u32>()
}

// Give rustc enough modules to place callers in separate codegen units.
#[cfg(many_users)]
macro_rules! users {
    ($($name:ident),+) => {
        $(
            pub mod $name {
                #[inline(never)]
                pub fn cell() -> &'static std::sync::OnceLock<u32> {
                    super::slot::<u32>()
                }
            }
        )+
        pub const USERS: &[fn() -> &'static OnceLock<u32>] = &[$($name::cell),+];
    };
}

#[cfg(many_users)]
users!(a, b, c, d, e, f, g, h, i, j, k, l, m, n, o, p);
