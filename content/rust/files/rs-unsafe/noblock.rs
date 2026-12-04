// 3.5 Unsafe Rust and FFI
// Example "noblock" from the lesson. It does NOT compile on purpose: read the error, then fix it.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let num = 5;
    let r = &raw const num;
    println!("{}", *r);
}
