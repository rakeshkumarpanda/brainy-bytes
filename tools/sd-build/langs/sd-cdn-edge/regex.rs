//@note The crate regex, which Rust programs use for patterns, is one of the engines that never go back. Its work grows evenly with the text. The matcher here is written by hand to show how the other kind works.
// How much work a pattern with several stars can cause. We count the steps of a simple backtracking matcher.

/// Does the pattern fit the start of the text?
fn matches(pattern: &[u8], text: &[u8], count: &mut u32) -> bool {
    //@ Every attempt to continue counts as one step.
    *count += 1;
    match pattern {
        [] => true,
        // a star takes as much as it can, then gives back
        //@ A star tries the longest piece first and then shorter ones. This is backtracking.
        [b'*', rest @ ..] => (0..=text.len()).rev().any(|end| matches(rest, &text[end..], count)),
        [letter, rest @ ..] => text.first() == Some(letter) && matches(rest, &text[1..], count),
    }
}

fn steps(pattern: &str, text: &str) -> u32 {
    let mut count = 0;
    //@ And all of it again from each place in the text.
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
    //@ The same meaning with one star less.
    println!("one star, 80 letters, no = in the text: {} steps", thousands(steps("*=*", &letters)));
    println!("'=' in text, 80 letters: {} after at most 80 looks", letters.contains('='));
}
