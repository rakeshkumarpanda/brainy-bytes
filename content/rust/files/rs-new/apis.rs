// 5.4 What is new in Rust
// Example "apis" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::assert_matches;

fn main() {
    // bool::toggle (1.100): flip a switch in place
    let mut fan_on = false;
    fan_on.toggle();
    println!("fan on: {fan_on}");

    // str::trim_prefix (1.100): remove a prefix if it is there, keep the text if not
    println!("{} {}", "v2.4".trim_prefix("v"), "2.4".trim_prefix("v"));

    // Vec::from_fn (1.100): build a Vec from its index
    let table: Vec<u32> = Vec::from_fn(5, |i| 7 * (i as u32 + 1));
    println!("7 times table: {table:?}");

    // array_windows (1.94): look at neighbours as fixed size arrays
    let temps = [21, 23, 22, 26];
    let rises: Vec<i32> = temps.array_windows().map(|[a, b]| b - a).collect();
    println!("changes: {rises:?}");

    // bit_width (1.97): how many bits a number needs
    println!("300 needs {} bits", 300u32.bit_width());

    // map_or_default (1.98) and bool::ok_or (1.98)
    let name: Option<&str> = None;
    println!("length: {}", name.map_or_default(|n| n.len()));
    let paid = true;
    println!("{:?}", paid.ok_or("not paid"));

    // assert_matches! (1.96): check the shape of a value in tests
    let parsed = "42".parse::<u8>();
    assert_matches!(parsed, Ok(n) if n > 40);
    println!("all checks passed");
}
