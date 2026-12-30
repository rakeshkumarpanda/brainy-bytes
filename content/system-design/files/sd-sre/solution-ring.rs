// 7.2 SLOs, incidents and postmortems
// Assignment: Does it ring?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-ring.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn rings(errors: &[f64], slo: f64, long: usize, short: usize, limit: f64) -> bool {
    let budget = 1.0 - slo;
    let burn = |window: usize| {
        let first = errors.len().saturating_sub(window);
        errors[first..].iter().sum::<f64>() / window as f64 / budget
    };
    burn(long) >= limit - 1e-9 && burn(short) >= limit - 1e-9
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
    match std::panic::catch_unwind(|| format!("{:?}", rings(&[vec![0.0; 50], vec![1.0; 10]].concat(), 0.999, 60, 5, 14.4))) {
        Ok(text) => report(r#"rings(&[vec![0.0; 50], vec![1.0; 10]].concat(), 0.999, 60, 5, 14.4)"#, &text, r#"true"#),
        Err(_) => report(r#"rings(&[vec![0.0; 50], vec![1.0; 10]].concat(), 0.999, 60, 5, 14.4)"#, "a panic", r#"true"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", rings(&[vec![1.0; 10], vec![0.0; 5]].concat(), 0.999, 60, 5, 14.4))) {
        Ok(text) => report(r#"rings(&[vec![1.0; 10], vec![0.0; 5]].concat(), 0.999, 60, 5, 14.4)"#, &text, r#"false"#),
        Err(_) => report(r#"rings(&[vec![1.0; 10], vec![0.0; 5]].concat(), 0.999, 60, 5, 14.4)"#, "a panic", r#"false"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", rings(&[0.02; 30], 0.999, 60, 5, 14.4))) {
        Ok(text) => report(r#"rings(&[0.02; 30], 0.999, 60, 5, 14.4)"#, &text, r#"false"#),
        Err(_) => report(r#"rings(&[0.02; 30], 0.999, 60, 5, 14.4)"#, "a panic", r#"false"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", rings(&[0.02; 44], 0.999, 60, 5, 14.4))) {
        Ok(text) => report(r#"rings(&[0.02; 44], 0.999, 60, 5, 14.4)"#, &text, r#"true"#),
        Err(_) => report(r#"rings(&[0.02; 44], 0.999, 60, 5, 14.4)"#, "a panic", r#"true"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", rings(&[0.02; 60], 0.99, 60, 5, 14.4))) {
        Ok(text) => report(r#"rings(&[0.02; 60], 0.99, 60, 5, 14.4)"#, &text, r#"false"#),
        Err(_) => report(r#"rings(&[0.02; 60], 0.99, 60, 5, 14.4)"#, "a panic", r#"false"#),
    }
}
