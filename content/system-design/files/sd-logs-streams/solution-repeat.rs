// 5.1 Logs, Kafka and brokers
// Assignment: What a crash repeats. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-repeat.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn handled(total: usize, every: usize, crashes: &[usize]) -> Vec<u32> {
    let mut times = vec![0; total];
    let mut saved = 0;
    for &crash in crashes.iter().chain([&usize::MAX]) {
        // the last run never crashes
        let start = saved;
        for place in start..total {
            let done = place - start + 1;
            times[place] += 1;
            if done == crash {
                break; // the work is done, and the place is not saved yet
            }
            if done % every == 0 {
                saved = place + 1;
            }
            if place + 1 == total {
                return times;
            }
        }
    }
    times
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
    match std::panic::catch_unwind(|| format!("{:?}", handled(5, 2, &[]))) {
        Ok(text) => report(r#"handled(5, 2, &[])"#, &text, r#"[1, 1, 1, 1, 1]"#),
        Err(_) => report(r#"handled(5, 2, &[])"#, "a panic", r#"[1, 1, 1, 1, 1]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", handled(5, 2, &[3]))) {
        Ok(text) => report(r#"handled(5, 2, &[3])"#, &text, r#"[1, 1, 2, 1, 1]"#),
        Err(_) => report(r#"handled(5, 2, &[3])"#, "a panic", r#"[1, 1, 2, 1, 1]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", handled(6, 3, &[2, 2]))) {
        Ok(text) => report(r#"handled(6, 3, &[2, 2])"#, &text, r#"[3, 3, 1, 1, 1, 1]"#),
        Err(_) => report(r#"handled(6, 3, &[2, 2])"#, "a panic", r#"[3, 3, 1, 1, 1, 1]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", handled(6, 1, &[2]))) {
        Ok(text) => report(r#"handled(6, 1, &[2])"#, &text, r#"[1, 2, 1, 1, 1, 1]"#),
        Err(_) => report(r#"handled(6, 1, &[2])"#, "a panic", r#"[1, 2, 1, 1, 1, 1]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", handled(4, 10, &[4, 4]))) {
        Ok(text) => report(r#"handled(4, 10, &[4, 4])"#, &text, r#"[3, 3, 3, 3]"#),
        Err(_) => report(r#"handled(4, 10, &[4, 4])"#, "a panic", r#"[3, 3, 3, 3]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", handled(3, 2, &[9]))) {
        Ok(text) => report(r#"handled(3, 2, &[9])"#, &text, r#"[1, 1, 1]"#),
        Err(_) => report(r#"handled(3, 2, &[9])"#, "a panic", r#"[1, 1, 1]"#),
    }
}
