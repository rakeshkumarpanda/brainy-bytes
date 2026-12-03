// 3.2 Control flow: if, match and loops
// Example "matchit" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn describe(marks: u32) -> &'static str {
    match marks {
        90..=100 => "excellent",
        75..=89 => "very good",
        50..=74 => "pass",
        0..=49 => "try again",
        _ => "not a valid mark",
    }
}

fn main() {
    for m in [95, 80, 50, 12, 140] {
        println!("{m}: {}", describe(m));
    }
    let day = 6;
    let kind = match day {
        6 | 7 => "weekend",
        1..=5 => "weekday",
        n if n > 7 => "no such day",
        _ => "unknown",
    };
    println!("day {day} is a {kind}");
}
