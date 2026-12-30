// 1.3 Latency numbers, percentiles and estimation
// Assignment: From users to peak requests. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-peakfn.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn peak_qps(dau: u64, actions_each: u64, peak_factor: f64) -> u64 {
    let per_day = dau * actions_each;
    (per_day as f64 / 86_400.0 * peak_factor).round() as u64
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
    match std::panic::catch_unwind(|| format!("{:?}", peak_qps(50_000_000, 2, 3.0))) {
        Ok(text) => report(r#"peak_qps(50_000_000, 2, 3.0)"#, &text, r#"3472"#),
        Err(_) => report(r#"peak_qps(50_000_000, 2, 3.0)"#, "a panic", r#"3472"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", peak_qps(86_400, 1, 1.0))) {
        Ok(text) => report(r#"peak_qps(86_400, 1, 1.0)"#, &text, r#"1"#),
        Err(_) => report(r#"peak_qps(86_400, 1, 1.0)"#, "a panic", r#"1"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", peak_qps(1_000_000, 10, 2.0))) {
        Ok(text) => report(r#"peak_qps(1_000_000, 10, 2.0)"#, &text, r#"231"#),
        Err(_) => report(r#"peak_qps(1_000_000, 10, 2.0)"#, "a panic", r#"231"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", peak_qps(200_000_000, 40, 3.0))) {
        Ok(text) => report(r#"peak_qps(200_000_000, 40, 3.0)"#, &text, r#"277778"#),
        Err(_) => report(r#"peak_qps(200_000_000, 40, 3.0)"#, "a panic", r#"277778"#),
    }
}
