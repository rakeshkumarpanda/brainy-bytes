// 1.2 References, borrowing and slices
// Example "len" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let s1 = String::from("hello");
    let len = calculate_length(&s1);   // lend s1, do not give it away
    println!("The length of '{s1}' is {len}.");
}

fn calculate_length(s: &String) -> usize {
    s.len()
}   // s goes out of scope, but it does not own the String, so nothing is freed
