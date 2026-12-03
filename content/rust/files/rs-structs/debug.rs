// 1.3 Structs and methods
// Example "debug" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

#[derive(Debug)]
struct Rectangle {
    width: u32,
    height: u32,
}

fn main() {
    let scale = 2;
    let rect1 = Rectangle {
        width: dbg!(30 * scale),       // dbg! prints to stderr and gives the value back
        height: 50,
    };
    println!("rect1 is {rect1:?}");
    println!("rect1 is {rect1:#?}");
}
