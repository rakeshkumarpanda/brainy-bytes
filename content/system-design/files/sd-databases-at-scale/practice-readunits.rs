// 3.7 Databases at scale
// Assignment: A table that charges for reading. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 practice-readunits.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
/// What is left out has its default: no prefix, no limit, no condition.
#[derive(Default)]
struct Options {
    prefix: &'static str,
    newest: bool,
    limit: Option<usize>,
    strong: bool,
    filter: Option<fn(&str) -> bool>, // where is a word of the language, so the name is filter
}

#[derive(Default)]
struct Table {}

impl Table {
    fn put(&mut self, pk: &str, sk: &str, size: u32) {
        // your code here
    }

    fn query(&self, pk: &str, options: Options) -> (Vec<String>, f64) {
        // your code here
        (vec![], 0.0)
    }
}

fn demo() -> Table {
    let mut t = Table::default();
    for n in 1..10 {
        t.put("c1", &format!("ORDER#{n}"), 1000);
    }
    t.put("c1", "PROFILE", 200);
    t.put("c2", "ORDER#1", 9000);
    t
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
    match std::panic::catch_unwind(|| format!("{:?}", demo().query("c1", Options { prefix: "PROFILE", strong: true, ..Default::default() }))) {
        Ok(text) => report(r#"demo().query("c1", Options { prefix: "PROFILE", strong: true, ..Default::default() })"#, &text, r#"(["PROFILE"], 1.0)"#),
        Err(_) => report(r#"demo().query("c1", Options { prefix: "PROFILE", strong: true, ..Default::default() })"#, "a panic", r#"(["PROFILE"], 1.0)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", demo().query("c1", Options { prefix: "ORDER#", newest: true, limit: Some(3), ..Default::default() }))) {
        Ok(text) => report(r#"demo().query("c1", Options { prefix: "ORDER#", newest: true, limit: Some(3), ..Default::default() })"#, &text, r#"(["ORDER#9", "ORDER#8", "ORDER#7"], 0.5)"#),
        Err(_) => report(r#"demo().query("c1", Options { prefix: "ORDER#", newest: true, limit: Some(3), ..Default::default() })"#, "a panic", r#"(["ORDER#9", "ORDER#8", "ORDER#7"], 0.5)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", demo().query("c1", Options { prefix: "ORDER#", strong: true, ..Default::default() }).1)) {
        Ok(text) => report(r#"demo().query("c1", Options { prefix: "ORDER#", strong: true, ..Default::default() }).1"#, &text, r#"3.0"#),
        Err(_) => report(r#"demo().query("c1", Options { prefix: "ORDER#", strong: true, ..Default::default() }).1"#, "a panic", r#"3.0"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", demo().query("c1", Options { prefix: "ORDER#", strong: true, filter: Some(|sk| sk.ends_with('4')), ..Default::default() }))) {
        Ok(text) => report(r#"demo().query("c1", Options { prefix: "ORDER#", strong: true, filter: Some(|sk| sk.ends_with('4')), ..Default::default() })"#, &text, r#"(["ORDER#4"], 3.0)"#),
        Err(_) => report(r#"demo().query("c1", Options { prefix: "ORDER#", strong: true, filter: Some(|sk| sk.ends_with('4')), ..Default::default() })"#, "a panic", r#"(["ORDER#4"], 3.0)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", demo().query("c2", Options { strong: false, ..Default::default() }))) {
        Ok(text) => report(r#"demo().query("c2", Options { strong: false, ..Default::default() })"#, &text, r#"(["ORDER#1"], 1.5)"#),
        Err(_) => report(r#"demo().query("c2", Options { strong: false, ..Default::default() })"#, "a panic", r#"(["ORDER#1"], 1.5)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", demo().query("nobody", Options { strong: true, ..Default::default() }))) {
        Ok(text) => report(r#"demo().query("nobody", Options { strong: true, ..Default::default() })"#, &text, r#"([], 1.0)"#),
        Err(_) => report(r#"demo().query("nobody", Options { strong: true, ..Default::default() })"#, "a panic", r#"([], 1.0)"#),
    }
}
