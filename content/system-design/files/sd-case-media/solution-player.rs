// 8.8 Design video streaming and file sync
// Assignment: A player that never stands still if it can. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-player.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn player(line: &[f64], sizes: &[f64]) -> (Vec<f64>, f64) {
    let smallest = sizes.iter().copied().fold(f64::INFINITY, f64::min);
    let mut chosen = Vec::new();
    let (mut still, mut buffer) = (0.0_f64, 0.0_f64);
    for (n, speed) in line.iter().enumerate() {
        let fits = sizes.iter().copied().filter(|s| n > 0 && *s <= 0.8 * line[n - 1]);
        let size = fits.fold(smallest, f64::max);
        chosen.push(size);
        if n > 0 {
            let load = 4.0 * size / speed;
            still += (load - buffer).max(0.0);
            buffer = (buffer - load).max(0.0);
        }
        buffer += 4.0;
    }
    (chosen, (still * 10.0).round() / 10.0)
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
    match std::panic::catch_unwind(|| format!("{:?}", player(&[7.0, 7.0, 1.0], &[1.0, 2.5, 5.0]))) {
        Ok(text) => report(r#"player(&[7.0, 7.0, 1.0], &[1.0, 2.5, 5.0])"#, &text, r#"([1.0, 5.0, 5.0], 14.9)"#),
        Err(_) => report(r#"player(&[7.0, 7.0, 1.0], &[1.0, 2.5, 5.0])"#, "a panic", r#"([1.0, 5.0, 5.0], 14.9)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", player(&[5.0, 5.0, 2.0, 1.0], &[1.0, 2.5, 5.0]))) {
        Ok(text) => report(r#"player(&[5.0, 5.0, 2.0, 1.0], &[1.0, 2.5, 5.0])"#, &text, r#"([1.0, 2.5, 2.5, 1.0], 0.0)"#),
        Err(_) => report(r#"player(&[5.0, 5.0, 2.0, 1.0], &[1.0, 2.5, 5.0])"#, "a panic", r#"([1.0, 2.5, 2.5, 1.0], 0.0)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", player(&[1.0, 1.0, 1.0], &[2.0, 4.0]))) {
        Ok(text) => report(r#"player(&[1.0, 1.0, 1.0], &[2.0, 4.0])"#, &text, r#"([2.0, 2.0, 2.0], 8.0)"#),
        Err(_) => report(r#"player(&[1.0, 1.0, 1.0], &[2.0, 4.0])"#, "a panic", r#"([2.0, 2.0, 2.0], 8.0)"#),
    }
}
