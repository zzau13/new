use std::env::{self, consts::DLL_SUFFIX};
use std::path::{Path, PathBuf};
use std::process::Command;

fn run(cmd: &mut Command) {
    let status = cmd.status().unwrap_or_else(|err| panic!("{cmd:?}: {err}"));
    assert!(status.success(), "{cmd:?} failed with {status}");
}

fn compile_ir(source: &str, object: &Path) {
    if let Some(bin) = env::var_os("RUST_LLVM_BIN") {
        let bin = PathBuf::from(bin);
        let bitcode = object.with_extension("bc");
        // These modules have no target triple. Use Cargo's native Rust target.
        let triple = env::var("TARGET").unwrap();
        run(Command::new(bin.join("opt"))
            .arg(format!("-mtriple={triple}"))
            .args(["-passes=default<O2>", source, "-o"])
            .arg(&bitcode));
        run(Command::new(bin.join("llc"))
            .args(["-O2", "-filetype=obj", "-relocation-model=pic"])
            .arg(bitcode)
            .arg("-o")
            .arg(object));
    } else {
        let mut clang = Command::new("clang");
        clang.args(["-O2", "-Wno-override-module", "-c"]);
        if !cfg!(windows) {
            clang.arg("-fPIC");
        }
        run(clang.arg(source).arg("-o").arg(object));
    }
}

fn main() {
    assert_eq!(
        env::var("HOST"),
        env::var("TARGET"),
        "run on the native host"
    );
    println!("cargo:rerun-if-env-changed=RUST_LLVM_BIN");
    let out = PathBuf::from(env::var_os("OUT_DIR").unwrap());
    for (module, copies) in [("private", "ab"), ("plugin", "abc")] {
        println!("cargo:rerun-if-changed={module}.ll");
        let object = out.join(format!("{module}.o"));
        compile_ir(&format!("{module}.ll"), &object);

        // Link separate images. Opening the same file twice could reuse one image.
        for id in copies.chars() {
            let name = format!("{module}_{id}{DLL_SUFFIX}");
            if cfg!(windows) {
                let mut link = Command::new("link.exe");
                link.current_dir(&out).args([
                    "/nologo",
                    "/dll",
                    "/noentry",
                    "/export:address",
                    "/export:next",
                ]);
                if module == "plugin" {
                    link.arg("/export:bind_slots");
                }
                run(link.arg(format!("/out:{name}")).arg(&object));
            } else {
                let mut link = Command::new("clang");
                if cfg!(target_os = "macos") {
                    link.arg("-dynamiclib");
                } else {
                    link.args(["-shared", "-Wl,-z,defs"]);
                }
                run(link.arg(&object).arg("-o").arg(out.join(name)));
            }
        }
    }
}
