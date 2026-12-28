// 1.2 Networking that changes designs
// Assignment: Time to first byte. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-ttfbfn.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn ttfb(stack: &str, rtt: u32, server_ms: u32) -> u32 {
    let handshake = match stack {
        "tls12" => 3,
        "tls13" => 2,
        "quic" => 1,
        _ => 0,
    };
    (handshake + 1) * rtt + server_ms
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
    match std::panic::catch_unwind(|| format!("{:?}", ttfb("tls12", 100, 20))) {
        Ok(text) => report(r#"ttfb("tls12", 100, 20)"#, &text, r#"420"#),
        Err(_) => report(r#"ttfb("tls12", 100, 20)"#, "a panic", r#"420"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", ttfb("tls13", 80, 20))) {
        Ok(text) => report(r#"ttfb("tls13", 80, 20)"#, &text, r#"260"#),
        Err(_) => report(r#"ttfb("tls13", 80, 20)"#, "a panic", r#"260"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", ttfb("quic", 50, 0))) {
        Ok(text) => report(r#"ttfb("quic", 50, 0)"#, &text, r#"100"#),
        Err(_) => report(r#"ttfb("quic", 50, 0)"#, "a panic", r#"100"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", ttfb("0rtt", 80, 20))) {
        Ok(text) => report(r#"ttfb("0rtt", 80, 20)"#, &text, r#"100"#),
        Err(_) => report(r#"ttfb("0rtt", 80, 20)"#, "a panic", r#"100"#),
    }
}
