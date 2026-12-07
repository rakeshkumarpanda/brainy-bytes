// 1.1 Ownership: the heart of Rust
// Example "loopmove" from the lesson. It does NOT compile on purpose: read the error, then fix it.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let names = vec![String::from("Asha"), String::from("Ravi")];
    for name in names {              // the loop takes ownership of the Vec
        println!("{name}");
    }
    println!("{}", names.len());
}
