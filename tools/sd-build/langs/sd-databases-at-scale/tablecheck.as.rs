//== starter
struct Table {
    name: &'static str,
    rows: u64,
    dead: u64,
    age: u64,
    scale: Option<f64>, // None means 0.2
}

fn in_danger(tables: &[Table], oldest_tx_minutes: u32) -> Vec<String> {
    // your code here
    vec![]
}
//== solution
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
//== tests
in_danger(&[Table { name: "a", rows: 1000, dead: 250, age: 5, scale: None }], 0)
in_danger(&[Table { name: "a", rows: 1000, dead: 251, age: 5, scale: None }], 0)
in_danger(&[Table { name: "a", rows: 10, dead: 40, age: 5, scale: None }], 90)
in_danger(&[Table { name: "big", rows: 1_000_000, dead: 20_000, age: 600_000_000, scale: Some(0.01) }], 5)
in_danger(&[Table { name: "x", rows: 100, dead: 0, age: 500_000_001, scale: None }], 90)
