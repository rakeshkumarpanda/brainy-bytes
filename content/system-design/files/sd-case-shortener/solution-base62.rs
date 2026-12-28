// 8.1 URL shortener and pastebin
// Assignment: Numbers to codes and back. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-base62.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
const LETTERS: &str = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ";

fn encode(mut n: u64) -> String {
    let mut signs = Vec::new();
    loop {
        signs.push(char::from(LETTERS.as_bytes()[(n % 62) as usize]));
        n /= 62;
        if n == 0 {
            return signs.iter().rev().collect();
        }
    }
}

fn decode(code: &str) -> Option<u64> {
    if code.is_empty() {
        return None;
    }
    let mut n = 0;
    for c in code.chars() {
        n = n * 62 + LETTERS.find(c)? as u64; // the question mark returns None for a strange sign
    }
    Some(n)
}

// The tests print a number as itself and None as null. You do not have to change this.
fn show(n: Option<u64>) -> String {
    n.map_or("null".to_string(), |n| n.to_string())
}

fn report(call: &str, got: &str, want: &str) {
    if got == want {
        println!("PASS {call}");
    } else {
        println!("FAIL {call} should give {want}, it gave {got}");
    }
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    match std::panic::catch_unwind(|| format!("{:?}", encode(125))) {
        Ok(text) => report(r#"encode(125)"#, &text, r#""21""#),
        Err(_) => report(r#"encode(125)"#, "a panic", r#""21""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", encode(0))) {
        Ok(text) => report(r#"encode(0)"#, &text, r#""0""#),
        Err(_) => report(r#"encode(0)"#, "a panic", r#""0""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(decode("21")))) {
        Ok(text) => report(r#"show(decode("21"))"#, &text, r#""125""#),
        Err(_) => report(r#"show(decode("21"))"#, "a panic", r#""125""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", decode(&encode(6000000000)) == Some(6000000000))) {
        Ok(text) => report(r#"decode(&encode(6000000000)) == Some(6000000000)"#, &text, r#"true"#),
        Err(_) => report(r#"decode(&encode(6000000000)) == Some(6000000000)"#, "a panic", r#"true"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(decode("a-b")))) {
        Ok(text) => report(r#"show(decode("a-b"))"#, &text, r#""null""#),
        Err(_) => report(r#"show(decode("a-b"))"#, "a panic", r#""null""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(decode("")))) {
        Ok(text) => report(r#"show(decode(""))"#, &text, r#""null""#),
        Err(_) => report(r#"show(decode(""))"#, "a panic", r#""null""#),
    }
}
