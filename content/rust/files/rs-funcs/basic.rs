// 3.1 Functions, statements and expressions
// Example "basic" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    say_hello("Ravi");
    let area = rectangle_area(4, 7);
    println!("area = {area}");
    println!("bmi = {:.1}", bmi(68.0, 1.72));
}

fn say_hello(name: &str) {
    println!("Hello, {name}!");
}

fn rectangle_area(width: u32, height: u32) -> u32 {
    width * height              // no semicolon: this value is returned
}

fn bmi(weight_kg: f64, height_m: f64) -> f64 {
    weight_kg / (height_m * height_m)
}
