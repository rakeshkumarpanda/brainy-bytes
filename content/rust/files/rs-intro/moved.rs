// 1.1 What Rust is and why people love it
// Example "moved" from the lesson. It does NOT compile on purpose: read the error, then fix it.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let name = String::from("Asha");
    let other = name;          // the text now belongs to `other`
    println!("{name}");        // so `name` cannot be used any more
}
