// 8.6 Design ticket booking and flash sales
// Assignment: Holds that end by themselves. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-seats.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
enum Seat<'a> {
    Free,
    Held { holder: &'a str, until: u32 },
    Sold,
}

/// Each event is (minute, kind, who).
fn seats(events: &[(u32, &str, &str)], length: u32) -> Vec<bool> {
    let mut seat = Seat::Free;
    let mut answers = Vec::new();
    for &(minute, kind, who) in events {
        let next = match (kind, &seat) {
            ("hold", Seat::Free) => Some(Seat::Held { holder: who, until: minute + length }),
            ("hold", Seat::Held { until, .. }) if minute >= *until => Some(Seat::Held { holder: who, until: minute + length }),
            ("pay", Seat::Held { holder, until }) if *holder == who && minute < *until => Some(Seat::Sold),
            _ => None,
        };
        answers.push(next.is_some());
        if let Some(next) = next {
            seat = next;
        }
    }
    answers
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
    match std::panic::catch_unwind(|| format!("{:?}", seats(&[(0, "hold", "A"), (5, "hold", "B"), (8, "pay", "A"), (20, "hold", "B")], 10))) {
        Ok(text) => report(r#"seats(&[(0, "hold", "A"), (5, "hold", "B"), (8, "pay", "A"), (20, "hold", "B")], 10)"#, &text, r#"[true, false, true, false]"#),
        Err(_) => report(r#"seats(&[(0, "hold", "A"), (5, "hold", "B"), (8, "pay", "A"), (20, "hold", "B")], 10)"#, "a panic", r#"[true, false, true, false]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", seats(&[(0, "hold", "A"), (10, "hold", "B"), (12, "pay", "A"), (13, "pay", "B")], 10))) {
        Ok(text) => report(r#"seats(&[(0, "hold", "A"), (10, "hold", "B"), (12, "pay", "A"), (13, "pay", "B")], 10)"#, &text, r#"[true, true, false, true]"#),
        Err(_) => report(r#"seats(&[(0, "hold", "A"), (10, "hold", "B"), (12, "pay", "A"), (13, "pay", "B")], 10)"#, "a panic", r#"[true, true, false, true]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", seats(&[(0, "hold", "A"), (12, "pay", "A")], 10))) {
        Ok(text) => report(r#"seats(&[(0, "hold", "A"), (12, "pay", "A")], 10)"#, &text, r#"[true, false]"#),
        Err(_) => report(r#"seats(&[(0, "hold", "A"), (12, "pay", "A")], 10)"#, "a panic", r#"[true, false]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", seats(&[], 10))) {
        Ok(text) => report(r#"seats(&[], 10)"#, &text, r#"[]"#),
        Err(_) => report(r#"seats(&[], 10)"#, "a panic", r#"[]"#),
    }
}
