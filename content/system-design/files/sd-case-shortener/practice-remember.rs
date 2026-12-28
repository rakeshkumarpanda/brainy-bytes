// 8.1 URL shortener and pastebin
// Assignment: May the browser remember it?. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 practice-remember.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn keep(status: u16, cache_control: &str) -> Option<u32> {
    // your code here. Some(90) means 90 seconds, None means no limit
    Some(0)
}

// The tests print a number as itself and None as null. You do not have to change this.
fn show(seconds: Option<u32>) -> String {
    seconds.map_or("null".to_string(), |n| n.to_string())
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
    match std::panic::catch_unwind(|| format!("{:?}", show(keep(301, "")))) {
        Ok(text) => report(r#"show(keep(301, ""))"#, &text, r#""null""#),
        Err(_) => report(r#"show(keep(301, ""))"#, "a panic", r#""null""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(keep(302, "")))) {
        Ok(text) => report(r#"show(keep(302, ""))"#, &text, r#""0""#),
        Err(_) => report(r#"show(keep(302, ""))"#, "a panic", r#""0""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(keep(302, "private, max-age=90")))) {
        Ok(text) => report(r#"show(keep(302, "private, max-age=90"))"#, &text, r#""90""#),
        Err(_) => report(r#"show(keep(302, "private, max-age=90"))"#, "a panic", r#""90""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(keep(301, "no-store")))) {
        Ok(text) => report(r#"show(keep(301, "no-store"))"#, &text, r#""0""#),
        Err(_) => report(r#"show(keep(301, "no-store"))"#, "a panic", r#""0""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(keep(308, "max-age=0")))) {
        Ok(text) => report(r#"show(keep(308, "max-age=0"))"#, &text, r#""0""#),
        Err(_) => report(r#"show(keep(308, "max-age=0"))"#, "a panic", r#""0""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(keep(301, "Public, Max-Age=60")))) {
        Ok(text) => report(r#"show(keep(301, "Public, Max-Age=60"))"#, &text, r#""60""#),
        Err(_) => report(r#"show(keep(301, "Public, Max-Age=60"))"#, "a panic", r#""60""#),
    }
}
