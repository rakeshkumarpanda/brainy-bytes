// 4.1 The trouble with distributed systems
// Assignment: A detector that learns. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 practice-learning.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn suspect_after(gaps: &[f64], k: f64, floor: f64) -> f64 {
    // your code here
    0.0
}

fn alarms(arrivals: &[f64], k: f64, floor: f64, window: usize) -> Vec<f64> {
    // your code here
    vec![]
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
    match std::panic::catch_unwind(|| format!("{:?}", suspect_after(&[1000.0, 1000.0, 1000.0], 4.0, 50.0))) {
        Ok(text) => report(r#"suspect_after(&[1000.0, 1000.0, 1000.0], 4.0, 50.0)"#, &text, r#"1200.0"#),
        Err(_) => report(r#"suspect_after(&[1000.0, 1000.0, 1000.0], 4.0, 50.0)"#, "a panic", r#"1200.0"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", suspect_after(&[900.0, 1100.0, 900.0, 1100.0], 3.0, 50.0))) {
        Ok(text) => report(r#"suspect_after(&[900.0, 1100.0, 900.0, 1100.0], 3.0, 50.0)"#, &text, r#"1300.0"#),
        Err(_) => report(r#"suspect_after(&[900.0, 1100.0, 900.0, 1100.0], 3.0, 50.0)"#, "a panic", r#"1300.0"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", suspect_after(&[500.0], 2.0, 0.0))) {
        Ok(text) => report(r#"suspect_after(&[500.0], 2.0, 0.0)"#, &text, r#"500.0"#),
        Err(_) => report(r#"suspect_after(&[500.0], 2.0, 0.0)"#, "a panic", r#"500.0"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", alarms(&[0.0, 100.0, 200.0, 300.0, 400.0, 600.0, 700.0], 3.0, 10.0, 10))) {
        Ok(text) => report(r#"alarms(&[0.0, 100.0, 200.0, 300.0, 400.0, 600.0, 700.0], 3.0, 10.0, 10)"#, &text, r#"[600.0]"#),
        Err(_) => report(r#"alarms(&[0.0, 100.0, 200.0, 300.0, 400.0, 600.0, 700.0], 3.0, 10.0, 10)"#, "a panic", r#"[600.0]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", alarms(&[0.0, 100.0, 200.0, 300.0, 600.0, 900.0, 1200.0], 3.0, 10.0, 3))) {
        Ok(text) => report(r#"alarms(&[0.0, 100.0, 200.0, 300.0, 600.0, 900.0, 1200.0], 3.0, 10.0, 3)"#, &text, r#"[600.0]"#),
        Err(_) => report(r#"alarms(&[0.0, 100.0, 200.0, 300.0, 600.0, 900.0, 1200.0], 3.0, 10.0, 3)"#, "a panic", r#"[600.0]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", alarms(&[0.0, 100.0, 500.0], 1.0, 1.0, 5))) {
        Ok(text) => report(r#"alarms(&[0.0, 100.0, 500.0], 1.0, 1.0, 5)"#, &text, r#"[]"#),
        Err(_) => report(r#"alarms(&[0.0, 100.0, 500.0], 1.0, 1.0, 5)"#, "a panic", r#"[]"#),
    }
}
