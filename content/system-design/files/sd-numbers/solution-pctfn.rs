// 1.3 Latency numbers, percentiles and estimation
// Assignment: Nearest rank percentile. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-pctfn.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn percentile(values: &[u32], p: usize) -> u32 {
    let mut ordered = values.to_vec();
    ordered.sort();
    let rank = (p * ordered.len()).div_ceil(100).max(1);
    ordered[rank - 1]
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
    match std::panic::catch_unwind(|| format!("{:?}", percentile(&[12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950], 50))) {
        Ok(text) => report(r#"percentile(&[12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950], 50)"#, &text, r#"13"#),
        Err(_) => report(r#"percentile(&[12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950], 50)"#, "a panic", r#"13"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", percentile(&[12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950], 95))) {
        Ok(text) => report(r#"percentile(&[12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950], 95)"#, &text, r#"480"#),
        Err(_) => report(r#"percentile(&[12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950], 95)"#, "a panic", r#"480"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", percentile(&[5, 1, 3], 99))) {
        Ok(text) => report(r#"percentile(&[5, 1, 3], 99)"#, &text, r#"5"#),
        Err(_) => report(r#"percentile(&[5, 1, 3], 99)"#, "a panic", r#"5"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", percentile(&[7, 9], 0))) {
        Ok(text) => report(r#"percentile(&[7, 9], 0)"#, &text, r#"7"#),
        Err(_) => report(r#"percentile(&[7, 9], 0)"#, "a panic", r#"7"#),
    }
}
