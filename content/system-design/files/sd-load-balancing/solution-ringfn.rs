// 2.1 Load balancers, proxies and gateways
// Assignment: Find the server on the ring. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-ringfn.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn owner(ring: &[(u32, &'static str)], position: u32) -> Option<&'static str> {
    let mut ring = ring.to_vec();
    ring.sort();
    let i = ring.partition_point(|&(at, _)| at < position); // how many points lie before the position
    let (_, server) = ring.get(i).or(ring.first())?; // none is left: over the top of the ring
    Some(server)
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
    match std::panic::catch_unwind(|| format!("{:?}", owner(&[(50, "A"), (150, "B"), (300, "C")], 60).unwrap_or("None"))) {
        Ok(text) => report(r#"owner(&[(50, "A"), (150, "B"), (300, "C")], 60).unwrap_or("None")"#, &text, r#""B""#),
        Err(_) => report(r#"owner(&[(50, "A"), (150, "B"), (300, "C")], 60).unwrap_or("None")"#, "a panic", r#""B""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", owner(&[(300, "C"), (50, "A"), (150, "B")], 150).unwrap_or("None"))) {
        Ok(text) => report(r#"owner(&[(300, "C"), (50, "A"), (150, "B")], 150).unwrap_or("None")"#, &text, r#""B""#),
        Err(_) => report(r#"owner(&[(300, "C"), (50, "A"), (150, "B")], 150).unwrap_or("None")"#, "a panic", r#""B""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", owner(&[(50, "A"), (150, "B"), (300, "C")], 310).unwrap_or("None"))) {
        Ok(text) => report(r#"owner(&[(50, "A"), (150, "B"), (300, "C")], 310).unwrap_or("None")"#, &text, r#""A""#),
        Err(_) => report(r#"owner(&[(50, "A"), (150, "B"), (300, "C")], 310).unwrap_or("None")"#, "a panic", r#""A""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", owner(&[], 5).unwrap_or("None"))) {
        Ok(text) => report(r#"owner(&[], 5).unwrap_or("None")"#, &text, r#""None""#),
        Err(_) => report(r#"owner(&[], 5).unwrap_or("None")"#, "a panic", r#""None""#),
    }
}
