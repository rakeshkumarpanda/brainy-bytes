// 5.3 Sagas, durable execution, event sourcing and CQRS
// Assignment: A saga that reports every call. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-saga.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
/// A step is a tuple of the name, ok and the tries of its undo. None means that there is no undo.
type Step = (&'static str, bool, Option<usize>);

fn saga(steps: &[Step]) -> Vec<String> {
    let mut calls = vec![];
    for (i, &(name, ok, _)) in steps.iter().enumerate() {
        calls.push(format!("do {name}"));
        if ok {
            continue;
        }
        for &(old, _, tries) in steps[..i].iter().rev() {
            match tries {
                Some(times) => calls.extend(vec![format!("undo {old}"); times]),
                None => calls.push(format!("person {old}")),
            }
        }
        return calls;
    }
    calls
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
    match std::panic::catch_unwind(|| format!("{:?}", saga(&[("flight", true, Some(1)), ("hotel", true, Some(1))]))) {
        Ok(text) => report(r#"saga(&[("flight", true, Some(1)), ("hotel", true, Some(1))])"#, &text, r#"["do flight", "do hotel"]"#),
        Err(_) => report(r#"saga(&[("flight", true, Some(1)), ("hotel", true, Some(1))])"#, "a panic", r#"["do flight", "do hotel"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", saga(&[("flight", true, Some(1)), ("hotel", true, Some(2)), ("car", false, Some(1))]))) {
        Ok(text) => report(r#"saga(&[("flight", true, Some(1)), ("hotel", true, Some(2)), ("car", false, Some(1))])"#, &text, r#"["do flight", "do hotel", "do car", "undo hotel", "undo hotel", "undo flight"]"#),
        Err(_) => report(r#"saga(&[("flight", true, Some(1)), ("hotel", true, Some(2)), ("car", false, Some(1))])"#, "a panic", r#"["do flight", "do hotel", "do car", "undo hotel", "undo hotel", "undo flight"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", saga(&[("mail", true, None), ("car", false, Some(1))]))) {
        Ok(text) => report(r#"saga(&[("mail", true, None), ("car", false, Some(1))])"#, &text, r#"["do mail", "do car", "person mail"]"#),
        Err(_) => report(r#"saga(&[("mail", true, None), ("car", false, Some(1))])"#, "a panic", r#"["do mail", "do car", "person mail"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", saga(&[("flight", false, Some(3)), ("hotel", true, Some(1))]))) {
        Ok(text) => report(r#"saga(&[("flight", false, Some(3)), ("hotel", true, Some(1))])"#, &text, r#"["do flight"]"#),
        Err(_) => report(r#"saga(&[("flight", false, Some(3)), ("hotel", true, Some(1))])"#, "a panic", r#"["do flight"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", saga(&[]))) {
        Ok(text) => report(r#"saga(&[])"#, &text, r#"[]"#),
        Err(_) => report(r#"saga(&[])"#, "a panic", r#"[]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", saga(&[("a", true, Some(1)), ("b", true, None), ("c", true, Some(1)), ("d", false, None)]))) {
        Ok(text) => report(r#"saga(&[("a", true, Some(1)), ("b", true, None), ("c", true, Some(1)), ("d", false, None)])"#, &text, r#"["do a", "do b", "do c", "do d", "undo c", "person b", "undo a"]"#),
        Err(_) => report(r#"saga(&[("a", true, Some(1)), ("b", true, None), ("c", true, Some(1)), ("d", false, None)])"#, "a panic", r#"["do a", "do b", "do c", "do d", "undo c", "person b", "undo a"]"#),
    }
}
