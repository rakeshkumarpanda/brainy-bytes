// 8.5 Design nearby search and ride hailing
// Assignment: A trip that refuses nonsense. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 practice-trip.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn trip(messages: &[&str]) -> (&'static str, u32) {
    let (mut state, mut refused) = ("asked", 0);
    // your code here
    (state, refused)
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
    match std::panic::catch_unwind(|| format!("{:?}", trip(&["offer", "accept", "arrive", "start", "finish"]))) {
        Ok(text) => report(r#"trip(&["offer", "accept", "arrive", "start", "finish"])"#, &text, r#"("finished", 0)"#),
        Err(_) => report(r#"trip(&["offer", "accept", "arrive", "start", "finish"])"#, "a panic", r#"("finished", 0)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", trip(&["offer", "cancel", "accept"]))) {
        Ok(text) => report(r#"trip(&["offer", "cancel", "accept"])"#, &text, r#"("cancelled", 1)"#),
        Err(_) => report(r#"trip(&["offer", "cancel", "accept"])"#, "a panic", r#"("cancelled", 1)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", trip(&["offer", "timeout", "accept", "offer", "accept", "accept"]))) {
        Ok(text) => report(r#"trip(&["offer", "timeout", "accept", "offer", "accept", "accept"])"#, &text, r#"("accepted", 2)"#),
        Err(_) => report(r#"trip(&["offer", "timeout", "accept", "offer", "accept", "accept"])"#, "a panic", r#"("accepted", 2)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", trip(&["offer", "accept", "arrive", "start", "cancel"]))) {
        Ok(text) => report(r#"trip(&["offer", "accept", "arrive", "start", "cancel"])"#, &text, r#"("driving", 1)"#),
        Err(_) => report(r#"trip(&["offer", "accept", "arrive", "start", "cancel"])"#, "a panic", r#"("driving", 1)"#),
    }
}
