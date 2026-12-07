// 3.1 Smart pointers: Box, Rc and RefCell
// Example "recursive" from the lesson. It does NOT compile on purpose: read the error, then fix it.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

enum List {
    Cons(i32, List),
    Nil,
}

fn main() {}
