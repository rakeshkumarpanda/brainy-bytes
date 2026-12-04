// 2.2 Data types: numbers, chars, tuples and arrays
// Example "floats" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let price = 19.99;            // f64 by default
    let small: f32 = 0.1;
    println!("{price} {small}");
    println!("0.1 + 0.2 = {}", 0.1 + 0.2);
    println!("equal to 0.3? {}", 0.1 + 0.2 == 0.3);
    println!("close to 0.3? {}", (0.1_f64 + 0.2 - 0.3).abs() < 1e-9);
    println!("7 / 2 = {} but 7.0 / 2.0 = {}", 7 / 2, 7.0 / 2.0);
    println!("-7 / 2 = {} and -7 % 2 = {}", -7 / 2, -7 % 2);
    println!("1.0 / 0.0 = {}", 1.0_f64 / 0.0);
    println!("square root of 2 = {:.4}", 2.0_f64.sqrt());
}
