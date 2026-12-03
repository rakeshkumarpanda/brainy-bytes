// 3.2 Control flow: if, match and loops
// Example "letelse" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn parse_age(text: &str) -> u32 {
    let Ok(age) = text.trim().parse::<u32>() else {
        return 0;                       // the else block must leave the function
    };
    age
}

fn main() {
    println!("{} {} {}", parse_age("14"), parse_age(" 30 "), parse_age("abc"));
    let reading: Option<i32> = Some(42);
    if let Some(v) = reading && v > 40 {     // an if let chain, Rust 2024
        println!("high reading {v}");
    }
}
