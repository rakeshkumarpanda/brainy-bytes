// 8.13 Object oriented design and patterns
// Assignment: Put the wrappers on in the given order. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-wrappers.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::cell::{Cell, RefCell};
use std::collections::HashMap;

struct NoAnswer;
type Service<'a> = Box<dyn FnMut(&str) -> Result<String, NoAnswer> + 'a>;

// The log is a RefCell, so that a wrapper can write to it while trial still holds it.
fn wrap<'a>(service: Service<'a>, names: &[&str], log: &'a RefCell<Vec<String>>) -> Service<'a> {
    // begin with the innermost wrapper
    names.iter().rev().fold(service, |mut inner, name| match *name {
        "log" => Box::new(move |key| {
            log.borrow_mut().push(key.to_string());
            inner(key)
        }),
        "cache" => {
            let mut kept: HashMap<String, String> = HashMap::new();
            Box::new(move |key| {
                if !kept.contains_key(key) {
                    kept.insert(key.to_string(), inner(key)?); // an error leaves here and is never kept
                }
                Ok(kept[key].clone())
            })
        }
        _ => Box::new(move |key| inner(key).or_else(|_| inner(key)).or_else(|_| inner(key))),
    })
}

fn trial(names: &[&str], failures: u32, keys: &[&str]) -> (Vec<String>, Vec<String>, u32) {
    let (calls, log) = (Cell::new(0), RefCell::new(vec![]));
    let service = Box::new(|key: &str| {
        calls.set(calls.get() + 1);
        if calls.get() <= failures { Err(NoAnswer) } else { Ok(key.to_uppercase()) }
    });
    let mut f = wrap(service, names, &log);
    let answers = keys.iter().map(|key| f(key).unwrap_or("error".to_string())).collect();
    drop(f);
    (answers, log.take(), calls.get())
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
    match std::panic::catch_unwind(|| format!("{:?}", trial(&["log", "cache", "retry"], 2, &["a", "a", "b"]))) {
        Ok(text) => report(r#"trial(&["log", "cache", "retry"], 2, &["a", "a", "b"])"#, &text, r#"(["A", "A", "B"], ["a", "a", "b"], 4)"#),
        Err(_) => report(r#"trial(&["log", "cache", "retry"], 2, &["a", "a", "b"])"#, "a panic", r#"(["A", "A", "B"], ["a", "a", "b"], 4)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", trial(&["cache", "retry", "log"], 2, &["a", "a", "b"]))) {
        Ok(text) => report(r#"trial(&["cache", "retry", "log"], 2, &["a", "a", "b"])"#, &text, r#"(["A", "A", "B"], ["a", "a", "a", "b"], 4)"#),
        Err(_) => report(r#"trial(&["cache", "retry", "log"], 2, &["a", "a", "b"])"#, "a panic", r#"(["A", "A", "B"], ["a", "a", "a", "b"], 4)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", trial(&["cache", "log"], 1, &["a", "a", "a"]))) {
        Ok(text) => report(r#"trial(&["cache", "log"], 1, &["a", "a", "a"])"#, &text, r#"(["error", "A", "A"], ["a", "a"], 2)"#),
        Err(_) => report(r#"trial(&["cache", "log"], 1, &["a", "a", "a"])"#, "a panic", r#"(["error", "A", "A"], ["a", "a"], 2)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", trial(&["retry"], 5, &["a", "a"]))) {
        Ok(text) => report(r#"trial(&["retry"], 5, &["a", "a"])"#, &text, r#"(["error", "A"], [], 6)"#),
        Err(_) => report(r#"trial(&["retry"], 5, &["a", "a"])"#, "a panic", r#"(["error", "A"], [], 6)"#),
    }
}
