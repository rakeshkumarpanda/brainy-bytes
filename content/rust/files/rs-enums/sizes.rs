// 1.4 Enums, Option and match
// Example "sizes" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::mem::size_of;

enum Light {
    Red,
    Amber,
    Green,
}

fn main() {
    println!("Light: {} byte", size_of::<Light>());
    println!("u32: {}, Option<u32>: {}", size_of::<u32>(), size_of::<Option<u32>>());
    println!("Box<i32>: {}, Option<Box<i32>>: {}", size_of::<Box<i32>>(), size_of::<Option<Box<i32>>>());
    println!("&str: {}, Option<&str>: {}", size_of::<&str>(), size_of::<Option<&str>>());
    println!("Light::Green as a number: {}", Light::Green as u8);
    let _ = (Light::Red, Light::Amber);
}
