// 6.9 Testing distributed systems
// Assignment: The examiner. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 practice-examine.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::fmt;

struct Verdict {
    lost: Vec<u32>,
    invented: Vec<u32>,
    double: Vec<u32>,
}

impl fmt::Debug for Verdict {
    // writes the three lists for the tests
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "{{lost: {:?}, invented: {:?}, double: {:?}}}", self.lost, self.invented, self.double)
    }
}

/// Each answer in the history is "ok", "refused" or "unknown".
fn examine(history: &[(u32, &str)], last: &[u32]) -> Verdict {
    // your code here
    Verdict { lost: vec![0], invented: vec![0], double: vec![0] }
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
    match std::panic::catch_unwind(|| format!("{:?}", examine(&[(1, "ok"), (2, "unknown"), (3, "ok")], &[1, 3]))) {
        Ok(text) => report(r#"examine(&[(1, "ok"), (2, "unknown"), (3, "ok")], &[1, 3])"#, &text, r#"{lost: [], invented: [], double: []}"#),
        Err(_) => report(r#"examine(&[(1, "ok"), (2, "unknown"), (3, "ok")], &[1, 3])"#, "a panic", r#"{lost: [], invented: [], double: []}"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", examine(&[(1, "ok"), (2, "unknown"), (3, "ok")], &[1, 2]))) {
        Ok(text) => report(r#"examine(&[(1, "ok"), (2, "unknown"), (3, "ok")], &[1, 2])"#, &text, r#"{lost: [3], invented: [], double: []}"#),
        Err(_) => report(r#"examine(&[(1, "ok"), (2, "unknown"), (3, "ok")], &[1, 2])"#, "a panic", r#"{lost: [3], invented: [], double: []}"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", examine(&[(1, "refused"), (2, "ok")], &[1, 2, 2, 9]))) {
        Ok(text) => report(r#"examine(&[(1, "refused"), (2, "ok")], &[1, 2, 2, 9])"#, &text, r#"{lost: [], invented: [1, 9], double: [2]}"#),
        Err(_) => report(r#"examine(&[(1, "refused"), (2, "ok")], &[1, 2, 2, 9])"#, "a panic", r#"{lost: [], invented: [1, 9], double: [2]}"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", examine(&[], &[]))) {
        Ok(text) => report(r#"examine(&[], &[])"#, &text, r#"{lost: [], invented: [], double: []}"#),
        Err(_) => report(r#"examine(&[], &[])"#, "a panic", r#"{lost: [], invented: [], double: []}"#),
    }
}
