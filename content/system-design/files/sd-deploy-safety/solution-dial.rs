// 7.3 Changing code and settings safely
// Assignment: The dial of a flag. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-dial.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::HashMap;

#[derive(Default)]
struct Rule {
    percent: i32,
    always: Vec<&'static str>,
    never: Vec<&'static str>,
}

/// The number of a user from 0 to 99, ready for use.
fn bucket(flag: &str, user: &str) -> i32 {
    let hash = sha256(&format!("{flag}:{user}"));
    hash.iter().fold(0, |rest, &word| ((rest << 32) + u64::from(word)) % 100) as i32
}

/// SHA-256 for texts of up to 55 letters. In a real program the crate sha2 does this.
fn sha256(text: &str) -> [u32; 8] {
    let primes: Vec<f64> = (2..312u32).filter(|n| (2..*n).all(|d| n % d != 0)).map(f64::from).collect();
    let start: [u32; 8] = std::array::from_fn(|i| (primes[i].sqrt().fract() * 4294967296.0) as u32);
    let mut block = [0u8; 64];
    block[..text.len()].copy_from_slice(text.as_bytes());
    block[text.len()] = 0x80;
    block[56..].copy_from_slice(&(text.len() as u64 * 8).to_be_bytes());
    let mut w: Vec<u32> = block.chunks(4).map(|c| u32::from_be_bytes([c[0], c[1], c[2], c[3]])).collect();
    for i in 16..64 {
        let (a, b) = (w[i - 15], w[i - 2]);
        let small = (a.rotate_right(7) ^ a.rotate_right(18) ^ a >> 3)
            .wrapping_add(b.rotate_right(17) ^ b.rotate_right(19) ^ b >> 10);
        w.push(w[i - 16].wrapping_add(w[i - 7]).wrapping_add(small));
    }
    let mut s = start;
    for i in 0..64 {
        let k = (primes[i].cbrt().fract() * 4294967296.0) as u32;
        let one = (s[4].rotate_right(6) ^ s[4].rotate_right(11) ^ s[4].rotate_right(25))
            .wrapping_add(s[4] & s[5] ^ !s[4] & s[6])
            .wrapping_add(s[7])
            .wrapping_add(k)
            .wrapping_add(w[i]);
        let two = (s[0].rotate_right(2) ^ s[0].rotate_right(13) ^ s[0].rotate_right(22))
            .wrapping_add(s[0] & s[1] ^ s[0] & s[2] ^ s[1] & s[2]);
        s.rotate_right(1);
        s[4] = s[4].wrapping_add(one);
        s[0] = one.wrapping_add(two);
    }
    std::array::from_fn(|i| s[i].wrapping_add(start[i]))
}

fn is_on(flag: &str, user: &str, settings: &HashMap<&str, Rule>) -> bool {
    let Some(rule) = settings.get(flag) else { return false };
    if rule.never.contains(&user) {
        return false;
    }
    if rule.always.contains(&user) {
        return true;
    }
    let percent = if (0..=100).contains(&rule.percent) { rule.percent } else { 0 };
    bucket(flag, user) < percent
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
    match std::panic::catch_unwind(|| format!("{:?}", is_on("new-checkout", "u1", &HashMap::from([("new-checkout", Rule { percent: 8, ..Rule::default() })])))) {
        Ok(text) => report(r#"is_on("new-checkout", "u1", &HashMap::from([("new-checkout", Rule { percent: 8, ..Rule::default() })]))"#, &text, r#"true"#),
        Err(_) => report(r#"is_on("new-checkout", "u1", &HashMap::from([("new-checkout", Rule { percent: 8, ..Rule::default() })]))"#, "a panic", r#"true"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", is_on("new-checkout", "u1", &HashMap::from([("new-checkout", Rule { percent: 7, ..Rule::default() })])))) {
        Ok(text) => report(r#"is_on("new-checkout", "u1", &HashMap::from([("new-checkout", Rule { percent: 7, ..Rule::default() })]))"#, &text, r#"false"#),
        Err(_) => report(r#"is_on("new-checkout", "u1", &HashMap::from([("new-checkout", Rule { percent: 7, ..Rule::default() })]))"#, "a panic", r#"false"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", is_on("other", "u1", &HashMap::from([("new-checkout", Rule { percent: 100, ..Rule::default() })])))) {
        Ok(text) => report(r#"is_on("other", "u1", &HashMap::from([("new-checkout", Rule { percent: 100, ..Rule::default() })]))"#, &text, r#"false"#),
        Err(_) => report(r#"is_on("other", "u1", &HashMap::from([("new-checkout", Rule { percent: 100, ..Rule::default() })]))"#, "a panic", r#"false"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", is_on("new-checkout", "u3", &HashMap::from([("new-checkout", Rule { percent: 0, always: vec!["u3"], ..Rule::default() })])))) {
        Ok(text) => report(r#"is_on("new-checkout", "u3", &HashMap::from([("new-checkout", Rule { percent: 0, always: vec!["u3"], ..Rule::default() })]))"#, &text, r#"true"#),
        Err(_) => report(r#"is_on("new-checkout", "u3", &HashMap::from([("new-checkout", Rule { percent: 0, always: vec!["u3"], ..Rule::default() })]))"#, "a panic", r#"true"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", is_on("new-checkout", "u1", &HashMap::from([("new-checkout", Rule { percent: 100, always: vec!["u1"], never: vec!["u1"] })])))) {
        Ok(text) => report(r#"is_on("new-checkout", "u1", &HashMap::from([("new-checkout", Rule { percent: 100, always: vec!["u1"], never: vec!["u1"] })]))"#, &text, r#"false"#),
        Err(_) => report(r#"is_on("new-checkout", "u1", &HashMap::from([("new-checkout", Rule { percent: 100, always: vec!["u1"], never: vec!["u1"] })]))"#, "a panic", r#"false"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", is_on("new-checkout", "u1", &HashMap::from([("new-checkout", Rule { percent: 900, ..Rule::default() })])))) {
        Ok(text) => report(r#"is_on("new-checkout", "u1", &HashMap::from([("new-checkout", Rule { percent: 900, ..Rule::default() })]))"#, &text, r#"false"#),
        Err(_) => report(r#"is_on("new-checkout", "u1", &HashMap::from([("new-checkout", Rule { percent: 900, ..Rule::default() })]))"#, "a panic", r#"false"#),
    }
}
