// 1.1 What Rust is and why people love it
// Example "index" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let marks = [72, 85, 90];
    let i = marks.len() + 2;   // 5, past the end
    println!("about to read position {i}");
    println!("{}", marks[i]);  // Rust checks the index and stops safely
}
