// 1.6 Error handling: panic and Result
// Example "result" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::fs::File;
use std::io::ErrorKind;

fn main() {
    match File::open("hello.txt") {
        Ok(_) => println!("opened"),
        Err(e) => match e.kind() {
            ErrorKind::NotFound => println!("hello.txt does not exist yet: {e}"),
            other => println!("some other problem: {other:?}"),
        },
    }

    let good: Result<i32, std::num::ParseIntError> = "42".parse();
    let bad: Result<i32, std::num::ParseIntError> = "4x2".parse();
    println!("{good:?}");
    println!("{bad:?}");
    if let Err(e) = &bad {
        println!("as text: {e}");
    }
}
