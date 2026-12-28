// 2.7 Search and typeahead
// Assignment: Merge the hits of the shards, with a bookmark. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-mergetask.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
type Hit = (i32, u32); // score and page

fn place(hit: &Hit) -> (i32, u32) {
    (-hit.0, hit.1)
}

fn next_page(shards: &[Vec<Hit>], size: usize, after: Option<Hit>) -> Vec<Hit> {
    let mut sent: Vec<Hit> = Vec::new();
    for hits in shards {
        let later = hits.iter().filter(|hit| after.is_none_or(|seen| place(hit) > place(&seen)));
        sent.extend(later.take(size));
    }
    sent.sort_by_key(place);
    sent.truncate(size);
    sent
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
    match std::panic::catch_unwind(|| format!("{:?}", next_page(&[vec![(9, 1), (5, 4)], vec![(8, 2), (7, 3)]], 2, None))) {
        Ok(text) => report(r#"next_page(&[vec![(9, 1), (5, 4)], vec![(8, 2), (7, 3)]], 2, None)"#, &text, r#"[(9, 1), (8, 2)]"#),
        Err(_) => report(r#"next_page(&[vec![(9, 1), (5, 4)], vec![(8, 2), (7, 3)]], 2, None)"#, "a panic", r#"[(9, 1), (8, 2)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", next_page(&[vec![(9, 1), (5, 4)], vec![(8, 2), (7, 3)]], 2, Some((8, 2))))) {
        Ok(text) => report(r#"next_page(&[vec![(9, 1), (5, 4)], vec![(8, 2), (7, 3)]], 2, Some((8, 2)))"#, &text, r#"[(7, 3), (5, 4)]"#),
        Err(_) => report(r#"next_page(&[vec![(9, 1), (5, 4)], vec![(8, 2), (7, 3)]], 2, Some((8, 2)))"#, "a panic", r#"[(7, 3), (5, 4)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", next_page(&[vec![(5, 1), (5, 3)], vec![(5, 2), (4, 9)]], 2, Some((5, 1))))) {
        Ok(text) => report(r#"next_page(&[vec![(5, 1), (5, 3)], vec![(5, 2), (4, 9)]], 2, Some((5, 1)))"#, &text, r#"[(5, 2), (5, 3)]"#),
        Err(_) => report(r#"next_page(&[vec![(5, 1), (5, 3)], vec![(5, 2), (4, 9)]], 2, Some((5, 1)))"#, "a panic", r#"[(5, 2), (5, 3)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", next_page(&[vec![], vec![(1, 7)]], 5, None))) {
        Ok(text) => report(r#"next_page(&[vec![], vec![(1, 7)]], 5, None)"#, &text, r#"[(1, 7)]"#),
        Err(_) => report(r#"next_page(&[vec![], vec![(1, 7)]], 5, None)"#, "a panic", r#"[(1, 7)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", next_page(&[vec![(3, 1)]], 2, Some((3, 1))))) {
        Ok(text) => report(r#"next_page(&[vec![(3, 1)]], 2, Some((3, 1)))"#, &text, r#"[]"#),
        Err(_) => report(r#"next_page(&[vec![(3, 1)]], 2, Some((3, 1)))"#, "a panic", r#"[]"#),
    }
}
