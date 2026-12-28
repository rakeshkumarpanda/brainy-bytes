// 8.12 Design an LLM gateway and the path to the GPU
// Assignment: The chair lift with a limited memory. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 practice-lift.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
// a request is (prompt, answer) in blocks
fn serve(requests: &[(usize, usize)], blocks: usize) -> Vec<usize> {
    // your code here
    vec![0]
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
