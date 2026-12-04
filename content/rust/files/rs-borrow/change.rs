// 1.2 References, borrowing and slices
// Example "change" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let mut s = String::from("hello");
    change(&mut s);                    // a mutable borrow
    println!("{s}");
}

fn change(some_string: &mut String) {
    some_string.push_str(", world");
}
