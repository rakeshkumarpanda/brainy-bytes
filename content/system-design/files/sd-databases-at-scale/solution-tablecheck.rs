// 3.7 Databases at scale
// Assignment: Which tables are in danger. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-tablecheck.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
struct Table {
    name: &'static str,
    rows: u64,
    dead: u64,
    age: u64,
    scale: Option<f64>, // None means 0.2
}

fn in_danger(tables: &[Table], oldest_tx_minutes: u32) -> Vec<String> {
    let mut out = vec![];
    let mut dirty = false;
    for t in tables {
        let due = t.dead as f64 > 50.0 + t.scale.unwrap_or(0.2) * t.rows as f64;
        let bloated = t.dead > t.rows;
        dirty |= due || bloated;
        if due {
            out.push(format!("{}: vacuum due", t.name));
        }
        if bloated {
            out.push(format!("{}: bloated", t.name));
        }
        if t.age > 500_000_000 {
            out.push(format!("{}: freeze now", t.name));
        }
    }
    if dirty && oldest_tx_minutes > 30 {
        out.push("close the old transaction first".to_string());
    }
    out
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
    match std::panic::catch_unwind(|| format!("{:?}", in_danger(&[Table { name: "a", rows: 1000, dead: 250, age: 5, scale: None }], 0))) {
        Ok(text) => report(r#"in_danger(&[Table { name: "a", rows: 1000, dead: 250, age: 5, scale: None }], 0)"#, &text, r#"[]"#),
        Err(_) => report(r#"in_danger(&[Table { name: "a", rows: 1000, dead: 250, age: 5, scale: None }], 0)"#, "a panic", r#"[]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", in_danger(&[Table { name: "a", rows: 1000, dead: 251, age: 5, scale: None }], 0))) {
        Ok(text) => report(r#"in_danger(&[Table { name: "a", rows: 1000, dead: 251, age: 5, scale: None }], 0)"#, &text, r#"["a: vacuum due"]"#),
        Err(_) => report(r#"in_danger(&[Table { name: "a", rows: 1000, dead: 251, age: 5, scale: None }], 0)"#, "a panic", r#"["a: vacuum due"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", in_danger(&[Table { name: "a", rows: 10, dead: 40, age: 5, scale: None }], 90))) {
        Ok(text) => report(r#"in_danger(&[Table { name: "a", rows: 10, dead: 40, age: 5, scale: None }], 90)"#, &text, r#"["a: bloated", "close the old transaction first"]"#),
        Err(_) => report(r#"in_danger(&[Table { name: "a", rows: 10, dead: 40, age: 5, scale: None }], 90)"#, "a panic", r#"["a: bloated", "close the old transaction first"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", in_danger(&[Table { name: "big", rows: 1_000_000, dead: 20_000, age: 600_000_000, scale: Some(0.01) }], 5))) {
        Ok(text) => report(r#"in_danger(&[Table { name: "big", rows: 1_000_000, dead: 20_000, age: 600_000_000, scale: Some(0.01) }], 5)"#, &text, r#"["big: vacuum due", "big: freeze now"]"#),
        Err(_) => report(r#"in_danger(&[Table { name: "big", rows: 1_000_000, dead: 20_000, age: 600_000_000, scale: Some(0.01) }], 5)"#, "a panic", r#"["big: vacuum due", "big: freeze now"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", in_danger(&[Table { name: "x", rows: 100, dead: 0, age: 500_000_001, scale: None }], 90))) {
        Ok(text) => report(r#"in_danger(&[Table { name: "x", rows: 100, dead: 0, age: 500_000_001, scale: None }], 90)"#, &text, r#"["x: freeze now"]"#),
        Err(_) => report(r#"in_danger(&[Table { name: "x", rows: 100, dead: 0, age: 500_000_001, scale: None }], 90)"#, "a panic", r#"["x: freeze now"]"#),
    }
}
