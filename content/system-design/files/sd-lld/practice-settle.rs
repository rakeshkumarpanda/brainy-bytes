// 8.14 The low level design round
// Assignment: Settle the debts of a group. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 practice-settle.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
// an expense is (payer, cents, people), a payment is (from, to, cents)
fn settle(expenses: &[(&'static str, i32, &[&'static str])]) -> Vec<(&'static str, &'static str, i32)> {
    // your code here
    vec![("", "", 0)]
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
    match std::panic::catch_unwind(|| format!("{:?}", settle(&[("Ana", 9000, &["Ana", "Ben", "Cem"])]))) {
        Ok(text) => report(r#"settle(&[("Ana", 9000, &["Ana", "Ben", "Cem"])])"#, &text, r#"[("Ben", "Ana", 3000), ("Cem", "Ana", 3000)]"#),
        Err(_) => report(r#"settle(&[("Ana", 9000, &["Ana", "Ben", "Cem"])])"#, "a panic", r#"[("Ben", "Ana", 3000), ("Cem", "Ana", 3000)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", settle(&[("Ana", 1000, &["Ana", "Ben", "Cem"]), ("Ben", 100, &["Cem"])]))) {
        Ok(text) => report(r#"settle(&[("Ana", 1000, &["Ana", "Ben", "Cem"]), ("Ben", 100, &["Cem"])])"#, &text, r#"[("Cem", "Ana", 433), ("Ben", "Ana", 233)]"#),
        Err(_) => report(r#"settle(&[("Ana", 1000, &["Ana", "Ben", "Cem"]), ("Ben", 100, &["Cem"])])"#, "a panic", r#"[("Cem", "Ana", 433), ("Ben", "Ana", 233)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", settle(&[("Ana", 500, &["Ben"]), ("Ben", 500, &["Ana"])]))) {
        Ok(text) => report(r#"settle(&[("Ana", 500, &["Ben"]), ("Ben", 500, &["Ana"])])"#, &text, r#"[]"#),
        Err(_) => report(r#"settle(&[("Ana", 500, &["Ben"]), ("Ben", 500, &["Ana"])])"#, "a panic", r#"[]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", settle(&[("Ana", 500, &["Ben"]), ("Ben", 500, &["Cem"])]))) {
        Ok(text) => report(r#"settle(&[("Ana", 500, &["Ben"]), ("Ben", 500, &["Cem"])])"#, &text, r#"[("Cem", "Ana", 500)]"#),
        Err(_) => report(r#"settle(&[("Ana", 500, &["Ben"]), ("Ben", 500, &["Cem"])])"#, "a panic", r#"[("Cem", "Ana", 500)]"#),
    }
}
