// 3.5 Unsafe Rust and FFI
// Example "ffi" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::ffi::{CStr, CString, c_char, c_int};

unsafe extern "C" {
    safe fn abs(input: c_int) -> c_int;        // we promise this one is always safe to call
    fn strlen(s: *const c_char) -> usize;      // this one needs a valid C string
}

fn main() {
    println!("abs(-3) from the C library: {}", abs(-3));
    let name = CString::new("Ferris").unwrap();          // adds the 0 byte C expects
    let n = unsafe { strlen(name.as_ptr()) };
    println!("strlen says {n}");
    let back: &CStr = name.as_c_str();
    println!("as a C string with its end byte: {:?}", back.to_bytes_with_nul());
}
