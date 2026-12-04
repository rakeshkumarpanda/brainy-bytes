// 1.6 Error handling: panic and Result
// Example "question" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::num::ParseIntError;

fn not_empty(text: &str) -> Result<&str, String> {
    let t = text.trim();
    if t.is_empty() { Err(String::from("empty input")) } else { Ok(t) }
}

fn check_age(n: u8) -> Result<(), String> {
    if n > 130 { Err(format!("{n} is not a real age")) } else { Ok(()) }
}

fn read_age(text: &str) -> Result<u8, String> {
    let trimmed = not_empty(text)?;
    let n: u8 = trimmed.parse().map_err(|e: ParseIntError| e.to_string())?;
    check_age(n)?;
    Ok(n)
}

fn main() {
    for input in [" 42 ", "forty", "   ", "300", "150"] {
        println!("{input:>7} -> {:?}", read_age(input));
    }
}
