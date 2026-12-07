// 1.4 Enums, Option and match
// Example "dice" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn describe(roll: u8) -> &'static str {
    match roll {
        1 => "ouch, a one",
        2 | 3 => "small",
        4..=5 => "good",
        6 => "a six, roll again",
        _ => "not a die value",
    }
}

fn main() {
    for roll in [1, 3, 5, 6, 9] {
        println!("{roll}: {}", describe(roll));
    }
    let n = 42;
    let kind = match n {
        x if x % 2 == 0 => "even",
        _ => "odd",
    };
    println!("{n} is {kind}");
}
