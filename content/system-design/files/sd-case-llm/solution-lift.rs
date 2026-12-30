// 8.12 Design an LLM gateway and the path to the GPU
// Assignment: The chair lift with a limited memory. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-lift.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
// a request is (prompt, answer) in blocks
fn serve(requests: &[(usize, usize)], blocks: usize) -> Vec<usize> {
    let mut ready = vec![0; requests.len()];
    let mut running: Vec<(usize, usize)> = vec![]; // (number of the request, blocks it holds)
    let (mut next, mut step) = (0, 0);
    while next < requests.len() || !running.is_empty() {
        step += 1;
        // every running request takes one more block in this step
        let mut taken: usize = running.iter().map(|(_, held)| held + 1).sum();
        while next < requests.len() && taken + requests[next].0 + 1 <= blocks {
            running.push((next, requests[next].0));
            taken += requests[next].0 + 1;
            next += 1;
        }
        running.retain_mut(|(i, held)| {
            *held += 1;
            let (prompt, answer) = requests[*i];
            let complete = *held == prompt + answer;
            if complete {
                ready[*i] = step;
            }
            !complete // a complete answer gives its blocks back
        });
    }
    ready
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
    match std::panic::catch_unwind(|| format!("{:?}", serve(&[(2, 1), (2, 2), (2, 1)], 6))) {
        Ok(text) => report(r#"serve(&[(2, 1), (2, 2), (2, 1)], 6)"#, &text, r#"[1, 2, 3]"#),
        Err(_) => report(r#"serve(&[(2, 1), (2, 2), (2, 1)], 6)"#, "a panic", r#"[1, 2, 3]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", serve(&[(4, 2), (4, 1), (1, 1)], 6))) {
        Ok(text) => report(r#"serve(&[(4, 2), (4, 1), (1, 1)], 6)"#, &text, r#"[2, 3, 4]"#),
        Err(_) => report(r#"serve(&[(4, 2), (4, 1), (1, 1)], 6)"#, "a panic", r#"[2, 3, 4]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", serve(&[(1, 1), (1, 1), (1, 1)], 100))) {
        Ok(text) => report(r#"serve(&[(1, 1), (1, 1), (1, 1)], 100)"#, &text, r#"[1, 1, 1]"#),
        Err(_) => report(r#"serve(&[(1, 1), (1, 1), (1, 1)], 100)"#, "a panic", r#"[1, 1, 1]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", serve(&[], 5))) {
        Ok(text) => report(r#"serve(&[], 5)"#, &text, r#"[]"#),
        Err(_) => report(r#"serve(&[], 5)"#, "a panic", r#"[]"#),
    }
}
