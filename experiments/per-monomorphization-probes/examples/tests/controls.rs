// Controls for the Pre-RFC examples using ordinary local statics.
#![forbid(unsafe_code)]

mod ordinary {
    use std::sync::atomic::{AtomicUsize, Ordering};

    #[expect(
        clippy::extra_unused_type_parameters,
        reason = "Vary the type without changing the body"
    )]
    pub fn next<T, const N: usize>() -> usize {
        static COUNT: AtomicUsize = AtomicUsize::new(0);

        COUNT.fetch_add(1, Ordering::Relaxed)
    }

    #[test]
    fn ordinary_counter() {
        type Word = u32;
        let values = [
            next::<u32, 4>(),
            next::<Word, { 2 + 2 }>(),
            next::<f32, 4>(),
            next::<u32, 8>(),
        ];
        assert_eq!(values, [0, 1, 2, 3]);
    }
}

mod regex_control {
    use regex::Regex;
    use std::sync::OnceLock;

    trait Pattern {
        const SOURCE: &'static str;
    }

    fn matches<P: Pattern>(input: &str) -> bool {
        static COMPILED: OnceLock<Regex> = OnceLock::new();

        let re = COMPILED.get_or_init(|| Regex::new(P::SOURCE).expect("invalid pattern"));
        re.is_match(input)
    }

    struct Digits;
    struct Letters;

    impl Pattern for Digits {
        const SOURCE: &'static str = "^[0-9]+$";
    }

    impl Pattern for Letters {
        const SOURCE: &'static str = "^[a-z]+$";
    }

    #[test]
    fn first_pattern_wins() {
        assert!(matches::<Digits>("123"));
        assert!(!matches::<Letters>("abc"));
    }
}

mod const_control {
    use std::sync::atomic::AtomicUsize;

    #[expect(
        clippy::extra_unused_type_parameters,
        reason = "Test the same declaration across type arguments"
    )]
    const fn counter<T>() -> &'static AtomicUsize {
        static C: AtomicUsize = AtomicUsize::new(0);
        &C
    }

    static REF: &AtomicUsize = counter::<u32>();

    #[test]
    fn same_address() {
        assert!(std::ptr::eq(REF, counter::<u32>()));
        assert!(std::ptr::eq(REF, counter::<f32>()));
    }
}

mod bound_lifetimes {
    type A = for<'a> fn(&'a u8, &'a u8) -> &'a u8;
    type B = for<'a, 'b> fn(&'a u8, &'b u8) -> &'a u8;

    fn is_static<T: 'static>() {}

    #[test]
    fn both_are_static() {
        is_static::<A>();
        is_static::<B>();
    }
}

mod generic_initializer {
    use std::sync::OnceLock;

    // Ordinary Rust can compute the initial value generically for a concrete static.
    const fn empty<T, const N: usize>() -> [OnceLock<T>; N] {
        [const { OnceLock::new() }; N]
    }

    #[test]
    fn independent_slots() {
        static SLOTS: [OnceLock<u32>; 2] = empty();
        SLOTS[0].set(7).unwrap();
        assert_eq!(SLOTS[0].get(), Some(&7));
        assert!(SLOTS[1].get().is_none());
    }
}

mod explicit_parameters {
    use std::sync::atomic::{AtomicUsize, Ordering};

    static U32_REF_4: AtomicUsize = AtomicUsize::new(0);
    static F32_REF_4: AtomicUsize = AtomicUsize::new(0);

    fn next_body(count: &AtomicUsize) -> usize {
        count.fetch_add(1, Ordering::Relaxed)
    }

    #[test]
    fn shared_body() {
        assert_eq!(next_body(&U32_REF_4), 0);
        assert_eq!(next_body(&F32_REF_4), 0);
        assert_eq!(next_body(&U32_REF_4), 1);
    }
}
