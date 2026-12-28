// 8.2 News feed and notifications
// Assignment: A page out of sorted lists. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-page.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::BTreeSet;

fn page(lists: &[&[u32]], size: usize, before: Option<u32>) -> (Vec<u32>, Option<u32>) {
    let all: BTreeSet<u32> = lists.concat().into_iter().collect(); // sorted, and each number once
    let mut older = all.into_iter().rev().filter(|&n| before.is_none_or(|limit| n < limit));
    let out: Vec<u32> = older.by_ref().take(size).collect();
    let bookmark = older.next().and(out.last().copied()); // only if one more number is left
    (out, bookmark)
}

// The tests print Some(91) as 91 and None as null. You do not have to change this.
fn show((posts, bookmark): (Vec<u32>, Option<u32>)) -> String {
    format!("({posts:?}, {})", bookmark.map_or("null".to_string(), |n| n.to_string()))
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
    match std::panic::catch_unwind(|| format!("{:?}", show(page(&[&[98, 91, 80], &[95, 90], &[99, 70]], 4, None)))) {
        Ok(text) => report(r#"show(page(&[&[98, 91, 80], &[95, 90], &[99, 70]], 4, None))"#, &text, r#""([99, 98, 95, 91], 91)""#),
        Err(_) => report(r#"show(page(&[&[98, 91, 80], &[95, 90], &[99, 70]], 4, None))"#, "a panic", r#""([99, 98, 95, 91], 91)""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(page(&[&[98, 91, 80], &[95, 90], &[99, 70]], 4, Some(91))))) {
        Ok(text) => report(r#"show(page(&[&[98, 91, 80], &[95, 90], &[99, 70]], 4, Some(91)))"#, &text, r#""([90, 80, 70], null)""#),
        Err(_) => report(r#"show(page(&[&[98, 91, 80], &[95, 90], &[99, 70]], 4, Some(91)))"#, "a panic", r#""([90, 80, 70], null)""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(page(&[&[5, 4, 3], &[5, 4]], 2, None)))) {
        Ok(text) => report(r#"show(page(&[&[5, 4, 3], &[5, 4]], 2, None))"#, &text, r#""([5, 4], 4)""#),
        Err(_) => report(r#"show(page(&[&[5, 4, 3], &[5, 4]], 2, None))"#, "a panic", r#""([5, 4], 4)""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(page(&[&[5, 4], &[5, 4]], 2, None)))) {
        Ok(text) => report(r#"show(page(&[&[5, 4], &[5, 4]], 2, None))"#, &text, r#""([5, 4], null)""#),
        Err(_) => report(r#"show(page(&[&[5, 4], &[5, 4]], 2, None))"#, "a panic", r#""([5, 4], null)""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(page(&[], 3, None)))) {
        Ok(text) => report(r#"show(page(&[], 3, None))"#, &text, r#""([], null)""#),
        Err(_) => report(r#"show(page(&[], 3, None))"#, "a panic", r#""([], null)""#),
    }
}
