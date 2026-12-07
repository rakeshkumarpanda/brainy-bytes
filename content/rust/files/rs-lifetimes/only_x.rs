// 2.4 Lifetimes: how long references live
// Example "only_x" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn first<'a>(x: &'a str, _y: &str) -> &'a str {   // the result only borrows from x
    x
}

fn main() {
    let a = String::from("kept");
    let out;
    {
        let b = String::from("short lived");
        out = first(&a, &b);
    }
    println!("{out}");                             // fine: out depends only on a
}
