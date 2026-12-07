// 1.3 Structs and methods
// Example "tuple" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

struct Color(u8, u8, u8);
struct Point(i32, i32, i32);
struct AlwaysEqual;                    // a unit like struct, no fields

fn main() {
    let black = Color(0, 0, 0);
    let origin = Point(0, 0, 0);
    let Point(x, y, z) = origin;       // destructure a tuple struct
    println!("black = ({}, {}, {}), origin = ({x}, {y}, {z})", black.0, black.1, black.2);
    let _subject = AlwaysEqual;
    println!("AlwaysEqual takes {} bytes", std::mem::size_of::<AlwaysEqual>());
}
