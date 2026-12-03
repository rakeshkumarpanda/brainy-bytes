// 2.8 Patterns in depth
// Example "refutable" from the lesson. It does NOT compile on purpose: read the error, then fix it.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let some_option_value: Option<i32> = None;
    let Some(x) = some_option_value;
}
