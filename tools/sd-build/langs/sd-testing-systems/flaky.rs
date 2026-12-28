// Tests that fail now and then without a reason. How often is the whole run red although the code is right?

/// flaky: chance that a healthy test fails once. tries: a test may be repeated.
fn red(tests: i32, flaky: f64, tries: i32) -> f64 {
    1.0 - (1.0 - flaky.powi(tries)).powi(tests)
}

fn main() {
    println!("tests    0.15% flaky   1% flaky   1% with a second try");
    for (tests, name) in [(10, "10"), (100, "100"), (1000, "1,000"), (10_000, "10,000")] {
        let (a, b, c) = (red(tests, 0.0015, 1), red(tests, 0.01, 1), red(tests, 0.01, 2));
        println!("{name:>6} {:11.1}% {:9.1}% {:11.1}%", 100.0 * a, 100.0 * b, 100.0 * c);
    }
}
