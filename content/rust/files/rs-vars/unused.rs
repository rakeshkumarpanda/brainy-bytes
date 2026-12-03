// 2.1 Variables, mutability and shadowing
// Example "unused" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let total = 10;
    let _ignored = 99;     // a leading underscore says "unused on purpose"
    let (a, b) = (3, 4);   // let can unpack a tuple into two names
    println!("total = {total}, a + b = {}", a + b);
}
