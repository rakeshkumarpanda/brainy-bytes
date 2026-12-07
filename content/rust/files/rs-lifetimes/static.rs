// 2.4 Lifetimes: how long references live
// Example "static" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

const GREETING: &'static str = "Namaste";       // stored in the program file itself

fn pick(n: u8) -> &'static str {
    match n {
        0 => "zero",
        1 => "one",
        _ => "many",
    }
}

fn main() {
    let leaked: &'static str = Box::leak(String::from("made at run time").into_boxed_str());
    println!("{GREETING} {} {} {}", pick(0), pick(5), leaked);
}
