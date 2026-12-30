// 2.3 CDNs and the edge
// Program "regex" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Compile it with rustc --edition 2024 regex.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// How much work a pattern with several stars can cause. We count the steps of a simple backtracking matcher.

/// Does the pattern fit the start of the text?
fn matches(pattern: &[u8], text: &[u8], count: &mut u32) -> bool {
    *count += 1;
    match pattern {
        [] => true,
        // a star takes as much as it can, then gives back
        [b'*', rest @ ..] => (0..=text.len()).rev().any(|end| matches(rest, &text[end..], count)),
        [letter, rest @ ..] => text.first() == Some(letter) && matches(rest, &text[1..], count),
    }
}

fn steps(pattern: &str, text: &str) -> u32 {
    let mut count = 0;
    for start in 0..=text.len() {
        if matches(pattern.as_bytes(), &text.as_bytes()[start..], &mut count) {
            break;
        }
    }
    count
}

/// Writes 95283 as 95,283.
fn thousands(n: u32) -> String {
    if n < 1000 { n.to_string() } else { format!("{},{:03}", thousands(n / 1000), n % 1000) }
}

fn main() {
    println!("length   steps when = is there   steps when it is missing");
    for n in [10, 20, 40, 80] {
        let there = steps("**=*", &format!("x={}", "x".repeat(n - 2)));
        let missing = steps("**=*", &"x".repeat(n));
        println!("{n:6}   {:>21}   {:>24}", thousands(there), thousands(missing));
    }
    let letters = "x".repeat(80);
    println!("one star, 80 letters, no = in the text: {} steps", thousands(steps("*=*", &letters)));
    println!("'=' in text, 80 letters: {} after at most 80 looks", letters.contains('='));
}
