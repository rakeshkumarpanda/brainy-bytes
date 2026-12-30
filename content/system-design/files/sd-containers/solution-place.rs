// 7.6 Containers and Kubernetes from zero
// Assignment: A scheduler in ten lines. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-place.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn place(nodes: &[u32], pods: &[u32]) -> Vec<Option<usize>> {
    let mut free = nodes.to_vec();
    let mut result = Vec::new();
    for &need in pods {
        // max_by_key gives the last of equal machines, so we go backwards to get the first
        let best = (0..free.len()).rev().max_by_key(|&i| free[i]).filter(|&i| free[i] >= need);
        if let Some(i) = best {
            free[i] -= need;
        }
        result.push(best);
    }
    result
}

/// show writes a list of places as the tests expect it.
fn show(places: Vec<Option<usize>>) -> Vec<String> {
    places.iter().map(|p| p.map_or("None".to_string(), |i| i.to_string())).collect()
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
    match std::panic::catch_unwind(|| format!("{:?}", show(place(&[4000, 4000], &[1000, 1000, 3000, 3000])))) {
        Ok(text) => report(r#"show(place(&[4000, 4000], &[1000, 1000, 3000, 3000]))"#, &text, r#"["0", "1", "0", "1"]"#),
        Err(_) => report(r#"show(place(&[4000, 4000], &[1000, 1000, 3000, 3000]))"#, "a panic", r#"["0", "1", "0", "1"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(place(&[4000, 4000, 4000], &[1000, 1500, 1000, 1000, 1500, 1000, 3000])))) {
        Ok(text) => report(r#"show(place(&[4000, 4000, 4000], &[1000, 1500, 1000, 1000, 1500, 1000, 3000]))"#, &text, r#"["0", "1", "2", "0", "2", "1", "None"]"#),
        Err(_) => report(r#"show(place(&[4000, 4000, 4000], &[1000, 1500, 1000, 1000, 1500, 1000, 3000]))"#, "a panic", r#"["0", "1", "2", "0", "2", "1", "None"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(place(&[], &[100])))) {
        Ok(text) => report(r#"show(place(&[], &[100]))"#, &text, r#"["None"]"#),
        Err(_) => report(r#"show(place(&[], &[100]))"#, "a panic", r#"["None"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(place(&[500], &[500, 1])))) {
        Ok(text) => report(r#"show(place(&[500], &[500, 1]))"#, &text, r#"["0", "None"]"#),
        Err(_) => report(r#"show(place(&[500], &[500, 1]))"#, "a panic", r#"["0", "None"]"#),
    }
}
