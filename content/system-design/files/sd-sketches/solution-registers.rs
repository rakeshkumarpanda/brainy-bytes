// 3.8 Sketches: Bloom, count-min and HyperLogLog
// Assignment: Count with registers. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-registers.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn add(regs: &[i32], bits: &str, b: usize) -> Vec<i32> {
    let (first, rest) = bits.split_at(b);
    let i = usize::from_str_radix(first, 2).expect("only the letters 0 and 1");
    let rank = rest.find('1').unwrap_or(rest.len()) as i32 + 1;
    let mut out = regs.to_vec();
    out[i] = out[i].max(rank);
    out
}

fn merge(x: &[i32], y: &[i32]) -> Vec<i32> {
    x.iter().zip(y).map(|(a, b)| *a.max(b)).collect()
}

fn estimate(regs: &[i32], alpha: f64) -> f64 {
    let m = regs.len() as f64;
    let empty = regs.iter().filter(|r| **r == 0).count() as f64;
    let mut e = alpha * m * m / regs.iter().map(|r| 2f64.powi(-r)).sum::<f64>();
    if e <= 2.5 * m && empty > 0.0 {
        e = m * (m / empty).ln();
    }
    (e * 10.0).round() / 10.0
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
    match std::panic::catch_unwind(|| format!("{:?}", add(&[0, 0, 0, 0], "10001", 2))) {
        Ok(text) => report(r#"add(&[0, 0, 0, 0], "10001", 2)"#, &text, r#"[0, 0, 3, 0]"#),
        Err(_) => report(r#"add(&[0, 0, 0, 0], "10001", 2)"#, "a panic", r#"[0, 0, 3, 0]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", add(&[0, 0, 5, 0], "10001", 2))) {
        Ok(text) => report(r#"add(&[0, 0, 5, 0], "10001", 2)"#, &text, r#"[0, 0, 5, 0]"#),
        Err(_) => report(r#"add(&[0, 0, 5, 0], "10001", 2)"#, "a panic", r#"[0, 0, 5, 0]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", add(&[0, 0], "0000", 1))) {
        Ok(text) => report(r#"add(&[0, 0], "0000", 1)"#, &text, r#"[4, 0]"#),
        Err(_) => report(r#"add(&[0, 0], "0000", 1)"#, "a panic", r#"[4, 0]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", merge(&[1, 4, 0], &[2, 3, 0]))) {
        Ok(text) => report(r#"merge(&[1, 4, 0], &[2, 3, 0])"#, &text, r#"[2, 4, 0]"#),
        Err(_) => report(r#"merge(&[1, 4, 0], &[2, 3, 0])"#, "a panic", r#"[2, 4, 0]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", estimate(&[1, 0, 0, 2], 0.7))) {
        Ok(text) => report(r#"estimate(&[1, 0, 0, 2], 0.7)"#, &text, r#"2.8"#),
        Err(_) => report(r#"estimate(&[1, 0, 0, 2], 0.7)"#, "a panic", r#"2.8"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", estimate(&[3, 2, 4, 2], 0.5))) {
        Ok(text) => report(r#"estimate(&[3, 2, 4, 2], 0.5)"#, &text, r#"11.6"#),
        Err(_) => report(r#"estimate(&[3, 2, 4, 2], 0.5)"#, "a panic", r#"11.6"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", estimate(&[4, 6, 10, 2, 8, 3, 4, 3, 5, 5, 8, 2, 3, 2, 4, 3], 0.673))) {
        Ok(text) => report(r#"estimate(&[4, 6, 10, 2, 8, 3, 4, 3, 5, 5, 8, 2, 3, 2, 4, 3], 0.673)"#, &text, r#"113.0"#),
        Err(_) => report(r#"estimate(&[4, 6, 10, 2, 8, 3, 4, 3, 5, 5, 8, 2, 3, 2, 4, 3], 0.673)"#, "a panic", r#"113.0"#),
    }
}
