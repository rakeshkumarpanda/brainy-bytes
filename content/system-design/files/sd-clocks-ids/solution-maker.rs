// 4.2 Time, order and unique ids
// Assignment: An id maker for a clock that goes back. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-maker.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::HashSet;

/// None stands in the list where no id could be made.
fn make_ids(times: &[i64], machine: i64, patience: i64) -> Vec<Option<i64>> {
    let (mut last, mut counter) = (-1, 0);
    let mut out = vec![];
    for &now in times {
        if last - now > patience {
            out.push(None);
            continue;
        }
        if now > last {
            (last, counter) = (now, 0);
        } else {
            counter += 1;
            if counter == 16 {
                (last, counter) = (last + 1, 0);
            }
        }
        out.push(Some(last * 1024 + machine * 16 + counter));
    }
    out
}

/// Writes the ids as texts, so that the tests can compare them.
fn show(ids: &[Option<i64>]) -> Vec<String> {
    ids.iter().map(|id| id.map_or("None".to_string(), |id| id.to_string())).collect()
}

fn last_three(ids: &[Option<i64>]) -> &[Option<i64>] {
    &ids[ids.len().saturating_sub(3)..]
}

fn different(ids: &[Option<i64>]) -> usize {
    ids.iter().collect::<HashSet<_>>().len()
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
    match std::panic::catch_unwind(|| format!("{:?}", show(&make_ids(&[5, 5, 6], 3, 0)))) {
        Ok(text) => report(r#"show(&make_ids(&[5, 5, 6], 3, 0))"#, &text, r#"["5168", "5169", "6192"]"#),
        Err(_) => report(r#"show(&make_ids(&[5, 5, 6], 3, 0))"#, "a panic", r#"["5168", "5169", "6192"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(&make_ids(&[10, 8, 10], 0, 5)))) {
        Ok(text) => report(r#"show(&make_ids(&[10, 8, 10], 0, 5))"#, &text, r#"["10240", "10241", "10242"]"#),
        Err(_) => report(r#"show(&make_ids(&[10, 8, 10], 0, 5))"#, "a panic", r#"["10240", "10241", "10242"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(&make_ids(&[10, 2, 11], 0, 5)))) {
        Ok(text) => report(r#"show(&make_ids(&[10, 2, 11], 0, 5))"#, &text, r#"["10240", "None", "11264"]"#),
        Err(_) => report(r#"show(&make_ids(&[10, 2, 11], 0, 5))"#, "a panic", r#"["10240", "None", "11264"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(last_three(&make_ids(&[1; 18], 1, 1))))) {
        Ok(text) => report(r#"show(last_three(&make_ids(&[1; 18], 1, 1)))"#, &text, r#"["1055", "2064", "2065"]"#),
        Err(_) => report(r#"show(last_three(&make_ids(&[1; 18], 1, 1)))"#, "a panic", r#"["1055", "2064", "2065"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", different(&make_ids(&[1; 100], 1, 99)))) {
        Ok(text) => report(r#"different(&make_ids(&[1; 100], 1, 99))"#, &text, r#"100"#),
        Err(_) => report(r#"different(&make_ids(&[1; 100], 1, 99))"#, "a panic", r#"100"#),
    }
}
