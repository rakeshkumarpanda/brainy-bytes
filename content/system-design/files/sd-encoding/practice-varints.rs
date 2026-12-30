// 3.4 Encoding and schema evolution
// Assignment: Varints in both directions. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 practice-varints.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn encode(numbers: &[u64]) -> Vec<u8> {
    // your code here
    vec![]
}

fn decode(data: &[u8]) -> Result<Vec<u64>, String> {
    // your code here. Return an Err if the data ends inside a number
    Ok(vec![])
}

/// Writes the bytes as text for the tests.
fn hex(data: &[u8]) -> String {
    data.iter().map(|byte| format!("{byte:02x}")).collect()
}

/// Writes the numbers as text for the tests, or the word broken.
fn safe(data: &[u8]) -> String {
    decode(data).map_or("broken".to_string(), |numbers| format!("{numbers:?}"))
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
    match std::panic::catch_unwind(|| format!("{:?}", hex(&encode(&[150])))) {
        Ok(text) => report(r#"hex(&encode(&[150]))"#, &text, r#""9601""#),
        Err(_) => report(r#"hex(&encode(&[150]))"#, "a panic", r#""9601""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", hex(&encode(&[0, 127, 128])))) {
        Ok(text) => report(r#"hex(&encode(&[0, 127, 128]))"#, &text, r#""007f8001""#),
        Err(_) => report(r#"hex(&encode(&[0, 127, 128]))"#, "a panic", r#""007f8001""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", safe(&encode(&[5, 300, 2_000_000, 0])))) {
        Ok(text) => report(r#"safe(&encode(&[5, 300, 2_000_000, 0]))"#, &text, r#""[5, 300, 2000000, 0]""#),
        Err(_) => report(r#"safe(&encode(&[5, 300, 2_000_000, 0]))"#, "a panic", r#""[5, 300, 2000000, 0]""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", safe(&[0x96]))) {
        Ok(text) => report(r#"safe(&[0x96])"#, &text, r#""broken""#),
        Err(_) => report(r#"safe(&[0x96])"#, "a panic", r#""broken""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", safe(&[]))) {
        Ok(text) => report(r#"safe(&[])"#, &text, r#""[]""#),
        Err(_) => report(r#"safe(&[])"#, "a panic", r#""[]""#),
    }
}
