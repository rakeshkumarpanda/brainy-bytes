// 4.7 Files, folders and processes
// Example "paths" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::path::{Path, PathBuf};

fn main() {
    let p = Path::new("photos/2026/diwali/lamp.jpeg");
    println!("file name: {:?}", p.file_name());
    println!("stem:      {:?}", p.file_stem());
    println!("extension: {:?}", p.extension());
    println!("parent:    {:?}", p.parent());

    let parts: Vec<_> = p.components().map(|c| c.as_os_str().to_string_lossy().into_owned()).collect();
    println!("parts:     {parts:?}");

    let mut out = PathBuf::from("backup");
    out.push("2026");
    out.push("lamp.jpeg");
    out.set_extension("webp");
    println!("new path:  {}", out.display());

    println!("joined:    {}", Path::new("/home/asha").join("notes.txt").display());
    println!("absolute?  {} {}", Path::new("/etc/hosts").is_absolute(), p.is_absolute());
    println!("is jpeg?   {}", p.extension().is_some_and(|e| e.eq_ignore_ascii_case("jpeg") || e == "jpg"));
}
