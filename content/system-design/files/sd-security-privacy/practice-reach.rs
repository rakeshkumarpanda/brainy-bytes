// 7.8 Security and privacy architecture
// Assignment: What can a stolen part reach. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 practice-reach.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::HashMap;

type Rights = HashMap<&'static str, Vec<&'static str>>;

fn reach(rights: &Rights, start: &str) -> Vec<&'static str> {
    // your code here
    vec!["?"]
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
    match std::panic::catch_unwind(|| format!("{:?}", reach(&HashMap::from([("web", vec!["orders"]), ("orders", vec!["db", "queue"]), ("queue", vec![]), ("db", vec![]), ("salaries", vec!["db"])]), "web"))) {
        Ok(text) => report(r#"reach(&HashMap::from([("web", vec!["orders"]), ("orders", vec!["db", "queue"]), ("queue", vec![]), ("db", vec![]), ("salaries", vec!["db"])]), "web")"#, &text, r#"["db", "orders", "queue"]"#),
        Err(_) => report(r#"reach(&HashMap::from([("web", vec!["orders"]), ("orders", vec!["db", "queue"]), ("queue", vec![]), ("db", vec![]), ("salaries", vec!["db"])]), "web")"#, "a panic", r#"["db", "orders", "queue"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", reach(&HashMap::from([("web", vec![]), ("orders", vec!["db"]), ("db", vec![])]), "web"))) {
        Ok(text) => report(r#"reach(&HashMap::from([("web", vec![]), ("orders", vec!["db"]), ("db", vec![])]), "web")"#, &text, r#"[]"#),
        Err(_) => report(r#"reach(&HashMap::from([("web", vec![]), ("orders", vec!["db"]), ("db", vec![])]), "web")"#, "a panic", r#"[]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", reach(&HashMap::from([("a", vec!["b"]), ("b", vec!["c"]), ("c", vec!["a"])]), "a"))) {
        Ok(text) => report(r#"reach(&HashMap::from([("a", vec!["b"]), ("b", vec!["c"]), ("c", vec!["a"])]), "a")"#, &text, r#"["b", "c"]"#),
        Err(_) => report(r#"reach(&HashMap::from([("a", vec!["b"]), ("b", vec!["c"]), ("c", vec!["a"])]), "a")"#, "a panic", r#"["b", "c"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", reach(&HashMap::from([("build", vec!["registry", "secrets"]), ("secrets", vec!["db", "payments"])]), "build"))) {
        Ok(text) => report(r#"reach(&HashMap::from([("build", vec!["registry", "secrets"]), ("secrets", vec!["db", "payments"])]), "build")"#, &text, r#"["db", "payments", "registry", "secrets"]"#),
        Err(_) => report(r#"reach(&HashMap::from([("build", vec!["registry", "secrets"]), ("secrets", vec!["db", "payments"])]), "build")"#, "a panic", r#"["db", "payments", "registry", "secrets"]"#),
    }
}
