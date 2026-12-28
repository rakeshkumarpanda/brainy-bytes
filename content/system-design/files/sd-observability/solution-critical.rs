// 7.1 Observability: seeing inside a running system
// Assignment: The critical path of a trace. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-critical.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::HashMap;

/// id, parent, start and end
type Span = (&'static str, Option<&'static str>, i32, i32);

fn self_times(spans: &[Span]) -> HashMap<&'static str, i32> {
    let mut own: HashMap<&str, i32> = spans.iter().map(|(id, _, start, end)| (*id, end - start)).collect();
    for (_, parent, start, end) in spans {
        if let Some(time) = parent.and_then(|parent| own.get_mut(parent)) {
            *time -= end - start;
        }
    }
    own
}

/// Writes the times as text for the tests, in the order of the spans.
fn check(spans: &[Span]) -> String {
    let own = self_times(spans);
    let time = |id| own.get(id).copied().unwrap_or_default();
    let parts: Vec<String> = spans.iter().map(|(id, ..)| format!("{id}: {}", time(id))).collect();
    format!("{{{}}}", parts.join(", "))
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
    match std::panic::catch_unwind(|| format!("{:?}", check(&[("a", None, 0, 100)]))) {
        Ok(text) => report(r#"check(&[("a", None, 0, 100)])"#, &text, r#""{a: 100}""#),
        Err(_) => report(r#"check(&[("a", None, 0, 100)])"#, "a panic", r#""{a: 100}""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", check(&[("a", None, 0, 100), ("b", Some("a"), 20, 80)]))) {
        Ok(text) => report(r#"check(&[("a", None, 0, 100), ("b", Some("a"), 20, 80)])"#, &text, r#""{a: 40, b: 60}""#),
        Err(_) => report(r#"check(&[("a", None, 0, 100), ("b", Some("a"), 20, 80)])"#, "a panic", r#""{a: 40, b: 60}""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", check(&[("g", None, 0, 260), ("o", Some("g"), 20, 250), ("s", Some("o"), 50, 90), ("p", Some("o"), 90, 250)]))) {
        Ok(text) => report(r#"check(&[("g", None, 0, 260), ("o", Some("g"), 20, 250), ("s", Some("o"), 50, 90), ("p", Some("o"), 90, 250)])"#, &text, r#""{g: 30, o: 30, s: 40, p: 160}""#),
        Err(_) => report(r#"check(&[("g", None, 0, 260), ("o", Some("g"), 20, 250), ("s", Some("o"), 50, 90), ("p", Some("o"), 90, 250)])"#, "a panic", r#""{g: 30, o: 30, s: 40, p: 160}""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", check(&[]))) {
        Ok(text) => report(r#"check(&[])"#, &text, r#""{}""#),
        Err(_) => report(r#"check(&[])"#, "a panic", r#""{}""#),
    }
}
