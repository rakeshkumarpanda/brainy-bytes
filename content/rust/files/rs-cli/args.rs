// 4.1 Command line tools
// Example "args" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::env;

fn main() {
    let args: Vec<String> = env::args().collect();
    println!("{} words were typed after the program name", args.len() - 1);
    for (i, a) in args.iter().enumerate().skip(1) {
        println!("  args[{i}] = {a}");
    }
    let file = args.get(1).map(String::as_str).unwrap_or("(none)");
    let loud = args.iter().any(|a| a == "--loud");
    println!("file: {file}, loud: {loud}");
}
