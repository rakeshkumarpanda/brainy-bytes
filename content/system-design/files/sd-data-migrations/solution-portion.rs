// 7.4 Changing data while the system runs
// Assignment: One portion of a backfill. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-portion.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
struct Row {
    id: u32,
    name: &'static str,
    full: Option<&'static str>,
}

/// The tests use this short way to write a row.
fn row(id: u32, name: &'static str, full: Option<&'static str>) -> Row {
    Row { id, name, full }
}

/// The tests print the two results with this.
fn show((filled, last): (usize, Option<u32>)) -> (usize, String) {
    (filled, last.map_or("None".to_string(), |id| id.to_string()))
}

fn portion(rows: &mut [Row], last: u32, size: usize) -> (usize, Option<u32>) {
    let (mut filled, mut bookmark) = (0, None);
    for row in rows.iter_mut().filter(|row| row.id > last).take(size) {
        if row.full.is_none() {
            row.full = Some(row.name);
            filled += 1;
        }
        bookmark = Some(row.id);
    }
    (filled, bookmark)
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
    match std::panic::catch_unwind(|| format!("{:?}", show(portion(&mut [row(1, "a", None), row(4, "b", None), row(9, "c", None)], 0, 2)))) {
        Ok(text) => report(r#"show(portion(&mut [row(1, "a", None), row(4, "b", None), row(9, "c", None)], 0, 2))"#, &text, r#"(2, "4")"#),
        Err(_) => report(r#"show(portion(&mut [row(1, "a", None), row(4, "b", None), row(9, "c", None)], 0, 2))"#, "a panic", r#"(2, "4")"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(portion(&mut [row(1, "a", Some("A new")), row(4, "b", None)], 0, 2)))) {
        Ok(text) => report(r#"show(portion(&mut [row(1, "a", Some("A new")), row(4, "b", None)], 0, 2))"#, &text, r#"(1, "4")"#),
        Err(_) => report(r#"show(portion(&mut [row(1, "a", Some("A new")), row(4, "b", None)], 0, 2))"#, "a panic", r#"(1, "4")"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(portion(&mut [row(1, "a", Some("x")), row(4, "b", Some("y")), row(9, "c", None)], 0, 2)))) {
        Ok(text) => report(r#"show(portion(&mut [row(1, "a", Some("x")), row(4, "b", Some("y")), row(9, "c", None)], 0, 2))"#, &text, r#"(0, "4")"#),
        Err(_) => report(r#"show(portion(&mut [row(1, "a", Some("x")), row(4, "b", Some("y")), row(9, "c", None)], 0, 2))"#, "a panic", r#"(0, "4")"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(portion(&mut [row(1, "a", None)], 1, 2)))) {
        Ok(text) => report(r#"show(portion(&mut [row(1, "a", None)], 1, 2))"#, &text, r#"(0, "None")"#),
        Err(_) => report(r#"show(portion(&mut [row(1, "a", None)], 1, 2))"#, "a panic", r#"(0, "None")"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", (|mut t: [Row; 1]| (show(portion(&mut t, 0, 5)), t[0].full.unwrap_or("None")))([row(3, "old", Some("Asha"))]))) {
        Ok(text) => report(r#"(|mut t: [Row; 1]| (show(portion(&mut t, 0, 5)), t[0].full.unwrap_or("None")))([row(3, "old", Some("Asha"))])"#, &text, r#"((0, "3"), "Asha")"#),
        Err(_) => report(r#"(|mut t: [Row; 1]| (show(portion(&mut t, 0, 5)), t[0].full.unwrap_or("None")))([row(3, "old", Some("Asha"))])"#, "a panic", r#"((0, "3"), "Asha")"#),
    }
}
