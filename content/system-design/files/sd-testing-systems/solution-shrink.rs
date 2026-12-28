// 6.9 Testing distributed systems
// Assignment: Make the finding small. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-shrink.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn shrink(numbers: &[i32], fails: impl Fn(&[i32]) -> bool) -> Vec<i32> {
    let mut now = numbers.to_vec();
    let mut i = 0;
    while i < now.len() {
        let mut shorter = now.clone();
        shorter.remove(i);
        if fails(&shorter) {
            now = shorter;
        } else {
            i += 1;
        }
    }
    now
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
    match std::panic::catch_unwind(|| format!("{:?}", shrink(&[17, 4, 23, 9, 4, 12], |l| (1..l.len()).any(|i| l[i..].contains(&l[i - 1]))))) {
        Ok(text) => report(r#"shrink(&[17, 4, 23, 9, 4, 12], |l| (1..l.len()).any(|i| l[i..].contains(&l[i - 1])))"#, &text, r#"[4, 4]"#),
        Err(_) => report(r#"shrink(&[17, 4, 23, 9, 4, 12], |l| (1..l.len()).any(|i| l[i..].contains(&l[i - 1])))"#, "a panic", r#"[4, 4]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", shrink(&[1, 30, 2, 40], |l| l.iter().any(|x| *x > 20)))) {
        Ok(text) => report(r#"shrink(&[1, 30, 2, 40], |l| l.iter().any(|x| *x > 20))"#, &text, r#"[40]"#),
        Err(_) => report(r#"shrink(&[1, 30, 2, 40], |l| l.iter().any(|x| *x > 20))"#, "a panic", r#"[40]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", shrink(&[5, 6], |l| l.iter().sum::<i32>() == 11))) {
        Ok(text) => report(r#"shrink(&[5, 6], |l| l.iter().sum::<i32>() == 11)"#, &text, r#"[5, 6]"#),
        Err(_) => report(r#"shrink(&[5, 6], |l| l.iter().sum::<i32>() == 11)"#, "a panic", r#"[5, 6]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", shrink(&[1, 2, 3], |_| true))) {
        Ok(text) => report(r#"shrink(&[1, 2, 3], |_| true)"#, &text, r#"[]"#),
        Err(_) => report(r#"shrink(&[1, 2, 3], |_| true)"#, "a panic", r#"[]"#),
    }
}
