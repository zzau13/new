use libloading::{Library, Symbol};
use std::env::consts::DLL_SUFFIX;
use std::path::Path;
use std::ptr;
use std::sync::atomic::{AtomicU64, Ordering::Relaxed};

type Result<T> = std::result::Result<T, libloading::Error>;
type Resolve = extern "C" fn(u64, u64, u64, u64) -> *mut u64;
type Bind = unsafe extern "C" fn(Resolve) -> i32;
type Address = unsafe extern "C" fn(u64) -> *mut u64;
type Next = unsafe extern "C" fn(u64) -> u64;

type Registry = [AtomicU64; 3];
static SHARED: Registry = [const { AtomicU64::new(0) }; 3];
static OTHER: Registry = [const { AtomicU64::new(0) }; 3];
static LOOKUPS: AtomicU64 = AtomicU64::new(0);

fn resolve(cells: &'static Registry, decl: u64, tag: u64, n: u64, abi: u64) -> *mut u64 {
    LOOKUPS.fetch_add(1, Relaxed);
    match (decl, tag, n, abi) {
        (17, 1, 4, 1) => cells[0].as_ptr(),
        (17, 2, 4, 1) => cells[1].as_ptr(),
        (17, 1, 8, 1) => cells[2].as_ptr(),
        _ => ptr::null_mut(),
    }
}

extern "C" fn shared(decl: u64, tag: u64, n: u64, abi: u64) -> *mut u64 {
    resolve(&SHARED, decl, tag, n, abi)
}

extern "C" fn other(decl: u64, tag: u64, n: u64, abi: u64) -> *mut u64 {
    resolve(&OTHER, decl, tag, n, abi)
}

fn open(name: &str) -> Result<Library> {
    let path = Path::new(env!("OUT_DIR")).join(format!("{name}{DLL_SUFFIX}"));
    // SAFETY: only load the images built from the two IR files by build.rs.
    unsafe { Library::new(path) }
}

struct Counters<'lib> {
    address: Symbol<'lib, Address>,
    next: Symbol<'lib, Next>,
}

impl<'lib> Counters<'lib> {
    fn load(lib: &'lib Library, resolver: Option<Resolve>) -> Result<Self> {
        // SAFETY: both modules export this C ABI. Installation is serialized,
        // and every successful resolver supplies live, aligned atomic cells.
        unsafe {
            let counters = Self {
                address: lib.get(c"address")?,
                next: lib.get(c"next")?,
            };
            if let Some(resolve) = resolver {
                let bind: Symbol<Bind> = lib.get(c"bind_slots")?;
                assert_eq!(bind(resolve), 1, "installation failed");
                assert_eq!(bind(resolve), 0, "accepted a second installation");
            }
            let cells = counters.addresses();
            for (i, cell) in cells.iter().enumerate() {
                assert!(!cell.is_null() && !cells[..i].contains(cell));
            }
            Ok(counters)
        }
    }

    fn addresses(&self) -> [*mut u64; 3] {
        // SAFETY: the three indices are valid even before installation.
        [0, 1, 2].map(|i| unsafe { (self.address)(i) })
    }

    fn next(&self, index: u64) -> u64 {
        assert!(index < 3);
        // SAFETY: load checked all three slots. The symbol borrows the library.
        unsafe { (self.next)(index) }
    }

    fn increment_all(&self) -> [u64; 3] {
        [0, 1, 2].map(|i| self.next(i))
    }
}

// The pre-RFC's sequence, alternating between two independently loaded images.
// The first two calls use the same key. Then change the type, then the const.
fn sequence(a: &Counters, b: &Counters) -> [u64; 4] {
    [a.next(0), b.next(0), a.next(1), b.next(2)]
}

fn check_rejection(lib: &Library) -> Result<()> {
    extern "C" fn missing(decl: u64, tag: u64, n: u64, abi: u64) -> *mut u64 {
        if n == 8 {
            return ptr::null_mut();
        }
        shared(decl, tag, n, abi)
    }
    extern "C" fn alias(decl: u64, tag: u64, _: u64, abi: u64) -> *mut u64 {
        // Ignoring the const argument maps <u32, 8> to <u32, 4>.
        shared(decl, tag, 4, abi)
    }

    // SAFETY: plugin.ll permits address queries after a failed bind. No next calls.
    unsafe {
        let bind: Symbol<Bind> = lib.get(c"bind_slots")?;
        let address: Symbol<Address> = lib.get(c"address")?;
        for invalid in [missing as Resolve, alias] {
            assert_eq!(bind(invalid), 0);
            assert!((0..3).all(|i| address(i).is_null()));
        }
    }
    println!("PASS missing and aliased cells rejected, all slots still empty");
    Ok(())
}

fn check_private() -> Result<()> {
    let a = open("private_a")?;
    let b = open("private_b")?;
    let left = Counters::load(&a, None)?;
    let right = Counters::load(&b, None)?;
    let right_cells = right.addresses();
    assert!(left.addresses().iter().all(|p| !right_cells.contains(p)));
    let values = sequence(&left, &right);
    assert_eq!(values, [0, 0, 0, 0]);
    println!("PASS private A/B with distinct addresses returned {values:?}");
    a.close()?;
    b.close()
}

fn check_registered() -> Result<()> {
    let a = open("plugin_a")?;
    let b = open("plugin_b")?;
    let c = open("plugin_c")?;
    check_rejection(&a)?;
    let before = LOOKUPS.load(Relaxed);
    let left = Counters::load(&a, Some(shared))?;
    let right = Counters::load(&b, Some(shared))?;
    let split = Counters::load(&c, Some(other))?;
    let setup = LOOKUPS.load(Relaxed) - before;
    assert_eq!(setup, 9);
    assert_eq!(left.addresses(), SHARED.each_ref().map(AtomicU64::as_ptr));
    assert_eq!(right.addresses(), left.addresses());
    assert_eq!(split.addresses(), OTHER.each_ref().map(AtomicU64::as_ptr));
    let values = sequence(&left, &right);
    assert_eq!(values, [0, 1, 0, 0]);
    let separate = split.increment_all();
    assert_eq!(separate, [0; 3]);
    assert_eq!(SHARED.each_ref().map(|x| x.load(Relaxed)), [2, 1, 1]);
    assert_eq!(OTHER.each_ref().map(|x| x.load(Relaxed)), [1; 3]);
    let hot = LOOKUPS.load(Relaxed) - before - setup;
    assert_eq!(hot, 0);
    println!("PASS shared A/B returned {values:?}");
    println!("PASS separate registry C returned {separate:?}");
    println!("PASS resolver calls during setup={setup} during increments={hot}");
    a.close()?;
    b.close()?;
    c.close()
}

fn main() -> Result<()> {
    check_private()?;
    check_registered()?;
    // This glibc probe expects fresh plugin state after the last close.
    #[cfg(all(target_os = "linux", target_env = "gnu"))]
    {
        let a = open("plugin_a")?;
        let reloaded = Counters::load(&a, Some(shared))?;
        let values = reloaded.increment_all();
        assert_eq!(values, [2, 1, 1]);
        println!("PASS reopened A with fresh binding returned {values:?}");
        a.close()?;
    }
    Ok(())
}

#[test]
fn load_and_call_plugins() -> Result<()> {
    main()
}
