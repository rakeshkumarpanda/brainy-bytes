// 3.6 Partitioning and sharding
// Assignment: A hash ring with weights. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-ringweights.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
/// The check number CRC-32, then the remainder by 1000.
fn place(text: &str) -> u32 {
    let mut crc = !0u32;
    for byte in text.bytes() {
        crc ^= u32::from(byte);
        for _ in 0..8 {
            crc = if crc & 1 == 1 { (crc >> 1) ^ 0xedb8_8320 } else { crc >> 1 };
        }
    }
    !crc % 1000
}

/// The tests use this to print the machines in order.
fn sorted(mut names: Vec<&'static str>) -> Vec<&'static str> {
    names.sort();
    names
}

fn build(weights: &[(&'static str, u32)]) -> Vec<(u32, &'static str)> {
    let points = |&(machine, n): &(&'static str, u32)| (0..n).map(move |i| (place(&format!("{machine}-{i}")), machine));
    let mut ring: Vec<_> = weights.iter().flat_map(points).collect();
    ring.sort();
    ring
}

fn owners(ring: &[(u32, &'static str)], key: &str, copies: usize) -> Vec<&'static str> {
    let start = ring.partition_point(|(p, _)| *p < place(key));
    let mut found = vec![];
    for (_, machine) in ring[start..].iter().chain(&ring[..start]) {
        if found.len() < copies && !found.contains(machine) {
            found.push(*machine);
        }
    }
    found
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
    match std::panic::catch_unwind(|| format!("{:?}", build(&[("a", 3), ("b", 5)]).len())) {
        Ok(text) => report(r#"build(&[("a", 3), ("b", 5)]).len()"#, &text, r#"8"#),
        Err(_) => report(r#"build(&[("a", 3), ("b", 5)]).len()"#, "a panic", r#"8"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", build(&[("a", 2), ("b", 1)]).is_sorted())) {
        Ok(text) => report(r#"build(&[("a", 2), ("b", 1)]).is_sorted()"#, &text, r#"true"#),
        Err(_) => report(r#"build(&[("a", 2), ("b", 1)]).is_sorted()"#, "a panic", r#"true"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", owners(&[(100, "a"), (400, "b"), (900, "c")], "x", 1) == [if place("x") <= 100 || place("x") > 900 { "a" } else if place("x") <= 400 { "b" } else { "c" }])) {
        Ok(text) => report(r#"owners(&[(100, "a"), (400, "b"), (900, "c")], "x", 1) == [if place("x") <= 100 || place("x") > 900 { "a" } else if place("x") <= 400 { "b" } else { "c" }]"#, &text, r#"true"#),
        Err(_) => report(r#"owners(&[(100, "a"), (400, "b"), (900, "c")], "x", 1) == [if place("x") <= 100 || place("x") > 900 { "a" } else if place("x") <= 400 { "b" } else { "c" }]"#, "a panic", r#"true"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", sorted(owners(&build(&[("a", 4), ("b", 4), ("c", 4)]), "user", 3)))) {
        Ok(text) => report(r#"sorted(owners(&build(&[("a", 4), ("b", 4), ("c", 4)]), "user", 3))"#, &text, r#"["a", "b", "c"]"#),
        Err(_) => report(r#"sorted(owners(&build(&[("a", 4), ("b", 4), ("c", 4)]), "user", 3))"#, "a panic", r#"["a", "b", "c"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", sorted(owners(&build(&[("a", 4), ("b", 4)]), "user", 3)))) {
        Ok(text) => report(r#"sorted(owners(&build(&[("a", 4), ("b", 4)]), "user", 3))"#, &text, r#"["a", "b"]"#),
        Err(_) => report(r#"sorted(owners(&build(&[("a", 4), ("b", 4)]), "user", 3))"#, "a panic", r#"["a", "b"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", owners(&[(place("k"), "here"), (999, "last")], "k", 1))) {
        Ok(text) => report(r#"owners(&[(place("k"), "here"), (999, "last")], "k", 1)"#, &text, r#"["here"]"#),
        Err(_) => report(r#"owners(&[(place("k"), "here"), (999, "last")], "k", 1)"#, "a panic", r#"["here"]"#),
    }
}
