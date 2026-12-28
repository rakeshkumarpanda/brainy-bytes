// 6.6 Anatomy of a production service
// Assignment: What to answer to the doctor. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-probes.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
#[derive(Default)]
struct State {
    started: bool,
    stuck: bool,
    database: bool,
    leaving: bool,
}

fn probe(kind: &str, state: State) -> u16 {
    let ok = match kind {
        "live" => !state.stuck,
        _ => state.started && !state.stuck && !state.leaving,
    };
    if ok { 200 } else { 503 }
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
    match std::panic::catch_unwind(|| format!("{:?}", probe("live", State { started: true, ..State::default() }))) {
        Ok(text) => report(r#"probe("live", State { started: true, ..State::default() })"#, &text, r#"200"#),
        Err(_) => report(r#"probe("live", State { started: true, ..State::default() })"#, "a panic", r#"200"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", probe("live", State { started: true, stuck: true, database: true, ..State::default() }))) {
        Ok(text) => report(r#"probe("live", State { started: true, stuck: true, database: true, ..State::default() })"#, &text, r#"503"#),
        Err(_) => report(r#"probe("live", State { started: true, stuck: true, database: true, ..State::default() })"#, "a panic", r#"503"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", probe("ready", State { database: true, ..State::default() }))) {
        Ok(text) => report(r#"probe("ready", State { database: true, ..State::default() })"#, &text, r#"503"#),
        Err(_) => report(r#"probe("ready", State { database: true, ..State::default() })"#, "a panic", r#"503"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", probe("ready", State { started: true, ..State::default() }))) {
        Ok(text) => report(r#"probe("ready", State { started: true, ..State::default() })"#, &text, r#"200"#),
        Err(_) => report(r#"probe("ready", State { started: true, ..State::default() })"#, "a panic", r#"200"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", probe("ready", State { started: true, database: true, leaving: true, ..State::default() }))) {
        Ok(text) => report(r#"probe("ready", State { started: true, database: true, leaving: true, ..State::default() })"#, &text, r#"503"#),
        Err(_) => report(r#"probe("ready", State { started: true, database: true, leaving: true, ..State::default() })"#, "a panic", r#"503"#),
    }
}
