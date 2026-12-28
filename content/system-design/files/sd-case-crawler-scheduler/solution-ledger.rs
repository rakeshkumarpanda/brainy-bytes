// 8.9 Design a web crawler and a job scheduler
// Assignment: Which result counts. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-ledger.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
enum What {
    Take,
    Finish,
}
use What::*;

fn ledger(events: &[(u32, What, &'static str)], lease: u32) -> (Option<&'static str>, u32) {
    let (mut holder, mut until, mut number) = (None, 0, 0);
    for (second, what, who) in events {
        match what {
            Take if holder.is_none() || *second >= until => {
                holder = Some(*who);
                until = second + lease;
                number += 1;
            }
            Finish if holder == Some(*who) => return (holder, number), // nothing changes after this
            _ => {}
        }
    }
    (None, number)
}

// The tests print Some("B") as B and None as null. You do not have to change this.
fn show((done, loans): (Option<&'static str>, u32)) -> String {
    format!("({}, {loans})", done.unwrap_or("null"))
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
    match std::panic::catch_unwind(|| format!("{:?}", show(ledger(&[(0, Take, "A"), (70, Take, "B"), (90, Finish, "B"), (95, Finish, "A")], 60)))) {
        Ok(text) => report(r#"show(ledger(&[(0, Take, "A"), (70, Take, "B"), (90, Finish, "B"), (95, Finish, "A")], 60))"#, &text, r#""(B, 2)""#),
        Err(_) => report(r#"show(ledger(&[(0, Take, "A"), (70, Take, "B"), (90, Finish, "B"), (95, Finish, "A")], 60))"#, "a panic", r#""(B, 2)""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(ledger(&[(0, Take, "A"), (30, Take, "B"), (50, Finish, "A")], 60)))) {
        Ok(text) => report(r#"show(ledger(&[(0, Take, "A"), (30, Take, "B"), (50, Finish, "A")], 60))"#, &text, r#""(A, 1)""#),
        Err(_) => report(r#"show(ledger(&[(0, Take, "A"), (30, Take, "B"), (50, Finish, "A")], 60))"#, "a panic", r#""(A, 1)""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(ledger(&[(0, Take, "A"), (60, Take, "B"), (61, Finish, "A")], 60)))) {
        Ok(text) => report(r#"show(ledger(&[(0, Take, "A"), (60, Take, "B"), (61, Finish, "A")], 60))"#, &text, r#""(null, 2)""#),
        Err(_) => report(r#"show(ledger(&[(0, Take, "A"), (60, Take, "B"), (61, Finish, "A")], 60))"#, "a panic", r#""(null, 2)""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(ledger(&[(0, Take, "A"), (80, Finish, "A")], 60)))) {
        Ok(text) => report(r#"show(ledger(&[(0, Take, "A"), (80, Finish, "A")], 60))"#, &text, r#""(A, 1)""#),
        Err(_) => report(r#"show(ledger(&[(0, Take, "A"), (80, Finish, "A")], 60))"#, "a panic", r#""(A, 1)""#),
    }
}
