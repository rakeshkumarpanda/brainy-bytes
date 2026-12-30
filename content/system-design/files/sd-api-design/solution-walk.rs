// 6.1 API design: REST, GraphQL, gRPC and webhooks
// Assignment: Walk through pages that have ties. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-walk.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::{cmp::Reverse, fmt};

type Row = (u32, u32); // the second and the id

/// The rows of this page and the cursor for the next one. The tests print it as a pair.
struct Page {
    rows: Vec<Row>,
    next: Option<Row>,
}

impl fmt::Debug for Page {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        let next = self.next.map_or("None".to_string(), |row| format!("{row:?}"));
        write!(f, "({:?}, {next})", self.rows)
    }
}

fn page(rows: &[Row], size: usize, cursor: Option<Row>) -> Page {
    // tuples are compared from left to right
    let mut behind: Vec<Row> = rows.iter().copied().filter(|row| cursor.is_none_or(|last| *row < last)).collect();
    behind.sort_by_key(|row| Reverse(*row));
    let more = behind.len() > size;
    behind.truncate(size);
    let next = if more { behind.last().copied() } else { None };
    Page { rows: behind, next }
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
    match std::panic::catch_unwind(|| format!("{:?}", page(&[(5, 7), (5, 6), (5, 5), (4, 4)], 2, None))) {
        Ok(text) => report(r#"page(&[(5, 7), (5, 6), (5, 5), (4, 4)], 2, None)"#, &text, r#"([(5, 7), (5, 6)], (5, 6))"#),
        Err(_) => report(r#"page(&[(5, 7), (5, 6), (5, 5), (4, 4)], 2, None)"#, "a panic", r#"([(5, 7), (5, 6)], (5, 6))"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", page(&[(5, 7), (5, 6), (5, 5), (4, 4)], 2, Some((5, 6))))) {
        Ok(text) => report(r#"page(&[(5, 7), (5, 6), (5, 5), (4, 4)], 2, Some((5, 6)))"#, &text, r#"([(5, 5), (4, 4)], None)"#),
        Err(_) => report(r#"page(&[(5, 7), (5, 6), (5, 5), (4, 4)], 2, Some((5, 6)))"#, "a panic", r#"([(5, 5), (4, 4)], None)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", page(&[(4, 4), (5, 5), (9, 8), (5, 6), (5, 7)], 2, Some((5, 6))))) {
        Ok(text) => report(r#"page(&[(4, 4), (5, 5), (9, 8), (5, 6), (5, 7)], 2, Some((5, 6)))"#, &text, r#"([(5, 5), (4, 4)], None)"#),
        Err(_) => report(r#"page(&[(4, 4), (5, 5), (9, 8), (5, 6), (5, 7)], 2, Some((5, 6)))"#, "a panic", r#"([(5, 5), (4, 4)], None)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", page(&[(1, 1), (2, 2), (3, 3)], 2, None))) {
        Ok(text) => report(r#"page(&[(1, 1), (2, 2), (3, 3)], 2, None)"#, &text, r#"([(3, 3), (2, 2)], (2, 2))"#),
        Err(_) => report(r#"page(&[(1, 1), (2, 2), (3, 3)], 2, None)"#, "a panic", r#"([(3, 3), (2, 2)], (2, 2))"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", page(&[(1, 1)], 3, Some((1, 1))))) {
        Ok(text) => report(r#"page(&[(1, 1)], 3, Some((1, 1)))"#, &text, r#"([], None)"#),
        Err(_) => report(r#"page(&[(1, 1)], 3, Some((1, 1)))"#, "a panic", r#"([], None)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", page(&[], 3, None))) {
        Ok(text) => report(r#"page(&[], 3, None)"#, &text, r#"([], None)"#),
        Err(_) => report(r#"page(&[], 3, None)"#, "a panic", r#"([], None)"#),
    }
}
