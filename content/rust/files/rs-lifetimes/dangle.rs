// 2.4 Lifetimes: how long references live
// Example "dangle" from the lesson. It does NOT compile on purpose: read the error, then fix it.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let r;
    {
        let x = 5;
        r = &x;
    }
    println!("r: {r}");
}
