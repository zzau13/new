use std::env::{self, consts::DLL_SUFFIX};
use std::path::PathBuf;
use std::process::Command;

fn run(cmd: &mut Command) {
    let status = cmd.status().unwrap_or_else(|err| panic!("{cmd:?}: {err}"));
    assert!(status.success(), "{cmd:?} failed with {status}");
}

fn main() {
    assert_eq!(
        env::var("HOST"),
        env::var("TARGET"),
        "run on the native host"
    );
    let out = PathBuf::from(env::var_os("OUT_DIR").unwrap());
    for (module, copies) in [("private", "ab"), ("plugin", "abc")] {
        println!("cargo:rerun-if-changed={module}.ll");
        let object = out.join(format!("{module}.o"));
        let mut clang = Command::new("clang");
        // The IR omits the triple so Clang selects the native target.
        clang.args(["-O2", "-Wno-override-module", "-c"]);
        if !cfg!(windows) {
            clang.arg("-fPIC");
        }
        run(clang.arg(format!("{module}.ll")).arg("-o").arg(&object));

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
