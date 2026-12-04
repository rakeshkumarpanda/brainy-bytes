// 1.1 Ownership: the heart of Rust
// Example "droporder" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

struct Noisy(&'static str);

impl Drop for Noisy {
    fn drop(&mut self) {
        println!("dropping {}", self.0);
    }
}

fn main() {
    let _a = Noisy("a");
    let _b = Noisy("b");
    {
        let _c = Noisy("c (inner block)");
    }
    let d = Noisy("d");
    drop(d);                         // drop early, on purpose
    println!("end of main");
}
