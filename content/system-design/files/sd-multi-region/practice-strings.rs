// 7.5 Several regions and disaster recovery
// Assignment: Pull at the hidden strings. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 practice-strings.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::{HashMap, HashSet};

fn broken_steps(
    steps: &[&'static str],
    needs: &HashMap<&str, Vec<&str>>,
    dead: &HashSet<&str>,
) -> Vec<&'static str> {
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
    match std::panic::catch_unwind(|| format!("{:?}", broken_steps(&["login", "promote", "dns"], &HashMap::from([("login", vec!["idp"]), ("idp", vec!["db-a"]), ("dns", vec!["control"])]), &HashSet::from(["db-a"])))) {
        Ok(text) => report(r#"broken_steps(&["login", "promote", "dns"], &HashMap::from([("login", vec!["idp"]), ("idp", vec!["db-a"]), ("dns", vec!["control"])]), &HashSet::from(["db-a"]))"#, &text, r#"["login"]"#),
        Err(_) => report(r#"broken_steps(&["login", "promote", "dns"], &HashMap::from([("login", vec!["idp"]), ("idp", vec!["db-a"]), ("dns", vec!["control"])]), &HashSet::from(["db-a"]))"#, "a panic", r#"["login"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", broken_steps(&["login", "promote", "dns"], &HashMap::from([("login", vec!["idp"]), ("idp", vec!["db-a"]), ("dns", vec!["control"])]), &HashSet::from(["db-a", "control"])))) {
        Ok(text) => report(r#"broken_steps(&["login", "promote", "dns"], &HashMap::from([("login", vec!["idp"]), ("idp", vec!["db-a"]), ("dns", vec!["control"])]), &HashSet::from(["db-a", "control"]))"#, &text, r#"["login", "dns"]"#),
        Err(_) => report(r#"broken_steps(&["login", "promote", "dns"], &HashMap::from([("login", vec!["idp"]), ("idp", vec!["db-a"]), ("dns", vec!["control"])]), &HashSet::from(["db-a", "control"]))"#, "a panic", r#"["login", "dns"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", broken_steps(&["a"], &HashMap::from([("a", vec!["b"]), ("b", vec!["a"])]), &HashSet::from(["c"])))) {
        Ok(text) => report(r#"broken_steps(&["a"], &HashMap::from([("a", vec!["b"]), ("b", vec!["a"])]), &HashSet::from(["c"]))"#, &text, r#"[]"#),
        Err(_) => report(r#"broken_steps(&["a"], &HashMap::from([("a", vec!["b"]), ("b", vec!["a"])]), &HashSet::from(["c"]))"#, "a panic", r#"[]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", broken_steps(&["a", "b"], &HashMap::new(), &HashSet::from(["b"])))) {
        Ok(text) => report(r#"broken_steps(&["a", "b"], &HashMap::new(), &HashSet::from(["b"]))"#, &text, r#"["b"]"#),
        Err(_) => report(r#"broken_steps(&["a", "b"], &HashMap::new(), &HashSet::from(["b"]))"#, "a panic", r#"["b"]"#),
    }
}
