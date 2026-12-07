// 1.2 References, borrowing and slices
// Example "utf8" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let s = String::from("héllo");
    println!("{} letters, {} bytes", s.chars().count(), s.len());
    println!("{}", &s[0..1]);          // "h" is one byte, fine
    println!("{}", &s[0..2]);          // cuts é in half
}
