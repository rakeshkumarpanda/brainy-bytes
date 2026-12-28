// 3.4 Encoding and schema evolution
// Assignment: Varints in both directions. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-varints.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn encode(numbers: &[u64]) -> Vec<u8> {
    let mut out = vec![];
    for &number in numbers {
        let mut n = number;
        while n > 127 {
            out.push((n & 127 | 128) as u8);
            n >>= 7;
        }
        out.push(n as u8);
    }
    out
}

fn decode(data: &[u8]) -> Result<Vec<u64>, String> {
    let (mut numbers, mut n, mut shift) = (vec![], 0, 0);
    for &byte in data {
        n |= u64::from(byte & 127) << shift;
        if byte > 127 {
            shift += 7;
        } else {
            numbers.push(n);
            (n, shift) = (0, 0);
        }
    }
    if shift > 0 {
        return Err("the data ends inside a number".to_string());
    }
    Ok(numbers)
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
