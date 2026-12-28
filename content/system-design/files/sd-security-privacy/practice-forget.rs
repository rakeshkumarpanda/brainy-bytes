// 7.8 Security and privacy architecture
// Assignment: Plan the deletion of one person. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 practice-forget.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
type Name = &'static str;

/// Each place has a name, and says whether it can be changed and whether it is encrypted.
fn plan(places: &[(Name, bool, bool)], key_backup_days: u32) -> (Vec<(Name, Name)>, u32) {
    // your code here
    (vec![], 99)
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
    match std::panic::catch_unwind(|| format!("{:?}", plan(&[("database", true, true), ("event log", false, true), ("search", true, false), ("old archive", false, false)], 7))) {
        Ok(text) => report(r#"plan(&[("database", true, true), ("event log", false, true), ("search", true, false), ("old archive", false, false)], 7)"#, &text, r#"([("database", "delete"), ("event log", "shred"), ("search", "delete"), ("old archive", "wait")], 7)"#),
        Err(_) => report(r#"plan(&[("database", true, true), ("event log", false, true), ("search", true, false), ("old archive", false, false)], 7)"#, "a panic", r#"([("database", "delete"), ("event log", "shred"), ("search", "delete"), ("old archive", "wait")], 7)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", plan(&[("database", true, false)], 7))) {
        Ok(text) => report(r#"plan(&[("database", true, false)], 7)"#, &text, r#"([("database", "delete")], 0)"#),
        Err(_) => report(r#"plan(&[("database", true, false)], 7)"#, "a panic", r#"([("database", "delete")], 0)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", plan(&[], 7))) {
        Ok(text) => report(r#"plan(&[], 7)"#, &text, r#"([], 0)"#),
        Err(_) => report(r#"plan(&[], 7)"#, "a panic", r#"([], 0)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", plan(&[("backup", false, true)], 0))) {
        Ok(text) => report(r#"plan(&[("backup", false, true)], 0)"#, &text, r#"([("backup", "shred")], 0)"#),
        Err(_) => report(r#"plan(&[("backup", false, true)], 0)"#, "a panic", r#"([("backup", "shred")], 0)"#),
    }
}
